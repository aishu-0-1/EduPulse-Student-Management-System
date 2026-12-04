"""Utility functions for grading, validation, and formatting."""

import re
from datetime import datetime


GRADE_SCALE = [
    (90, "A+", 4.0, "Outstanding"),
    (80, "A", 3.7, "Excellent"),
    (70, "B+", 3.3, "Very Good"),
    (60, "B", 3.0, "Good"),
    (50, "C", 2.3, "Average"),
    (40, "D", 1.5, "Pass"),
    (0, "F", 0.0, "Fail"),
]


def calculate_grade(score: float, max_score: float = 100.0) -> dict:
    """Compute percentage, letter grade, GPA points, and pass/fail status."""
    if max_score <= 0:
        max_score = 100.0
    pct = round((score / max_score) * 100.0, 2)
    pct = max(0.0, min(100.0, pct))
    for threshold, letter, gpa, remark in GRADE_SCALE:
        if pct >= threshold:
            return {
                "percentage": pct,
                "letter": letter,
                "gpa": gpa,
                "remark": remark,
                "passed": letter != "F",
            }
    return {
        "percentage": pct,
        "letter": "F",
        "gpa": 0.0,
        "remark": "Fail",
        "passed": False,
    }


def is_valid_email(email: str) -> bool:
    """Validate basic email format."""
    if not email:
        return False
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()))


def safe_float(value, default=0.0) -> float:
    """Safely convert a value to float."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_int(value, default=0) -> int:
    """Safely convert a value to int."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def today_iso() -> str:
    """Return today's date as YYYY-MM-DD."""
    return datetime.now().strftime("%Y-%m-%d")
