# ============================
# VisionROLL Flask App (HR Dashboard)
# ============================
# - Runs on your laptop
# - Connects to MySQL database
# - Receives attendance logs from Raspberry Pi
# - Displays employee data
# ============================

from flask import Flask, render_template, request, jsonify, redirect
import mysql.connector
import os

app = Flask(__name__)

# ===== MySQL Connection Settings and Helper Function =====

DB_CONFIG = {
    "host": "localhost",
    "user": "Visionroll",
    "password": "Jeeveand21",
    "database": "attendance_db"
}

def get_db_connection():
    """Establishes a connection to the MySQL database."""
    try:
        db = mysql.connector.connect(**DB_CONFIG)
        cursor = db.cursor(dictionary=True)
        return db, cursor
    except mysql.connector.Error as err:
        print(f"[FATAL ERROR] Could not connect to MySQL: {err}")
        return None, None

# Initialize global connection variables (will be set in _main_)
db = None
cursor = None


# ===== Home Page (Dashboard) =====
@app.route('/')
def home():
    if not cursor:
        return "Database Connection Error. Check your MySQL server.", 500

    cursor.execute("""
        SELECT e.id, e.name, e.department,
               a.status, DATE_FORMAT(a.time_in, '%h:%i %p') AS time_in
        FROM attendance a
        JOIN employees e ON a.employee_id = e.id
        WHERE DATE(a.time_in) = CURDATE()
        ORDER BY a.time_in DESC;
    """)
    employees = cursor.fetchall()

    return render_template('index.html', employees=employees)

# ===== Employee Registration =====
@app.route('/register', methods=['POST'])
def register():
    if not db or not cursor:
        return jsonify({"error": "Database not available"}), 500

    name = request.form['name']
    department = request.form['department']
    photo = request.files['photo']

    # ✅ Save uploaded photo to static/photos
    upload_folder = os.path.join('static', 'photos')
    os.makedirs(upload_folder, exist_ok=True)
    photo_path = os.path.join(upload_folder, photo.filename)
    photo.save(photo_path)

    # ✅ Insert into MySQL
    try:
        sql = "INSERT INTO employees (name, department, photo_path) VALUES (%s, %s, %s)"
        cursor.execute(sql, (name, department, photo_path))
        db.commit()
    except mysql.connector.Error as err:
        db.rollback()
        return jsonify({"error": f"Database insertion failed: {err}"}), 500


    return redirect('/')

# ===== Raspberry Pi Attendance Logging =====
@app.route('/log_attendance', methods=['POST'])
def log_attendance():
    """
    Receives attendance data from Raspberry Pi
    """
    if not db or not cursor:
        # This will send a 500 error back to the Pi, preventing the 'Network error' message
        return jsonify({"error": "Server Database not available"}), 500

    data = request.get_json()

    if not data or 'name' not in data or 'status' not in data:
        return jsonify({"error": "Invalid data"}), 400

    name = data['name']
    status = data['status']

    try:
        # ✅ Find employee by name
        cursor.execute("SELECT id FROM employees WHERE name = %s", (name,))
        employee = cursor.fetchone()

        if not employee:
            return jsonify({"error": "Employee not found"}), 404

        # ✅ Insert attendance record
        sql = "INSERT INTO attendance (employee_id, status) VALUES (%s, %s)"
        cursor.execute(sql, (employee['id'], status))
        db.commit()

        print(f"[LOG] Attendance recorded for {name} - {status}")
        return jsonify({"message": f"Attendance recorded for {name}"}), 200

    except mysql.connector.Error as err:
        db.rollback()
        print(f"[DB ERROR] Failed to log attendance for {name}: {err}")
        return jsonify({"error": "Database transaction failed"}), 500


# ===== Run Flask Server =====
if __name__ == '__main__':
    # Initialize the database connection when the app starts
    _db, _cursor = get_db_connection()
    if _db and _cursor:
        db = _db
        cursor = _cursor
        # host='0.0.0.0' → allows Raspberry Pi to connect
        app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False) 
    else:
        # The app will not start if the database connection fails
        print("\n--- Flask server not started due to MySQL connection failure. ---\n")