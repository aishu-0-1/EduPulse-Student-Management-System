"""Main Flask application for EduPulse Student Management System."""

import os
from functools import wraps
from flask import (
    Flask,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db, init_db
from utils import calculate_grade, is_valid_email, safe_float, safe_int, today_iso

app = Flask(__name__)
app.secret_key = os.environ.get("SMS_SECRET_KEY", "edupulse-dev-secret-key-2026")

# Ensure database and seed data exist on app startup
init_db()

DEPARTMENTS = [
    "Computer Science",
    "Data Science",
    "Electronics",
    "Business Analytics",
    "Mathematics",
    "Mechanical Engineering",
]
EXAM_TYPES = ["Midterm Exam", "Final Exam", "Lab Assessment", "Project", "Quiz"]
STATUSES = ["Active", "Inactive", "Graduated"]


@app.before_request
def load_logged_in_user():
    """Attach the current user and student record (if applicable) to `g`."""
    g.db = get_db()
    user_id = session.get("user_id")
    g.user = None
    g.student = None
    if user_id is not None:
        g.user = g.db.execute(
            "SELECT id, email, role, full_name, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if g.user is None:
            session.clear()
        elif g.user["role"] == "student":
            g.student = g.db.execute(
                "SELECT * FROM students WHERE user_id = ?", (g.user["id"],)
            ).fetchone()


@app.teardown_appcontext
def close_db(exception=None):
    """Close the per-request database connection."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def login_required(view):
    """Require an authenticated user."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please sign in to access that page.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    """Require an authenticated admin user."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please sign in as an administrator.", "warning")
            return redirect(url_for("login"))
        if g.user["role"] != "admin":
            flash("Administrator access is required for that section.", "danger")
            return redirect(url_for("student_dashboard"))
        return view(*args, **kwargs)

    return wrapped


def student_required(view):
    """Require an authenticated student user."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please sign in to access your student portal.", "warning")
            return redirect(url_for("login"))
        if g.user["role"] != "student" or g.student is None:
            flash("Redirected to Administrator Dashboard.", "info")
            return redirect(url_for("admin_dashboard"))
        return view(*args, **kwargs)

    return wrapped


@app.context_processor
def inject_globals():
    """Make shared constants available across all templates."""
    return {
        "departments": DEPARTMENTS,
        "exam_types": EXAM_TYPES,
        "student_statuses": STATUSES,
        "today_date": today_iso(),
    }


def _generate_next_roll_number(db) -> str:
    """Generate the next sequential roll number like STU-2026-011."""
    rows = db.execute("SELECT roll_number FROM students").fetchall()
    max_num = 0
    for row in rows:
        parts = row["roll_number"].split("-")
        if parts and parts[-1].isdigit():
            max_num = max(max_num, int(parts[-1]))
    return f"STU-2026-{max_num + 1:03d}"


def _student_metrics(db, student_id: int) -> dict:
    """Compute attendance percentage, average marks percentage, GPA, and course count."""
    att = db.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) AS present_count,
            SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END) AS late_count,
            SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) AS absent_count
        FROM attendance
        WHERE student_id = ?
        """,
        (student_id,),
    ).fetchone()

    total_att = att["total"] or 0
    present_eff = (att["present_count"] or 0) + 0.5 * (att["late_count"] or 0)
    att_pct = round((present_eff / total_att) * 100, 1) if total_att > 0 else 0.0

    marks_rows = db.execute(
        "SELECT score, max_score FROM marks WHERE student_id = ?", (student_id,)
    ).fetchall()

    if marks_rows:
        pcts = [
            round((r["score"] / r["max_score"]) * 100.0, 2)
            for r in marks_rows
            if r["max_score"] > 0
        ]
        avg_marks = round(sum(pcts) / len(pcts), 1) if pcts else 0.0
        gpas = [calculate_grade(r["score"], r["max_score"])["gpa"] for r in marks_rows]
        avg_gpa = round(sum(gpas) / len(gpas), 2) if gpas else 0.0
    else:
        avg_marks = 0.0
        avg_gpa = 0.0

    enrolled_count = db.execute(
        "SELECT COUNT(*) FROM enrollments WHERE student_id = ?", (student_id,)
    ).fetchone()[0]

    return {
        "attendance_total": total_att,
        "present_count": att["present_count"] or 0,
        "late_count": att["late_count"] or 0,
        "absent_count": att["absent_count"] or 0,
        "attendance_pct": att_pct,
        "marks_count": len(marks_rows),
        "avg_marks": avg_marks,
        "avg_gpa": avg_gpa,
        "enrolled_count": enrolled_count,
    }


def _query_students(db, filters: dict) -> list:
    """Query students with search, multi-filters, sorting, and computed metrics."""
    q = (filters.get("q") or "").strip().lower()
    department = (filters.get("department") or "").strip()
    semester = (filters.get("semester") or "").strip()
    status = (filters.get("status") or "").strip()
    course_id = (filters.get("course_id") or "").strip()
    sort_by = (filters.get("sort") or "roll").strip()

    sql = """
        SELECT DISTINCT s.*
        FROM students s
        LEFT JOIN enrollments e ON e.student_id = s.id
        WHERE 1=1
    """
    params = []

    if q:
        sql += """
            AND (
                LOWER(s.full_name) LIKE ?
                OR LOWER(s.roll_number) LIKE ?
                OR LOWER(s.email) LIKE ?
                OR LOWER(s.phone) LIKE ?
            )
        """
        like = f"%{q}%"
        params.extend([like, like, like, like])

    if department:
        sql += " AND s.department = ?"
        params.append(department)

    if semester and semester.isdigit():
        sql += " AND s.semester = ?"
        params.append(int(semester))

    if status:
        sql += " AND s.status = ?"
        params.append(status)

    if course_id and course_id.isdigit():
        sql += " AND e.course_id = ?"
        params.append(int(course_id))

    rows = db.execute(sql, params).fetchall()
    results = []
    for row in rows:
        metrics = _student_metrics(db, row["id"])
        courses = db.execute(
            """
            SELECT c.id, c.code, c.name
            FROM courses c
            JOIN enrollments e ON e.course_id = c.id
            WHERE e.student_id = ?
            ORDER BY c.code
            """,
            (row["id"],),
        ).fetchall()
        item = dict(row)
        item.update(metrics)
        item["courses"] = [dict(c) for c in courses]
        item["course_ids"] = [c["id"] for c in courses]
        results.append(item)

    if sort_by == "name":
        results.sort(key=lambda x: x["full_name"].lower())
    elif sort_by == "attendance":
        results.sort(key=lambda x: x["attendance_pct"], reverse=True)
    elif sort_by == "marks":
        results.sort(key=lambda x: x["avg_marks"], reverse=True)
    elif sort_by == "newest":
        results.sort(key=lambda x: x["id"], reverse=True)
    else:
        results.sort(key=lambda x: x["roll_number"])

    return results


# ---------------------------------------------------------------------------
# Authentication Routes
# ---------------------------------------------------------------------------


@app.route("/")
def index():
    """Redirect authenticated users to their role dashboard, else login."""
    if g.user:
        if g.user["role"] == "admin":
            return redirect(url_for("admin_dashboard"))
        return redirect(url_for("student_dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    """Handle user login for both Admin and Student roles."""
    if g.user:
        return redirect(url_for("index"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        user = g.db.execute(
            "SELECT * FROM users WHERE LOWER(email) = ?", (email,)
        ).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['full_name']}!", "success")
            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("student_dashboard"))

        flash("Invalid email address or password. Please try again.", "danger")

    return render_template("auth/login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Self-registration for new students."""
    if g.user:
        return redirect(url_for("index"))

    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        roll_number = (request.form.get("roll_number") or "").strip().upper()
        department = (request.form.get("department") or "Computer Science").strip()
        semester = max(1, min(8, safe_int(request.form.get("semester"), 1)))
        phone = (request.form.get("phone") or "").strip()
        gender = (request.form.get("gender") or "Prefer not to say").strip()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        errors = []
        if len(full_name) < 2:
            errors.append("Full name must be at least 2 characters.")
        if not is_valid_email(email):
            errors.append("Please enter a valid email address.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        if password != confirm_password:
            errors.append("Passwords do not match.")

        if not roll_number:
            roll_number = _generate_next_roll_number(g.db)

        if g.db.execute("SELECT id FROM users WHERE LOWER(email) = ?", (email,)).fetchone():
            errors.append("An account with this email already exists.")
        if g.db.execute(
            "SELECT id FROM students WHERE UPPER(roll_number) = ?", (roll_number,)
        ).fetchone():
            errors.append(f"Roll number {roll_number} is already registered.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("auth/register.html", form_data=request.form)

        cur = g.db.cursor()
        cur.execute(
            "INSERT INTO users (email, password_hash, role, full_name) VALUES (?, ?, 'student', ?)",
            (email, generate_password_hash(password), full_name),
        )
        user_id = cur.lastrowid
        cur.execute(
            """
            INSERT INTO students
                (user_id, roll_number, full_name, email, phone, department, semester, gender, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Active')
            """,
            (user_id, roll_number, full_name, email, phone, department, semester, gender),
        )
        student_id = cur.lastrowid

        # Automatically enroll in up to 2 matching department courses if available
        matching_courses = cur.execute(
            "SELECT id FROM courses WHERE department = ? LIMIT 2", (department,)
        ).fetchall()
        for c in matching_courses:
            cur.execute(
                "INSERT OR IGNORE INTO enrollments (student_id, course_id) VALUES (?, ?)",
                (student_id, c["id"]),
            )
        g.db.commit()

        session.clear()
        session["user_id"] = user_id
        session["role"] = "student"
        flash(
            f"Registration successful! Your Student ID is {roll_number}.", "success"
        )
        return redirect(url_for("student_dashboard"))

    return render_template("auth/register.html", form_data={})


@app.route("/logout")
def logout():
    """Log out the current user."""
    session.clear()
    flash("You have been signed out safely.", "info")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Admin Routes
# ---------------------------------------------------------------------------


@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    """Admin analytics dashboard with KPIs, charts, alerts, and top students."""
    total_students = g.db.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    active_students = g.db.execute(
        "SELECT COUNT(*) FROM students WHERE status = 'Active'"
    ).fetchone()[0]
    total_courses = g.db.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    total_enrollments = g.db.execute("SELECT COUNT(*) FROM enrollments").fetchone()[0]

    att_agg = g.db.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) AS present_cnt,
            SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END) AS late_cnt,
            SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) AS absent_cnt
        FROM attendance
        """
    ).fetchone()
    att_total = att_agg["total"] or 0
    present_cnt = att_agg["present_cnt"] or 0
    late_cnt = att_agg["late_cnt"] or 0
    absent_cnt = att_agg["absent_cnt"] or 0
    avg_attendance = (
        round(((present_cnt + 0.5 * late_cnt) / att_total) * 100, 1)
        if att_total > 0
        else 0.0
    )

    all_marks = g.db.execute("SELECT score, max_score FROM marks").fetchall()
    grade_counts = {"A+": 0, "A": 0, "B+": 0, "B": 0, "C": 0, "D": 0, "F": 0}
    passed_marks = 0
    pct_sum = 0.0
    for m in all_marks:
        info = calculate_grade(m["score"], m["max_score"])
        grade_counts[info["letter"]] += 1
        pct_sum += info["percentage"]
        if info["passed"]:
            passed_marks += 1
    avg_score = round(pct_sum / len(all_marks), 1) if all_marks else 0.0
    pass_rate = round((passed_marks / len(all_marks)) * 100, 1) if all_marks else 0.0

    # Course enrollment & performance stats
    course_stats = g.db.execute(
        """
        SELECT
            c.id, c.code, c.name, c.department,
            COUNT(DISTINCT e.student_id) AS enrolled_count,
            ROUND(AVG(CASE WHEN m.max_score > 0 THEN (m.score * 100.0 / m.max_score) END), 1) AS avg_score
        FROM courses c
        LEFT JOIN enrollments e ON e.course_id = c.id
        LEFT JOIN marks m ON m.course_id = c.id
        GROUP BY c.id
        ORDER BY enrolled_count DESC, c.code
        """
    ).fetchall()

    # Department breakdown
    dept_stats = g.db.execute(
        """
        SELECT department, COUNT(*) AS count
        FROM students
        GROUP BY department
        ORDER BY count DESC
        """
    ).fetchall()

    # Compute per-student metrics for leaderboard and low attendance alerts
    all_students = _query_students(g.db, {"sort": "marks"})
    top_students = [s for s in all_students if s["marks_count"] > 0][:5]
    low_attendance_students = sorted(
        [
            s
            for s in all_students
            if s["attendance_total"] > 0 and s["attendance_pct"] < 75.0
        ],
        key=lambda x: x["attendance_pct"],
    )[:5]

    recent_students = sorted(all_students, key=lambda x: x["id"], reverse=True)[:5]

    chart_payload = {
        "attendance": {
            "present": present_cnt,
            "late": late_cnt,
            "absent": absent_cnt,
        },
        "grades": grade_counts,
        "courses": [
            {
                "code": c["code"],
                "name": c["name"],
                "enrolled": c["enrolled_count"],
                "avg_score": c["avg_score"] or 0,
            }
            for c in course_stats
        ],
        "departments": [
            {"label": d["department"], "count": d["count"]} for d in dept_stats
        ],
    }

    return render_template(
        "admin/dashboard.html",
        stats={
            "total_students": total_students,
            "active_students": active_students,
            "total_courses": total_courses,
            "total_enrollments": total_enrollments,
            "avg_attendance": avg_attendance,
            "avg_score": avg_score,
            "pass_rate": pass_rate,
            "total_assessments": len(all_marks),
        },
        course_stats=course_stats,
        top_students=top_students,
        low_attendance_students=low_attendance_students,
        recent_students=recent_students,
        chart_payload=chart_payload,
    )


@app.route("/admin/students")
@admin_required
def admin_students():
    """List, search, and filter students."""
    filters = {
        "q": request.args.get("q", ""),
        "department": request.args.get("department", ""),
        "semester": request.args.get("semester", ""),
        "status": request.args.get("status", ""),
        "course_id": request.args.get("course_id", ""),
        "sort": request.args.get("sort", "roll"),
    }
    students = _query_students(g.db, filters)
    courses = g.db.execute("SELECT id, code, name FROM courses ORDER BY code").fetchall()
    next_roll = _generate_next_roll_number(g.db)
    return render_template(
        "admin/students.html",
        students=students,
        courses=courses,
        filters=filters,
        next_roll=next_roll,
    )


@app.route("/api/students")
@admin_required
def api_students():
    """JSON endpoint for live searching and filtering students."""
    filters = {
        "q": request.args.get("q", ""),
        "department": request.args.get("department", ""),
        "semester": request.args.get("semester", ""),
        "status": request.args.get("status", ""),
        "course_id": request.args.get("course_id", ""),
        "sort": request.args.get("sort", "roll"),
    }
    return jsonify({"students": _query_students(g.db, filters)})


@app.route("/api/students/<int:student_id>")
@admin_required
def api_student_detail(student_id: int):
    """Return full profile, enrollments, attendance, and marks for a student."""
    student = g.db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    if student is None:
        return jsonify({"error": "Student not found"}), 404

    metrics = _student_metrics(g.db, student_id)
    courses = g.db.execute(
        """
        SELECT c.id, c.code, c.name, c.credits, c.instructor
        FROM courses c
        JOIN enrollments e ON e.course_id = c.id
        WHERE e.student_id = ?
        ORDER BY c.code
        """,
        (student_id,),
    ).fetchall()

    marks = g.db.execute(
        """
        SELECT m.*, c.code AS course_code, c.name AS course_name
        FROM marks m
        JOIN courses c ON c.id = m.course_id
        WHERE m.student_id = ?
        ORDER BY c.code, m.exam_type
        """,
        (student_id,),
    ).fetchall()
    marks_list = []
    for m in marks:
        item = dict(m)
        item.update(calculate_grade(m["score"], m["max_score"]))
        marks_list.append(item)

    recent_att = g.db.execute(
        """
        SELECT a.date, a.status, a.remarks, c.code AS course_code, c.name AS course_name
        FROM attendance a
        JOIN courses c ON c.id = a.course_id
        WHERE a.student_id = ?
        ORDER BY a.date DESC
        LIMIT 10
        """,
        (student_id,),
    ).fetchall()

    return jsonify(
        {
            "student": dict(student),
            "metrics": metrics,
            "courses": [dict(c) for c in courses],
            "marks": marks_list,
            "recent_attendance": [dict(a) for a in recent_att],
        }
    )


@app.route("/admin/students/add", methods=["POST"])
@admin_required
def admin_add_student():
    """Create a new student and user login account."""
    full_name = (request.form.get("full_name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    roll_number = (request.form.get("roll_number") or "").strip().upper()
    phone = (request.form.get("phone") or "").strip()
    department = (request.form.get("department") or "Computer Science").strip()
    semester = max(1, min(8, safe_int(request.form.get("semester"), 1)))
    gender = (request.form.get("gender") or "Prefer not to say").strip()
    dob = (request.form.get("date_of_birth") or "").strip()
    address = (request.form.get("address") or "").strip()
    status = (request.form.get("status") or "Active").strip()
    password = request.form.get("password") or "student123"
    course_ids = request.form.getlist("course_ids")

    if not roll_number:
        roll_number = _generate_next_roll_number(g.db)

    if len(full_name) < 2 or not is_valid_email(email):
        flash("Please provide a valid full name and email address.", "danger")
        return redirect(url_for("admin_students"))

    if len(password) < 6:
        flash("Password must be at least 6 characters long.", "danger")
        return redirect(url_for("admin_students"))

    if g.db.execute("SELECT id FROM users WHERE LOWER(email) = ?", (email,)).fetchone():
        flash(f"Email {email} is already registered.", "danger")
        return redirect(url_for("admin_students"))

    if g.db.execute(
        "SELECT id FROM students WHERE UPPER(roll_number) = ?", (roll_number,)
    ).fetchone():
        flash(f"Roll number {roll_number} already exists.", "danger")
        return redirect(url_for("admin_students"))

    cur = g.db.cursor()
    cur.execute(
        "INSERT INTO users (email, password_hash, role, full_name) VALUES (?, ?, 'student', ?)",
        (email, generate_password_hash(password), full_name),
    )
    user_id = cur.lastrowid
    cur.execute(
        """
        INSERT INTO students
            (user_id, roll_number, full_name, email, phone, department, semester, gender, date_of_birth, address, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            roll_number,
            full_name,
            email,
            phone,
            department,
            semester,
            gender,
            dob,
            address,
            status if status in STATUSES else "Active",
        ),
    )
    student_id = cur.lastrowid

    for cid in course_ids:
        if cid.isdigit():
            cur.execute(
                "INSERT OR IGNORE INTO enrollments (student_id, course_id) VALUES (?, ?)",
                (student_id, int(cid)),
            )

    g.db.commit()
    flash(f"Student {full_name} ({roll_number}) added successfully.", "success")
    return redirect(url_for("admin_students"))


@app.route("/admin/students/<int:student_id>/edit", methods=["POST"])
@admin_required
def admin_edit_student(student_id: int):
    """Update an existing student's profile and course enrollments."""
    student = g.db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    if student is None:
        flash("Student record not found.", "danger")
        return redirect(url_for("admin_students"))

    full_name = (request.form.get("full_name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    roll_number = (request.form.get("roll_number") or "").strip().upper()
    phone = (request.form.get("phone") or "").strip()
    department = (request.form.get("department") or student["department"]).strip()
    semester = max(1, min(8, safe_int(request.form.get("semester"), student["semester"])))
    gender = (request.form.get("gender") or student["gender"]).strip()
    dob = (request.form.get("date_of_birth") or "").strip()
    address = (request.form.get("address") or "").strip()
    status = (request.form.get("status") or student["status"]).strip()
    new_password = (request.form.get("password") or "").strip()
    course_ids = [int(cid) for cid in request.form.getlist("course_ids") if cid.isdigit()]

    if len(full_name) < 2 or not is_valid_email(email) or not roll_number:
        flash("Name, valid email, and roll number are required.", "danger")
        return redirect(url_for("admin_students"))

    dup_email = g.db.execute(
        "SELECT id FROM users WHERE LOWER(email) = ? AND id != ?",
        (email, student["user_id"]),
    ).fetchone()
    if dup_email:
        flash("Another account already uses that email address.", "danger")
        return redirect(url_for("admin_students"))

    dup_roll = g.db.execute(
        "SELECT id FROM students WHERE UPPER(roll_number) = ? AND id != ?",
        (roll_number, student_id),
    ).fetchone()
    if dup_roll:
        flash("Another student already has that roll number.", "danger")
        return redirect(url_for("admin_students"))

    cur = g.db.cursor()
    cur.execute(
        """
        UPDATE students
        SET roll_number = ?, full_name = ?, email = ?, phone = ?, department = ?,
            semester = ?, gender = ?, date_of_birth = ?, address = ?, status = ?
        WHERE id = ?
        """,
        (
            roll_number,
            full_name,
            email,
            phone,
            department,
            semester,
            gender,
            dob,
            address,
            status if status in STATUSES else "Active",
            student_id,
        ),
    )

    if student["user_id"]:
        if new_password and len(new_password) >= 6:
            cur.execute(
                "UPDATE users SET email = ?, full_name = ?, password_hash = ? WHERE id = ?",
                (email, full_name, generate_password_hash(new_password), student["user_id"]),
            )
        else:
            cur.execute(
                "UPDATE users SET email = ?, full_name = ? WHERE id = ?",
                (email, full_name, student["user_id"]),
            )

    # Sync enrollments if checkbox group submitted
    if request.form.get("sync_courses") == "1":
        cur.execute("DELETE FROM enrollments WHERE student_id = ?", (student_id,))
        for cid in course_ids:
            cur.execute(
                "INSERT OR IGNORE INTO enrollments (student_id, course_id) VALUES (?, ?)",
                (student_id, cid),
            )

    g.db.commit()
    flash(f"Updated {full_name} ({roll_number}).", "success")
    return redirect(url_for("admin_students"))


@app.route("/admin/students/<int:student_id>/delete", methods=["POST"])
@admin_required
def admin_delete_student(student_id: int):
    """Delete a student and their linked user account."""
    student = g.db.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    if student is None:
        flash("Student not found.", "danger")
        return redirect(url_for("admin_students"))

    name = student["full_name"]
    if student["user_id"]:
        g.db.execute("DELETE FROM users WHERE id = ?", (student["user_id"],))
    else:
        g.db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    g.db.commit()
    flash(f"Student {name} has been deleted.", "info")
    return redirect(url_for("admin_students"))


# ---------------------------------------------------------------------------
# Course Management (Admin)
# ---------------------------------------------------------------------------


@app.route("/admin/courses")
@admin_required
def admin_courses():
    """Manage courses and student enrollments."""
    q = (request.args.get("q") or "").strip().lower()
    dept = (request.args.get("department") or "").strip()

    sql = """
        SELECT
            c.*,
            COUNT(DISTINCT e.student_id) AS enrolled_count,
            ROUND(AVG(CASE WHEN m.max_score > 0 THEN (m.score * 100.0 / m.max_score) END), 1) AS avg_score
        FROM courses c
        LEFT JOIN enrollments e ON e.course_id = c.id
        LEFT JOIN marks m ON m.course_id = c.id
        WHERE 1=1
    """
    params = []
    if q:
        sql += " AND (LOWER(c.code) LIKE ? OR LOWER(c.name) LIKE ? OR LOWER(c.instructor) LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like])
    if dept:
        sql += " AND c.department = ?"
        params.append(dept)

    sql += " GROUP BY c.id ORDER BY c.code"
    courses = g.db.execute(sql, params).fetchall()
    all_students = g.db.execute(
        "SELECT id, roll_number, full_name, department, semester FROM students ORDER BY roll_number"
    ).fetchall()

    return render_template(
        "admin/courses.html",
        courses=courses,
        all_students=all_students,
        filters={"q": request.args.get("q", ""), "department": dept},
    )


@app.route("/admin/courses/add", methods=["POST"])
@admin_required
def admin_add_course():
    """Add a new course."""
    code = (request.form.get("code") or "").strip().upper()
    name = (request.form.get("name") or "").strip()
    department = (request.form.get("department") or "Computer Science").strip()
    credits = max(1, min(10, safe_int(request.form.get("credits"), 3)))
    semester = max(1, min(8, safe_int(request.form.get("semester"), 1)))
    instructor = (request.form.get("instructor") or "TBA").strip()
    description = (request.form.get("description") or "").strip()

    if not code or not name:
        flash("Course code and course name are required.", "danger")
        return redirect(url_for("admin_courses"))

    if g.db.execute("SELECT id FROM courses WHERE UPPER(code) = ?", (code,)).fetchone():
        flash(f"Course code {code} already exists.", "danger")
        return redirect(url_for("admin_courses"))

    g.db.execute(
        """
        INSERT INTO courses (code, name, department, credits, semester, instructor, description)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (code, name, department, credits, semester, instructor, description),
    )
    g.db.commit()
    flash(f"Course {code} - {name} created.", "success")
    return redirect(url_for("admin_courses"))


@app.route("/admin/courses/<int:course_id>/edit", methods=["POST"])
@admin_required
def admin_edit_course(course_id: int):
    """Edit an existing course."""
    course = g.db.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
    if course is None:
        flash("Course not found.", "danger")
        return redirect(url_for("admin_courses"))

    code = (request.form.get("code") or "").strip().upper()
    name = (request.form.get("name") or "").strip()
    department = (request.form.get("department") or course["department"]).strip()
    credits = max(1, min(10, safe_int(request.form.get("credits"), course["credits"])))
    semester = max(1, min(8, safe_int(request.form.get("semester"), course["semester"])))
    instructor = (request.form.get("instructor") or "TBA").strip()
    description = (request.form.get("description") or "").strip()

    if not code or not name:
        flash("Course code and name cannot be empty.", "danger")
        return redirect(url_for("admin_courses"))

    dup = g.db.execute(
        "SELECT id FROM courses WHERE UPPER(code) = ? AND id != ?", (code, course_id)
    ).fetchone()
    if dup:
        flash(f"Another course already uses code {code}.", "danger")
        return redirect(url_for("admin_courses"))

    g.db.execute(
        """
        UPDATE courses
        SET code = ?, name = ?, department = ?, credits = ?, semester = ?, instructor = ?, description = ?
        WHERE id = ?
        """,
        (code, name, department, credits, semester, instructor, description, course_id),
    )
    g.db.commit()
    flash(f"Course {code} updated successfully.", "success")
    return redirect(url_for("admin_courses"))


@app.route("/admin/courses/<int:course_id>/delete", methods=["POST"])
@admin_required
def admin_delete_course(course_id: int):
    """Delete a course and its cascading records."""
    course = g.db.execute("SELECT code, name FROM courses WHERE id = ?", (course_id,)).fetchone()
    if course is None:
        flash("Course not found.", "danger")
        return redirect(url_for("admin_courses"))

    g.db.execute("DELETE FROM courses WHERE id = ?", (course_id,))
    g.db.commit()
    flash(f"Course {course['code']} deleted.", "info")
    return redirect(url_for("admin_courses"))


@app.route("/admin/courses/<int:course_id>/enrollments", methods=["GET", "POST"])
@admin_required
def admin_course_enrollments(course_id: int):
    """Fetch or update enrolled students for a course."""
    course = g.db.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
    if course is None:
        if request.method == "GET":
            return jsonify({"error": "Course not found"}), 404
        flash("Course not found.", "danger")
        return redirect(url_for("admin_courses"))

    if request.method == "GET":
        rows = g.db.execute(
            "SELECT student_id FROM enrollments WHERE course_id = ?", (course_id,)
        ).fetchall()
        return jsonify(
            {
                "course": dict(course),
                "enrolled_student_ids": [r["student_id"] for r in rows],
            }
        )

    selected_ids = [int(sid) for sid in request.form.getlist("student_ids") if sid.isdigit()]
    cur = g.db.cursor()
    cur.execute("DELETE FROM enrollments WHERE course_id = ?", (course_id,))
    for sid in selected_ids:
        cur.execute(
            "INSERT OR IGNORE INTO enrollments (student_id, course_id) VALUES (?, ?)",
            (sid, course_id),
        )
    g.db.commit()
    flash(
        f"Updated enrollments for {course['code']} ({len(selected_ids)} students enrolled).",
        "success",
    )
    return redirect(url_for("admin_courses"))


# ---------------------------------------------------------------------------
# Attendance Management (Admin)
# ---------------------------------------------------------------------------


@app.route("/admin/attendance", methods=["GET", "POST"])
@admin_required
def admin_attendance():
    """Mark daily attendance by course and view attendance logs/reports."""
    courses = g.db.execute("SELECT id, code, name FROM courses ORDER BY code").fetchall()

    if request.method == "POST":
        course_id = safe_int(request.form.get("course_id"), 0)
        att_date = (request.form.get("date") or today_iso()).strip()
        if not course_id or not att_date:
            flash("Please choose a valid course and date.", "danger")
            return redirect(url_for("admin_attendance"))

        enrolled = g.db.execute(
            "SELECT student_id FROM enrollments WHERE course_id = ?", (course_id,)
        ).fetchall()
        cur = g.db.cursor()
        saved_count = 0
        for row in enrolled:
            sid = row["student_id"]
            status = request.form.get(f"status_{sid}", "Present")
            if status not in ("Present", "Absent", "Late"):
                status = "Present"
            remarks = (request.form.get(f"remarks_{sid}") or "").strip()
            cur.execute(
                """
                INSERT INTO attendance (student_id, course_id, date, status, remarks)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(student_id, course_id, date)
                DO UPDATE SET status = excluded.status, remarks = excluded.remarks, marked_at = datetime('now')
                """,
                (sid, course_id, att_date, status, remarks),
            )
            saved_count += 1
        g.db.commit()
        flash(f"Saved attendance for {saved_count} students on {att_date}.", "success")
        return redirect(url_for("admin_attendance", course_id=course_id, date=att_date))

    selected_course_id = safe_int(
        request.args.get("course_id"), courses[0]["id"] if courses else 0
    )
    selected_date = (request.args.get("date") or today_iso()).strip()
    filter_status = (request.args.get("filter_status") or "").strip()
    filter_student = (request.args.get("q") or "").strip().lower()

    enrolled_students = []
    if selected_course_id:
        enrolled_students = g.db.execute(
            """
            SELECT
                s.id, s.roll_number, s.full_name, s.department, s.semester,
                COALESCE(a.status, 'Present') AS current_status,
                COALESCE(a.remarks, '') AS current_remarks,
                CASE WHEN a.id IS NOT NULL THEN 1 ELSE 0 END AS already_marked
            FROM enrollments e
            JOIN students s ON s.id = e.student_id
            LEFT JOIN attendance a
                ON a.student_id = s.id AND a.course_id = e.course_id AND a.date = ?
            WHERE e.course_id = ?
            ORDER BY s.roll_number
            """,
            (selected_date, selected_course_id),
        ).fetchall()

    # Attendance log with filters
    log_sql = """
        SELECT
            a.id, a.date, a.status, a.remarks,
            s.id AS student_id, s.roll_number, s.full_name,
            c.id AS course_id, c.code AS course_code, c.name AS course_name
        FROM attendance a
        JOIN students s ON s.id = a.student_id
        JOIN courses c ON c.id = a.course_id
        WHERE 1=1
    """
    log_params = []
    if request.args.get("log_course_id") and request.args.get("log_course_id").isdigit():
        log_sql += " AND c.id = ?"
        log_params.append(int(request.args.get("log_course_id")))
    if filter_status:
        log_sql += " AND a.status = ?"
        log_params.append(filter_status)
    if filter_student:
        log_sql += " AND (LOWER(s.full_name) LIKE ? OR LOWER(s.roll_number) LIKE ?)"
        like = f"%{filter_student}%"
        log_params.extend([like, like])

    log_sql += " ORDER BY a.date DESC, c.code, s.roll_number LIMIT 100"
    attendance_logs = g.db.execute(log_sql, log_params).fetchall()

    return render_template(
        "admin/attendance.html",
        courses=courses,
        selected_course_id=selected_course_id,
        selected_date=selected_date,
        enrolled_students=enrolled_students,
        attendance_logs=attendance_logs,
        filters={
            "log_course_id": request.args.get("log_course_id", ""),
            "filter_status": filter_status,
            "q": request.args.get("q", ""),
        },
    )


@app.route("/admin/attendance/<int:att_id>/delete", methods=["POST"])
@admin_required
def admin_delete_attendance(att_id: int):
    """Delete an attendance entry."""
    g.db.execute("DELETE FROM attendance WHERE id = ?", (att_id,))
    g.db.commit()
    flash("Attendance entry removed.", "info")
    return redirect(url_for("admin_attendance"))


# ---------------------------------------------------------------------------
# Marks & Results Management (Admin)
# ---------------------------------------------------------------------------


@app.route("/admin/marks")
@admin_required
def admin_marks():
    """Manage marks, grades, and student assessment results."""
    q = (request.args.get("q") or "").strip().lower()
    course_id = (request.args.get("course_id") or "").strip()
    exam_type = (request.args.get("exam_type") or "").strip()

    sql = """
        SELECT
            m.*,
            s.roll_number, s.full_name, s.department,
            c.code AS course_code, c.name AS course_name
        FROM marks m
        JOIN students s ON s.id = m.student_id
        JOIN courses c ON c.id = m.course_id
        WHERE 1=1
    """
    params = []
    if q:
        sql += " AND (LOWER(s.full_name) LIKE ? OR LOWER(s.roll_number) LIKE ? OR LOWER(c.code) LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like])
    if course_id and course_id.isdigit():
        sql += " AND m.course_id = ?"
        params.append(int(course_id))
    if exam_type:
        sql += " AND m.exam_type = ?"
        params.append(exam_type)

    sql += " ORDER BY m.recorded_at DESC, s.roll_number"
    raw_marks = g.db.execute(sql, params).fetchall()

    marks = []
    passed_count = 0
    total_pct = 0.0
    highest_pct = 0.0
    for row in raw_marks:
        item = dict(row)
        grade_info = calculate_grade(row["score"], row["max_score"])
        item.update(grade_info)
        marks.append(item)
        total_pct += grade_info["percentage"]
        highest_pct = max(highest_pct, grade_info["percentage"])
        if grade_info["passed"]:
            passed_count += 1

    summary = {
        "count": len(marks),
        "avg_pct": round(total_pct / len(marks), 1) if marks else 0.0,
        "highest_pct": round(highest_pct, 1),
        "pass_rate": round((passed_count / len(marks)) * 100, 1) if marks else 0.0,
    }

    courses = g.db.execute("SELECT id, code, name FROM courses ORDER BY code").fetchall()
    students = g.db.execute(
        "SELECT id, roll_number, full_name FROM students ORDER BY roll_number"
    ).fetchall()

    return render_template(
        "admin/marks.html",
        marks=marks,
        summary=summary,
        courses=courses,
        students=students,
        filters={
            "q": request.args.get("q", ""),
            "course_id": course_id,
            "exam_type": exam_type,
        },
    )


@app.route("/admin/marks/save", methods=["POST"])
@admin_required
def admin_save_mark():
    """Add or update a student's marks for a course and exam type."""
    mark_id = safe_int(request.form.get("mark_id"), 0)
    student_id = safe_int(request.form.get("student_id"), 0)
    course_id = safe_int(request.form.get("course_id"), 0)
    exam_type = (request.form.get("exam_type") or "Final Exam").strip()
    score = safe_float(request.form.get("score"), -1)
    max_score = safe_float(request.form.get("max_score"), 100)
    remarks = (request.form.get("remarks") or "").strip()

    if student_id <= 0 or course_id <= 0:
        flash("Please select both a student and a course.", "danger")
        return redirect(url_for("admin_marks"))

    if max_score <= 0 or score < 0 or score > max_score:
        flash("Score must be between 0 and the maximum marks.", "danger")
        return redirect(url_for("admin_marks"))

    cur = g.db.cursor()
    # Ensure student is enrolled in the course
    cur.execute(
        "INSERT OR IGNORE INTO enrollments (student_id, course_id) VALUES (?, ?)",
        (student_id, course_id),
    )

    if mark_id > 0:
        cur.execute(
            """
            UPDATE marks
            SET student_id = ?, course_id = ?, exam_type = ?, score = ?, max_score = ?, remarks = ?, recorded_at = datetime('now')
            WHERE id = ?
            """,
            (student_id, course_id, exam_type, score, max_score, remarks, mark_id),
        )
        flash("Marks updated successfully.", "success")
    else:
        cur.execute(
            """
            INSERT INTO marks (student_id, course_id, exam_type, score, max_score, remarks)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(student_id, course_id, exam_type)
            DO UPDATE SET score = excluded.score, max_score = excluded.max_score, remarks = excluded.remarks, recorded_at = datetime('now')
            """,
            (student_id, course_id, exam_type, score, max_score, remarks),
        )
        flash("Marks recorded successfully.", "success")

    g.db.commit()
    return redirect(url_for("admin_marks"))


@app.route("/admin/marks/<int:mark_id>/delete", methods=["POST"])
@admin_required
def admin_delete_mark(mark_id: int):
    """Delete a mark record."""
    g.db.execute("DELETE FROM marks WHERE id = ?", (mark_id,))
    g.db.commit()
    flash("Marks record deleted.", "info")
    return redirect(url_for("admin_marks"))


@app.route("/api/course/<int:course_id>/students")
@admin_required
def api_course_students(course_id: int):
    """Return students enrolled in a given course."""
    rows = g.db.execute(
        """
        SELECT s.id, s.roll_number, s.full_name
        FROM enrollments e
        JOIN students s ON s.id = e.student_id
        WHERE e.course_id = ?
        ORDER BY s.roll_number
        """,
        (course_id,),
    ).fetchall()
    return jsonify({"students": [dict(r) for r in rows]})


# ---------------------------------------------------------------------------
# Student Portal Routes
# ---------------------------------------------------------------------------


@app.route("/student/dashboard")
@student_required
def student_dashboard():
    """Student personal dashboard showing KPIs, courses, attendance, and results."""
    sid = g.student["id"]
    metrics = _student_metrics(g.db, sid)

    enrolled_courses = g.db.execute(
        """
        SELECT
            c.*,
            (SELECT COUNT(*) FROM attendance a WHERE a.student_id = ? AND a.course_id = c.id) AS total_classes,
            (SELECT SUM(CASE WHEN a.status = 'Present' THEN 1 WHEN a.status = 'Late' THEN 0.5 ELSE 0 END)
             FROM attendance a WHERE a.student_id = ? AND a.course_id = c.id) AS attended_classes
        FROM courses c
        JOIN enrollments e ON e.course_id = c.id
        WHERE e.student_id = ?
        ORDER BY c.code
        """,
        (sid, sid, sid),
    ).fetchall()

    course_cards = []
    for c in enrolled_courses:
        d = dict(c)
        tot = d["total_classes"] or 0
        att = d["attended_classes"] or 0
        d["attendance_pct"] = round((att / tot) * 100, 1) if tot > 0 else 0.0
        course_cards.append(d)

    recent_marks_raw = g.db.execute(
        """
        SELECT m.*, c.code AS course_code, c.name AS course_name
        FROM marks m
        JOIN courses c ON c.id = m.course_id
        WHERE m.student_id = ?
        ORDER BY m.recorded_at DESC
        LIMIT 6
        """,
        (sid,),
    ).fetchall()
    recent_marks = []
    for m in recent_marks_raw:
        item = dict(m)
        item.update(calculate_grade(m["score"], m["max_score"]))
        recent_marks.append(item)

    recent_attendance = g.db.execute(
        """
        SELECT a.*, c.code AS course_code, c.name AS course_name
        FROM attendance a
        JOIN courses c ON c.id = a.course_id
        WHERE a.student_id = ?
        ORDER BY a.date DESC
        LIMIT 6
        """,
        (sid,),
    ).fetchall()

    return render_template(
        "student/dashboard.html",
        metrics=metrics,
        course_cards=course_cards,
        recent_marks=recent_marks,
        recent_attendance=recent_attendance,
    )


@app.route("/student/courses")
@student_required
def student_courses():
    """Browse enrolled courses and course catalog."""
    sid = g.student["id"]
    enrolled_ids = {
        r["course_id"]
        for r in g.db.execute(
            "SELECT course_id FROM enrollments WHERE student_id = ?", (sid,)
        ).fetchall()
    }
    all_courses = g.db.execute(
        """
        SELECT c.*, COUNT(e.student_id) AS enrolled_count
        FROM courses c
        LEFT JOIN enrollments e ON e.course_id = c.id
        GROUP BY c.id
        ORDER BY c.code
        """
    ).fetchall()

    return render_template(
        "student/courses.html",
        all_courses=all_courses,
        enrolled_ids=enrolled_ids,
    )


@app.route("/student/courses/<int:course_id>/toggle", methods=["POST"])
@student_required
def student_toggle_course(course_id: int):
    """Enroll in or drop a course for the logged-in student."""
    sid = g.student["id"]
    course = g.db.execute("SELECT code, name FROM courses WHERE id = ?", (course_id,)).fetchone()
    if course is None:
        flash("Course not found.", "danger")
        return redirect(url_for("student_courses"))

    existing = g.db.execute(
        "SELECT id FROM enrollments WHERE student_id = ? AND course_id = ?",
        (sid, course_id),
    ).fetchone()

    if existing:
        g.db.execute("DELETE FROM enrollments WHERE id = ?", (existing["id"],))
        flash(f"Dropped {course['code']} - {course['name']}.", "info")
    else:
        g.db.execute(
            "INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)",
            (sid, course_id),
        )
        flash(f"Enrolled in {course['code']} - {course['name']}!", "success")

    g.db.commit()
    return redirect(url_for("student_courses"))


@app.route("/student/attendance")
@student_required
def student_attendance():
    """View personal attendance records and course-wise summary."""
    sid = g.student["id"]
    course_id = (request.args.get("course_id") or "").strip()
    status_filter = (request.args.get("status") or "").strip()

    sql = """
        SELECT a.*, c.code AS course_code, c.name AS course_name
        FROM attendance a
        JOIN courses c ON c.id = a.course_id
        WHERE a.student_id = ?
    """
    params = [sid]
    if course_id and course_id.isdigit():
        sql += " AND a.course_id = ?"
        params.append(int(course_id))
    if status_filter:
        sql += " AND a.status = ?"
        params.append(status_filter)

    sql += " ORDER BY a.date DESC, c.code"
    records = g.db.execute(sql, params).fetchall()

    per_course = g.db.execute(
        """
        SELECT
            c.id, c.code, c.name,
            COUNT(a.id) AS total,
            SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present_cnt,
            SUM(CASE WHEN a.status = 'Late' THEN 1 ELSE 0 END) AS late_cnt,
            SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) AS absent_cnt
        FROM enrollments e
        JOIN courses c ON c.id = e.course_id
        LEFT JOIN attendance a ON a.course_id = c.id AND a.student_id = e.student_id
        WHERE e.student_id = ?
        GROUP BY c.id
        ORDER BY c.code
        """,
        (sid,),
    ).fetchall()

    course_summary = []
    for c in per_course:
        d = dict(c)
        tot = d["total"] or 0
        eff = (d["present_cnt"] or 0) + 0.5 * (d["late_cnt"] or 0)
        d["pct"] = round((eff / tot) * 100, 1) if tot > 0 else 0.0
        course_summary.append(d)

    metrics = _student_metrics(g.db, sid)
    return render_template(
        "student/attendance.html",
        records=records,
        course_summary=course_summary,
        metrics=metrics,
        filters={"course_id": course_id, "status": status_filter},
    )


@app.route("/student/marks")
@student_required
def student_marks():
    """View student academic transcript and results."""
    sid = g.student["id"]
    rows = g.db.execute(
        """
        SELECT m.*, c.code AS course_code, c.name AS course_name, c.credits
        FROM marks m
        JOIN courses c ON c.id = m.course_id
        WHERE m.student_id = ?
        ORDER BY c.code, m.exam_type
        """,
        (sid,),
    ).fetchall()

    results = []
    for r in rows:
        item = dict(r)
        item.update(calculate_grade(r["score"], r["max_score"]))
        results.append(item)

    metrics = _student_metrics(g.db, sid)
    return render_template("student/marks.html", results=results, metrics=metrics)


@app.route("/student/profile", methods=["GET", "POST"])
@student_required
def student_profile():
    """Allow student to update personal contact info or password."""
    sid = g.student["id"]
    if request.method == "POST":
        action = request.form.get("action", "profile")
        if action == "password":
            current_pw = request.form.get("current_password") or ""
            new_pw = request.form.get("new_password") or ""
            confirm_pw = request.form.get("confirm_password") or ""
            user_row = g.db.execute(
                "SELECT password_hash FROM users WHERE id = ?", (g.user["id"],)
            ).fetchone()
            if not check_password_hash(user_row["password_hash"], current_pw):
                flash("Current password is incorrect.", "danger")
            elif len(new_pw) < 6:
                flash("New password must be at least 6 characters.", "danger")
            elif new_pw != confirm_pw:
                flash("New passwords do not match.", "danger")
            else:
                g.db.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?",
                    (generate_password_hash(new_pw), g.user["id"]),
                )
                g.db.commit()
                flash("Password updated successfully.", "success")
            return redirect(url_for("student_profile"))

        full_name = (request.form.get("full_name") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        gender = (request.form.get("gender") or g.student["gender"]).strip()
        dob = (request.form.get("date_of_birth") or "").strip()
        address = (request.form.get("address") or "").strip()

        if len(full_name) < 2:
            flash("Full name must be at least 2 characters.", "danger")
            return redirect(url_for("student_profile"))

        g.db.execute(
            """
            UPDATE students
            SET full_name = ?, phone = ?, gender = ?, date_of_birth = ?, address = ?
            WHERE id = ?
            """,
            (full_name, phone, gender, dob, address, sid),
        )
        g.db.execute(
            "UPDATE users SET full_name = ? WHERE id = ?",
            (full_name, g.user["id"]),
        )
        g.db.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("student_profile"))

    metrics = _student_metrics(g.db, sid)
    return render_template("student/profile.html", metrics=metrics)


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
