import RPi.GPIO as GPIO
import time

# --- Pin Configuration ---
GREEN_LED = 23
RED_LED = 24
YELLOW_LED = 25
BUZZER_PIN = 18

# --- Setup ---
GPIO.setwarnings(False)
GPIO.setmode(GPIO.BCM)

GPIO.setup(GREEN_LED, GPIO.OUT)
GPIO.setup(RED_LED, GPIO.OUT)
GPIO.setup(YELLOW_LED, GPIO.OUT)
GPIO.setup(BUZZER_PIN, GPIO.OUT)

def buzz():
    GPIO.output(BUZZER_PIN, True)
    time.sleep(0.3)
    GPIO.output(BUZZER_PIN, False)

try:
    print("Starting GPIO test...")

    # Test Green LED
    print("🟢 Testing GREEN LED")
    GPIO.output(GREEN_LED, True)
    time.sleep(1)
    GPIO.output(GREEN_LED, False)

    # Test Yellow LED
    print("🟡 Testing YELLOW LED")
    GPIO.output(YELLOW_LED, True)
    time.sleep(1)
    GPIO.output(YELLOW_LED, False)

    # Test Red LED
    print("🔴 Testing RED LED")
    GPIO.output(RED_LED, True)
    time.sleep(1)
    GPIO.output(RED_LED, False)

    # Test Buzzer
    print("🔊 Testing BUZZER")
    buzz()

    print("✅ GPIO Test Complete!")

except KeyboardInterrupt:
    print("\nTest stopped by user.")

finally:
    GPIO.cleanup()
    print("GPIO cleaned up.")
