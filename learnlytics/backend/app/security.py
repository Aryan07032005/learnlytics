"""Who is logged in, and what are they allowed to touch."""
from functools import wraps

from flask import g, request, session

from . import db
from .errors import ApiError


def login_required(*roles):
    """@login_required() = any user; @login_required('admin') = admins only."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = db.one("SELECT id, name, email, role FROM users WHERE id=%s AND is_active",
                          (session.get("user_id"),)) if session.get("user_id") else None
            if not user:
                raise ApiError("Please log in", 401)
            if roles and user["role"] not in roles:
                raise ApiError("You do not have permission to do this", 403)
            g.user = user
            return view(*args, **kwargs)
        return wrapped
    return decorator


def require_course(course_id, manage=False):
    """Admin: every course. Instructor: own courses. Student: enrolled courses only."""
    course = db.one("SELECT * FROM courses WHERE id=%s", (course_id,))
    if not course:
        raise ApiError("Course not found", 404)
    user = g.user
    if user["role"] == "admin":
        return course
    if user["role"] == "instructor" and course["instructor_id"] == user["id"]:
        return course
    if user["role"] == "student" and not manage and db.one(
            "SELECT 1 FROM enrollments WHERE course_id=%s AND student_id=%s",
            (course_id, user["id"])):
        return course
    raise ApiError("You do not have access to this course", 403)


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("Invalid request body")
    return data


def text(data, key, label=None, required=True, limit=2000):
    value = str(data.get(key) or "").strip()
    if required and not value:
        raise ApiError(f"{label or key} is required")
    if len(value) > limit:
        raise ApiError(f"{label or key} is too long")
    return value


def number(data, key, low, high, label=None):
    try:
        value = int(data.get(key))
    except (TypeError, ValueError):
        raise ApiError(f"{label or key} must be a number")
    if not low <= value <= high:
        raise ApiError(f"{label or key} must be between {low} and {high}")
    return value
