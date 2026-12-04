# EduPulse Student Management System

A full-stack, responsive **Student Management System** built with **Python Flask**, **SQLite**, **HTML5**, **CSS3**, and **Vanilla JavaScript**.

## Features
- **Authentication & Registration**: Secure password hashing (`werkzeug.security`), role-based access control (`admin` and `student`), and student self-registration with automatic Student Roll Number generation.
- **Admin Dashboard**: Institutional KPIs, interactive SVG charts (attendance breakdown & grade distribution), course enrollment progress, low-attendance alerts (`< 75%`), and top-performing students.
- **Student CRUD & Live Search/Filter**: Add, view, edit, and delete student profiles with real-time search (name, roll number, email, phone) and multi-filtering by department, semester, course, status, and sort order.
- **Course Management**: Create, update, and delete courses, and manage student course enrollments via an interactive checklist modal.
- **Attendance Management**: Daily course roll-call sheet (`Present`, `Late`, `Absent`) with bulk mark actions, remarks, and filterable attendance history logs.
- **Marks & Results Management**: Record and edit exam scores with automatic percentage, letter grade (`A+` to `F`), GPA points, and pass/fail status computation.
- **Student Portal**: Personal dashboard, course catalog self-enrollment/dropping, course-wise attendance breakdown, printable academic transcript, and profile/password settings.
- **Responsive Design**: Desktop sidebar + mobile off-canvas drawer, fluid grids, and print-ready transcripts.

## Project Structure
```text
student-management-system/
├── app.py                  # Flask application, routes, auth decorators, JSON APIs
├── db.py                   # SQLite schema initialization and realistic seed data
├── utils.py                # Grade calculation, validation, and date helpers
├── requirements.txt        # Python dependencies
├── database/
│   └── sms.db              # SQLite database (auto-created on startup)
├── static/
│   ├── css/
│   │   └── style.css       # Modern responsive stylesheet
│   └── js/
│       └── main.js         # Modals, live search, SVG charts, attendance/marks controls
└── templates/
    ├── base.html
    ├── auth/
    │   ├── login.html
    │   └── register.html
    ├── admin/
    │   ├── dashboard.html
    │   ├── students.html
    │   ├── courses.html
    │   ├── attendance.html
    │   └── marks.html
    └── student/
        ├── dashboard.html
        ├── courses.html
        ├── attendance.html
        ├── marks.html
        └── profile.html
```

## How to Run Locally

1. **Navigate to the project folder**:
   ```bash
   cd student-management-system
   ```

2. **(Optional) Create and activate a virtual environment**:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Flask application**:
   ```bash
   python app.py
   ```

5. **Open in your browser**:
   Visit `http://127.0.0.1:5000`

## Demo Accounts (Pre-Seeded)
- **Administrator**: `admin@edupulse.edu` / `admin123`
- **Student**: `aarav@edupulse.edu` / `student123` (or register a brand-new student account from `/register`)
