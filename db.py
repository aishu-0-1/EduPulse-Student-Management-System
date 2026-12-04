"""SQLite database initialization, schema management, and initial seed data."""

import os
import sqlite3
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_DIR, "database")
DB_PATH = os.path.join(DB_DIR, "sms.db")


def get_db() -> sqlite3.Connection:
    """Return a SQLite connection with row factory and foreign keys enabled."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    """Create tables if they do not exist and seed starter data if empty."""
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin', 'student')),
                full_name TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE,
                roll_number TEXT NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT DEFAULT '',
                department TEXT NOT NULL DEFAULT 'Computer Science',
                semester INTEGER NOT NULL DEFAULT 1,
                gender TEXT DEFAULT 'Prefer not to say',
                date_of_birth TEXT DEFAULT '',
                address TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Inactive', 'Graduated')),
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                department TEXT NOT NULL,
                credits INTEGER NOT NULL DEFAULT 3,
                semester INTEGER NOT NULL DEFAULT 1,
                instructor TEXT NOT NULL DEFAULT 'TBA',
                description TEXT DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS enrollments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                course_id INTEGER NOT NULL,
                enrolled_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE(student_id, course_id),
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                course_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Present', 'Absent', 'Late')),
                remarks TEXT DEFAULT '',
                marked_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE(student_id, course_id, date),
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS marks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                course_id INTEGER NOT NULL,
                exam_type TEXT NOT NULL DEFAULT 'Final Exam',
                score REAL NOT NULL CHECK(score >= 0),
                max_score REAL NOT NULL DEFAULT 100 CHECK(max_score > 0),
                remarks TEXT DEFAULT '',
                recorded_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE(student_id, course_id, exam_type),
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
            );
            """
        )
        conn.commit()

        user_count = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            _seed_data(conn)
    finally:
        conn.close()


def _seed_data(conn: sqlite3.Connection) -> None:
    """Populate realistic demo admin, courses, students, enrollments, attendance, and marks."""
    cur = conn.cursor()

    # 1. Admin account
    cur.execute(
        """
        INSERT INTO users (email, password_hash, role, full_name)
        VALUES (?, ?, 'admin', ?)
        """,
        ("admin@edupulse.edu", generate_password_hash("admin123"), "Dr. Elena Vance"),
    )

    # 2. Courses
    courses_data = [
        (
            "CS301",
            "Data Structures & Algorithms",
            "Computer Science",
            4,
            3,
            "Prof. Alan Mercer",
            "Core algorithmic design, trees, graphs, dynamic programming, and complexity analysis.",
        ),
        (
            "CS304",
            "Database Management Systems",
            "Computer Science",
            4,
            3,
            "Dr. Priya Nair",
            "Relational algebra, SQL optimization, transaction management, and indexing.",
        ),
        (
            "CS310",
            "Web Application Engineering",
            "Computer Science",
            3,
            3,
            "Prof. Marcus Chen",
            "Full-stack web architectures, REST APIs, security, and responsive frontend design.",
        ),
        (
            "DS202",
            "Applied Statistics & Probability",
            "Data Science",
            3,
            2,
            "Dr. Hannah Brooks",
            "Statistical inference, hypothesis testing, regression, and probabilistic modeling.",
        ),
        (
            "EC205",
            "Digital Logic & Microprocessors",
            "Electronics",
            4,
            2,
            "Prof. Victor Alvarez",
            "Combinational/sequential circuits, assembly language, and embedded interfacing.",
        ),
        (
            "BA108",
            "Technology & Product Strategy",
            "Business Analytics",
            3,
            1,
            "Prof. Sofia Lindqvist",
            "Product lifecycle, data-driven decision making, and enterprise systems.",
        ),
    ]
    cur.executemany(
        """
        INSERT INTO courses (code, name, department, credits, semester, instructor, description)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        courses_data,
    )
    course_rows = cur.execute("SELECT id, code, department FROM courses").fetchall()
    course_by_code = {row["code"]: row["id"] for row in course_rows}

    # 3. Students (password for all demo students: student123)
    student_pw = generate_password_hash("student123")
    students_data = [
        ("STU-2026-001", "Aarav Sharma", "aarav@edupulse.edu", "+1-555-0101", "Computer Science", 3, "Male", "2005-04-12", "42 Oakridge Ave, Boston", "Active"),
        ("STU-2026-002", "Maya Lin", "maya@edupulse.edu", "+1-555-0102", "Computer Science", 3, "Female", "2005-08-23", "18 Harbor View, Seattle", "Active"),
        ("STU-2026-003", "Liam O'Connor", "liam@edupulse.edu", "+1-555-0103", "Computer Science", 3, "Male", "2004-11-05", "91 Pine St, Chicago", "Active"),
        ("STU-2026-004", "Zara Al-Mansoor", "zara@edupulse.edu", "+1-555-0104", "Data Science", 2, "Female", "2006-01-19", "77 Maple Lane, Austin", "Active"),
        ("STU-2026-005", "Noah Patel", "noah@edupulse.edu", "+1-555-0105", "Data Science", 2, "Male", "2005-06-30", "305 Cedar Rd, San Jose", "Active"),
        ("STU-2026-006", "Chloe Dubois", "chloe@edupulse.edu", "+1-555-0106", "Electronics", 2, "Female", "2005-09-14", "12 Elm Court, Denver", "Active"),
        ("STU-2026-007", "Ethan Kim", "ethan@edupulse.edu", "+1-555-0107", "Computer Science", 3, "Male", "2005-02-27", "64 Summit Blvd, Portland", "Active"),
        ("STU-2026-008", "Sophia Rossi", "sophia@edupulse.edu", "+1-555-0108", "Business Analytics", 1, "Female", "2006-07-08", "209 Riverfront Dr, Miami", "Active"),
        ("STU-2026-009", "Daniel Mensah", "daniel@edupulse.edu", "+1-555-0109", "Electronics", 2, "Male", "2005-03-17", "55 Liberty St, Atlanta", "Inactive"),
        ("STU-2026-010", "Ananya Iyer", "ananya@edupulse.edu", "+1-555-0110", "Computer Science", 4, "Female", "2004-05-21", "88 University Way, New York", "Graduated"),
    ]

    student_ids = {}
    for roll, name, email, phone, dept, sem, gender, dob, addr, status in students_data:
        cur.execute(
            """
            INSERT INTO users (email, password_hash, role, full_name)
            VALUES (?, ?, 'student', ?)
            """,
            (email, student_pw, name),
        )
        uid = cur.lastrowid
        cur.execute(
            """
            INSERT INTO students
                (user_id, roll_number, full_name, email, phone, department, semester, gender, date_of_birth, address, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (uid, roll, name, email, phone, dept, sem, gender, dob, addr, status),
        )
        student_ids[roll] = cur.lastrowid

    # 4. Enrollments
    enrollment_map = {
        "STU-2026-001": ["CS301", "CS304", "CS310", "DS202"],
        "STU-2026-002": ["CS301", "CS304", "CS310"],
        "STU-2026-003": ["CS301", "CS304", "CS310", "EC205"],
        "STU-2026-004": ["DS202", "CS304", "BA108"],
        "STU-2026-005": ["DS202", "CS301", "BA108"],
        "STU-2026-006": ["EC205", "DS202", "CS301"],
        "STU-2026-007": ["CS301", "CS304", "CS310"],
        "STU-2026-008": ["BA108", "DS202"],
        "STU-2026-009": ["EC205", "CS301"],
        "STU-2026-010": ["CS301", "CS304", "CS310"],
    }

    for roll, codes in enrollment_map.items():
        sid = student_ids[roll]
        for code in codes:
            cur.execute(
                "INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)",
                (sid, course_by_code[code]),
            )

    # 5. Attendance over last 6 weekdays
    base_date = datetime.now().date()
    dates = [(base_date - timedelta(days=offset)).strftime("%Y-%m-%d") for offset in range(5, -1, -1)]

    # Deterministic realistic patterns so some students have >90% and a couple have <75%
    low_attendance_rolls = {"STU-2026-003", "STU-2026-009"}
    for roll, codes in enrollment_map.items():
        sid = student_ids[roll]
        for c_idx, code in enumerate(codes):
            cid = course_by_code[code]
            for d_idx, dt in enumerate(dates):
                if roll in low_attendance_rolls:
                    status = "Absent" if (d_idx + c_idx) % 2 == 0 else ("Late" if d_idx == 2 else "Present")
                elif roll in {"STU-2026-001", "STU-2026-002", "STU-2026-004", "STU-2026-010"}:
                    status = "Late" if (d_idx == 4 and c_idx == 1) else "Present"
                else:
                    status = "Absent" if (d_idx == 3 and c_idx == 0) else ("Late" if d_idx == 1 and c_idx == 1 else "Present")
                cur.execute(
                    """
                    INSERT INTO attendance (student_id, course_id, date, status, remarks)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (sid, cid, dt, status, "On time" if status == "Present" else ""),
                )

    # 6. Marks / Results
    marks_seed = [
        ("STU-2026-001", "CS301", "Midterm Exam", 88, 100, "Strong problem solving"),
        ("STU-2026-001", "CS301", "Final Exam", 93, 100, "Top scorer"),
        ("STU-2026-001", "CS304", "Final Exam", 86, 100, "Great SQL design"),
        ("STU-2026-001", "CS310", "Final Exam", 91, 100, "Clean full-stack project"),
        ("STU-2026-001", "DS202", "Midterm Exam", 79, 100, "Good analytical skills"),
        ("STU-2026-002", "CS301", "Final Exam", 95, 100, "Exceptional clarity"),
        ("STU-2026-002", "CS304", "Final Exam", 89, 100, "Very thorough"),
        ("STU-2026-002", "CS310", "Final Exam", 94, 100, "Outstanding UI work"),
        ("STU-2026-003", "CS301", "Final Exam", 54, 100, "Needs more practice on graphs"),
        ("STU-2026-003", "CS304", "Final Exam", 62, 100, "Satisfactory"),
        ("STU-2026-003", "CS310", "Midterm Exam", 48, 100, "Late submission penalty"),
        ("STU-2026-003", "EC205", "Final Exam", 36, 100, "Below passing threshold"),
        ("STU-2026-004", "DS202", "Final Exam", 90, 100, "Excellent statistical modeling"),
        ("STU-2026-004", "CS304", "Final Exam", 84, 100, "Solid schema design"),
        ("STU-2026-004", "BA108", "Final Exam", 88, 100, "Insightful case study"),
        ("STU-2026-005", "DS202", "Final Exam", 74, 100, "Consistent progress"),
        ("STU-2026-005", "CS301", "Final Exam", 78, 100, "Good implementation"),
        ("STU-2026-006", "EC205", "Final Exam", 82, 100, "Strong lab performance"),
        ("STU-2026-006", "DS202", "Final Exam", 71, 100, "Good work"),
        ("STU-2026-007", "CS301", "Final Exam", 67, 100, "Good effort"),
        ("STU-2026-007", "CS304", "Final Exam", 73, 100, "Well structured"),
        ("STU-2026-008", "BA108", "Final Exam", 85, 100, "Well presented"),
        ("STU-2026-008", "DS202", "Midterm Exam", 76, 100, "Steady improvement"),
        ("STU-2026-009", "EC205", "Midterm Exam", 38, 100, "Re-exam recommended"),
        ("STU-2026-010", "CS301", "Final Exam", 92, 100, "Honors distinction"),
        ("STU-2026-010", "CS304", "Final Exam", 90, 100, "Honors distinction"),
        ("STU-2026-010", "CS310", "Final Exam", 96, 100, "Best capstone project"),
    ]
    for roll, code, exam_type, score, max_score, remarks in marks_seed:
        cur.execute(
            """
            INSERT INTO marks (student_id, course_id, exam_type, score, max_score, remarks)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (student_ids[roll], course_by_code[code], exam_type, score, max_score, remarks),
        )

    conn.commit()
