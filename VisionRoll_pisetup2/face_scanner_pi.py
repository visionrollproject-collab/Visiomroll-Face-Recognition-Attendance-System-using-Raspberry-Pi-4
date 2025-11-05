import cv2
import face_recognition
import numpy as np
import os
import requests
import time
from datetime import datetime
import RPi.GPIO as GPIO

# ---------- CONFIG ----------
# ⚠️ CHANGE THIS IP ONLY when hotspot changes
# (find laptop IP with 'ipconfig' → Wi-Fi IPv4 Address)
HR_SERVER = "http://192.168.15.95:5000/log_attendance"

KNOWN_FACES_DIR = "FaceAttendance/known_faces"
LOGO_PATH = "/home/visionroll/Desktop/VisionRoll_pisetup/IMG_0670.PNG"

FONT = cv2.FONT_HERSHEY_SIMPLEX
COLOR_OK = (0, 255, 0)
COLOR_UNKNOWN = (0, 0, 255)
COLOR_WAIT = (0, 255, 255)
COLOR_TEXT = (0, 140, 255)

# ---------- GPIO SETUP ----------
GREEN, RED, YELLOW, BUZZER = 23, 24, 25, 18
GPIO.setwarnings(False)
GPIO.setmode(GPIO.BCM)
for p in [GREEN, RED, YELLOW, BUZZER]:
    GPIO.setup(p, GPIO.OUT)

def buzz(times=1, duration=0.15, delay=0.1):
    for _ in range(times):
        GPIO.output(BUZZER, True)
        time.sleep(duration)
        GPIO.output(BUZZER, False)
        time.sleep(delay)

def leds(g=False, y=False, r=False):
    GPIO.output(GREEN, g)
    GPIO.output(YELLOW, y)
    GPIO.output(RED, r)

# ---------- LOAD KNOWN FACES ----------
print("[INFO] Loading known faces...")
known_face_encodings, known_names, known_depts = [], [], []

for dept in os.listdir(KNOWN_FACES_DIR):
    dept_path = os.path.join(KNOWN_FACES_DIR, dept)
    if not os.path.isdir(dept_path):
        continue
    for file in os.listdir(dept_path):
        if file.lower().endswith((".jpg", ".jpeg", ".png")):
            path = os.path.join(dept_path, file)
            image = face_recognition.load_image_file(path)
            enc = face_recognition.face_encodings(image)
            if enc:
                known_face_encodings.append(enc[0])
                known_names.append(os.path.splitext(file)[0])
                known_depts.append(dept)
                print(f"  ✔ Loaded {file} ({dept})")

print(f"[INFO] Total faces loaded: {len(known_names)}")

# ---------- CAMERA SETUP ----------
cam = cv2.VideoCapture(0)
if not cam.isOpened():
    raise RuntimeError("Camera not found!")

cam.set(cv2.CAP_PROP_FRAME_WIDTH, 480)
cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)
cam.set(cv2.CAP_PROP_FPS, 5)  # Lower FPS for smoother performance
cam.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # 🚀 reduce lag / delay

# ---------- LOAD LOGO ----------
if os.path.exists(LOGO_PATH):
    logo = cv2.imread(LOGO_PATH, cv2.IMREAD_UNCHANGED)
    scale = 0.25
    logo = cv2.resize(logo, (0, 0), fx=scale, fy=scale)
else:
    logo = None
    print("[WARN] Logo not found, skipping overlay")

# ---------- STARTUP ----------
last_status = "Waiting for scan..."
color = COLOR_WAIT
leds(y=True)
buzz()
time.sleep(0.30)
leds()

# ---------- MAIN LOOP ----------
while True:
    ret, frame = cam.read()
    if not ret:
        continue

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    # smaller frame → faster detection
    small_frame = cv2.resize(rgb, (0, 0), fx=0.5, fy=0.5)
    face_locations = face_recognition.face_locations(small_frame)
    face_encodings = face_recognition.face_encodings(small_frame, face_locations)
    # scale back up for display
    face_locations = [(top * 2, right * 2, bottom * 2, left * 2)
                      for (top, right, bottom, left) in face_locations]

    if len(face_encodings) == 0:
        last_status = "No face detected"
        color = COLOR_UNKNOWN
        leds(r=True)
        time.sleep(0.2)
        leds()
    else:
        leds(y=True)
        match_found = False

        for enc in face_encodings:
            matches = face_recognition.compare_faces(known_face_encodings, enc, tolerance=0.6)
            name, dept = "Unknown", ""

            if True in matches:
                match_found = True
                idx = np.argmin(face_recognition.face_distance(known_face_encodings, enc))
                name = known_names[idx]
                dept = known_depts[idx]

                # ---------- Send Attendance ----------
                try:
                    requests.post(HR_SERVER, json={"name": name, "status": "Present"}, timeout=5)
                    last_status = f"{name} ({dept}) Present."
                    color = COLOR_OK
                    leds(g=True)
                    buzz(1, duration=0.3)
                    time.sleep(1)
                    leds()
                except:
                    last_status = "Face Captured"
                    color = COLOR_UNKNOWN
                    leds(r=True)
                    buzz(2, duration=0.1)
                    time.sleep(0.5)
                    leds()
            else:
                match_found = False

        if not match_found:
            last_status = "Face not recognized"
            color = COLOR_UNKNOWN
            leds(r=True)
            buzz(2, duration=0.1)
            time.sleep(0.5)
            leds()

    # ---------- DISPLAY ----------
    for (top, right, bottom, left) in face_locations:
        cv2.rectangle(frame, (left, top), (right, bottom), color, 2)

    h, w, _ = frame.shape
    cv2.rectangle(frame, (w - 250, 0), (w, h), (30, 30, 30), -1)
    cv2.putText(frame, "VISIONROLL", (w - 240, 40), FONT, 0.8, (0, 0, 255), 2)
    cv2.putText(frame, "Status:", (w - 240, 90), FONT, 0.6, COLOR_TEXT, 2)
    cv2.putText(frame, last_status, (w - 240, 130), FONT, 0.45, color, 2)

    # ---------- LOGO ----------
    if logo is not None:
        lh, lw = logo.shape[:2]
        frame[10:10+lh, 10:10+lw] = logo[:, :, :3]

    cv2.imshow("VisionROLL Scanner", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# ---------- CLEANUP ----------
cam.release()
cv2.destroyAllWindows()
GPIO.cleanup()

