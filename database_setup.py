import sqlite3

conn = sqlite3.connect("students.db")

cursor = conn.cursor()

# STUDENTS TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    roll_no TEXT UNIQUE,
    branch TEXT,
    face_path TEXT,
    approved INTEGER DEFAULT 0
)
""")

# ATTENDANCE TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    roll_no TEXT,
    subject TEXT,
    date TEXT,
    time TEXT,
    status TEXT
)
""")

# TIMETABLE TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS timetable (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject TEXT,
    day TEXT,
    start_time TEXT,
    end_time TEXT
)
""")

conn.commit()

conn.close()

print("Database Created Successfully!")