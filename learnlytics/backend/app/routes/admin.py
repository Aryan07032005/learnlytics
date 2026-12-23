"""Admin: manage students, instructors, courses and enrolments."""
import psycopg
from flask import Blueprint, g, jsonify, request
from werkzeug.security import generate_password_hash

from .. import db
from ..errors import ApiError
from ..security import body, login_required, require_course, text

bp = Blueprint("admin", __name__)


@bp.get("/users")
@login_required("admin")
def list_users():
    search = f"%{request.args.get('q', '')}%"
    role = request.args.get("role", "")
    return jsonify(db.query(
        """SELECT id, name, email, role, is_active FROM users
           WHERE (name ILIKE %s OR email ILIKE %s) AND (%s = '' OR role = %s)
           ORDER BY role, name""", (search, search, role, role)))


def _password(data):
    password = str(data.get("password", ""))
    if len(password) < 8:
        raise ApiError("Password needs at least 8 characters")
    return generate_password_hash(password)


def _email(data):
    email = text(data, "email", "Email", limit=200).lower()
    if "@" not in email:
        raise ApiError("Enter a valid email")
    return email


@bp.post("/users")
@login_required("admin")
def create_user():
    data = body()
    role = data.get("role")
    if role not in ("admin", "instructor", "student"):
        raise ApiError("Choose a role")
    try:
        row = db.one("INSERT INTO users (name,email,password_hash,role) VALUES (%s,%s,%s,%s) RETURNING id",
                     (text(data, "name", "Name", limit=100), _email(data), _password(data), role))
    except psycopg.IntegrityError:
        raise ApiError("That email is already registered", 409)
    return jsonify(row), 201


@bp.put("/users/<int:user_id>")
@login_required("admin")
def update_user(user_id):
    data = body()
    active = bool(data.get("is_active", True))
    if user_id == g.user["id"] and not active:
        raise ApiError("You cannot deactivate yourself")
    try:
        if not db.run("UPDATE users SET name=%s, email=%s, is_active=%s WHERE id=%s",
                      (text(data, "name", "Name", limit=100), _email(data), active, user_id)):
            raise ApiError("User not found", 404)
    except psycopg.IntegrityError:
        raise ApiError("That email is already registered", 409)
    if data.get("password"):
        db.run("UPDATE users SET password_hash=%s WHERE id=%s", (_password(data), user_id))
    return jsonify(ok=True)


def _course_fields(data):
    instructor_id = data.get("instructor_id") or None
    if instructor_id and not db.one(
            "SELECT 1 FROM users WHERE id=%s AND role='instructor' AND is_active", (instructor_id,)):
        raise ApiError("Choose an active instructor")
    return (text(data, "code", "Course code", limit=20).upper(),
            text(data, "title", "Title", limit=150),
            text(data, "description", required=False), instructor_id)


@bp.post("/courses")
@login_required("admin")
def create_course():
    try:
        row = db.one("INSERT INTO courses (code,title,description,instructor_id) VALUES (%s,%s,%s,%s) RETURNING id",
                     _course_fields(body()))
    except psycopg.IntegrityError:
        raise ApiError("That course code already exists", 409)
    return jsonify(row), 201


@bp.put("/courses/<int:course_id>")
@login_required("admin")
def update_course(course_id):
    require_course(course_id, manage=True)
    try:
        db.run("UPDATE courses SET code=%s,title=%s,description=%s,instructor_id=%s WHERE id=%s",
               _course_fields(body()) + (course_id,))
    except psycopg.IntegrityError:
        raise ApiError("That course code already exists", 409)
    return jsonify(ok=True)


@bp.delete("/courses/<int:course_id>")
@login_required("admin")
def delete_course(course_id):
    db.run("DELETE FROM courses WHERE id=%s", (course_id,))
    return jsonify(ok=True)


@bp.get("/courses/<int:course_id>/students")
@login_required("admin", "instructor")
def course_students(course_id):
    require_course(course_id, manage=True)
    # Admins also see who is NOT enrolled, so they can add them.
    join = "LEFT JOIN" if g.user["role"] == "admin" else "JOIN"
    return jsonify(db.query(
        f"""SELECT u.id, u.name, u.email, e.course_id IS NOT NULL AS enrolled FROM users u
            {join} enrollments e ON e.student_id=u.id AND e.course_id=%s
            WHERE u.role='student' AND u.is_active ORDER BY u.name""", (course_id,)))


@bp.put("/courses/<int:course_id>/students/<int:student_id>")
@login_required("admin")
def set_enrolment(course_id, student_id):
    require_course(course_id, manage=True)
    if body().get("enrolled"):
        if not db.one("SELECT 1 FROM users WHERE id=%s AND role='student'", (student_id,)):
            raise ApiError("Student not found", 404)
        db.run("INSERT INTO enrollments VALUES (%s,%s) ON CONFLICT DO NOTHING", (course_id, student_id))
    else:
        db.run("DELETE FROM enrollments WHERE course_id=%s AND student_id=%s", (course_id, student_id))
    return jsonify(ok=True)
