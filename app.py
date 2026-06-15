from deepface import DeepFace
from datetime import datetime
from flask import Flask, render_template, request, redirect
import sqlite3
import cv2
import os

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/students")
def students():

    conn = sqlite3.connect("students.db")

    cursor = conn.cursor()

    cursor.execute("SELECT * FROM students")

    students = cursor.fetchall()

    conn.close()

    return render_template(
        "students.html",
        students=students
    )


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"].strip()

        roll_no = request.form["roll_no"].strip().upper()

        branch = request.form["branch"]

        # -----------------------------
        # Roll Number Validation
        # -----------------------------

        if len(roll_no) != 7:
            return "Roll Number must be 7 characters"

        if not roll_no.startswith("CO"):
            return "Invalid Roll Number Format"

        branch_code = roll_no[4]

        branch_map = {
            "1": "MECH",
            "2": "CIVIL",
            "3": "CSE",
            "5": "ECE"
        }

        if branch_code not in branch_map:
            return "Unknown Branch Code"

        if branch_map[branch_code] != branch:
            return "Branch does not match Roll Number"

        # -----------------------------
        # Database
        # -----------------------------

        conn = sqlite3.connect("students.db")
        cursor = conn.cursor()

        try:

            cursor.execute(
                """
                INSERT INTO students
                (name, roll_no, branch)
                VALUES (?, ?, ?)
                """,
                (name, roll_no, branch)
            )

            conn.commit()

            return "Student Registered Successfully!"

        except sqlite3.IntegrityError:

            return "Roll Number Already Registered!"

        finally:

            conn.close()

    return render_template("register.html")

@app.route("/capture_face/<roll_no>")
def capture_face(roll_no):

    import cv2

    camera = cv2.VideoCapture(0)

    while True:

        ret, frame = camera.read()

        cv2.imshow("Capture Face", frame)

        key = cv2.waitKey(1)

        if key == ord("s"):

            file_path = f"faces/{roll_no}.jpg"

            cv2.imwrite(file_path, frame)

            conn = sqlite3.connect("students.db")
            cursor = conn.cursor()

            cursor.execute(
                """
                UPDATE students
                SET face_path = ?
                WHERE roll_no = ?
                """,
                (file_path, roll_no)
            )

            conn.commit()
            conn.close()

            break

    camera.release()
    cv2.destroyAllWindows()

    return redirect("/students")

@app.route("/history")
def history():

    conn = sqlite3.connect("students.db")

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT *
        FROM attendance
        ORDER BY id DESC
        """
    )

    records = cursor.fetchall()

    conn.close()

    return render_template(
        "history.html",
        records=records
    )

@app.route("/attendance", methods=["GET", "POST"])
def attendance():

    if request.method == "POST":
        print("Step 1")
        roll_no = request.form["roll_no"].upper()
        conn = sqlite3.connect("students.db")
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT approved
            FROM students
            WHERE roll_no = ?
            """,
            (roll_no,)
        )

        student = cursor.fetchone()

        if not student:

            conn.close()

            return "Student Not Found"

        if student[0] == 0:

            conn.close()

            return """
            <h2>Attendance Blocked</h2>
            <p>Your registration is pending admin approval.</p>
            """
        conn.close()
        registered_face = f"faces/{roll_no}.jpg"
        if not os.path.exists(registered_face):
         return f"No face registered for {roll_no}"
        print("Step 2")
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not cap.isOpened():
             return "Could not access camera"
        print("Step 3")

        while True:

            ret, frame = cap.read()
            if not ret:
             cap.release()
             cv2.destroyAllWindows()
             return "Camera frame could not be captured"
            cv2.imshow(
                "Attendance Verification - Press S",
                frame
            )

            key = cv2.waitKey(1)

            if key == ord("s"):

                cv2.imwrite(
                    "temp/current.jpg",
                    frame
                )

                break

        cap.release()
        cv2.destroyAllWindows()

        try:

            result = DeepFace.verify(
                img1_path=registered_face,
                img2_path="temp/current.jpg",
                model_name="ArcFace"
            )

            print(result)

        except Exception as e:

            print(e)

            return "Face Not Detected. Please Try Again."

        if result["verified"] and result["distance"] < 0.40:

            conn = sqlite3.connect("students.db")
            cursor = conn.cursor()

            now = datetime.now()
            current_date = now.strftime("%Y-%m-%d")
            current_day = now.strftime("%A").upper()
            current_time = now.strftime("%H:%M")
            print("DAY =", current_day)
            print("TIME =", current_time)
            cursor.execute(
                """
                SELECT subject, start_time
                FROM timetable
                WHERE day = ?
                AND start_time <= ?
                AND end_time > ?
                """,
                (
                    current_day,
                    current_time,
                    current_time
                )
            )

            lecture = cursor.fetchone()
            print("LECTURE =", lecture)
            if not lecture:

                conn.close()

                return "No Lecture Scheduled Right Now"

            subject = lecture[0]            

            cursor.execute(
                """
                SELECT *
                FROM attendance
                WHERE roll_no = ?
                AND subject = ?
                AND date = ?
                """,
                (
                    roll_no,
                    subject,
                    current_date
                )
            )

            existing_record = cursor.fetchone()

            if existing_record:

                conn.close()

                return "Attendance Already Marked Today"

            cursor.execute(
                """
                INSERT INTO attendance
                (roll_no, subject, date, time, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    roll_no,
                    subject,
                    now.strftime("%Y-%m-%d"),
                    now.strftime("%H:%M:%S"),
                    "Present"
                )
            )

            conn.commit()
            conn.close()

            return f"""
            <h2>Attendance Marked Successfully</h2>
            <p>Subject: {subject}</p>
            <p>Roll Number: {roll_no}</p>
            """

        else:

            return "Face Verification Failed"

    return render_template("attendance.html")

@app.route("/admin")
def admin():
    return render_template("admin.html")

@app.route("/delete/<roll_no>")
def delete_student(roll_no):

    face_file = f"faces/{roll_no}.jpg"

    if os.path.exists(face_file):
        os.remove(face_file)

    conn = sqlite3.connect("students.db")
    cursor = conn.cursor()

    cursor.execute(
        """
        DELETE FROM students
        WHERE roll_no = ?
        """,
        (roll_no,)
    )

    conn.commit()
    conn.close()

    return redirect("/students")

@app.route("/approve/<roll_no>")
def approve_student(roll_no):

    conn = sqlite3.connect("students.db")
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE students
        SET approved = 1
        WHERE roll_no = ?
        """,
        (roll_no,)
    )

    conn.commit()
    conn.close()

    return redirect("/students")

if __name__ == "__main__":
    app.run(debug=True)