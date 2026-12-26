import time

import psycopg

from flask import Blueprint, g, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from .. import db
from ..errors import ApiError
from ..security import body, login_required, text

bp = Blueprint("auth", __name__)
_failures = {}  # (email, ip) -> times of recent wrong passwords


@bp.post("/login")
def login():
    data = body()
    email = text(data, "email", "Email").lower()
    key = (email, request.remote_addr)
    recent = [t for t in _failures.get(key, []) if time.time() - t < 300]
    if len(recent) >= 10:
        raise ApiError("Too many attempts. Try again in a few minutes.", 429)
    user = db.one("SELECT * FROM users WHERE email=%s AND is_active", (email,))
    if not user or not check_password_hash(user["password_hash"], str(data.get("password", ""))):
        _failures[key] = recent + [time.time()]
        raise ApiError("Wrong email or password", 401)
    _failures.pop(key, None)
    session.clear()
    session["user_id"] = user["id"]
    return jsonify({k: user[k] for k in ("id", "name", "email", "role")})


@bp.post("/register")
def register():
    """Public sign-up creates STUDENT accounts only. The role is never read from the request."""
    data = body()
    name = text(data, "name", "Name", limit=100)
    email = text(data, "email", "Email", limit=200).lower()
    password = str(data.get("password", ""))
    if "@" not in email:
        raise ApiError("Enter a valid email")
    if len(password) < 8:
        raise ApiError("Password needs at least 8 characters")
    try:
        user = db.one("""INSERT INTO users (name,email,password_hash,role) VALUES (%s,%s,%s,'student')
                         RETURNING id, name, email, role""", (name, email, generate_password_hash(password)))
    except psycopg.IntegrityError:
        raise ApiError("That email is already registered", 409)
    session.clear()
    session["user_id"] = user["id"]
    return jsonify(user), 201


@bp.post("/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@bp.get("/me")
@login_required()
def me():
    return jsonify(g.user)


@bp.get("/account")
@login_required()
def account():
    row = db.one("SELECT created_at FROM users WHERE id=%s", (g.user["id"],))
    return jsonify({**g.user, "created_at": row["created_at"]})


@bp.put("/account")
@login_required()
def update_account():
    name = text(body(), "name", "Name", limit=100)
    db.run("UPDATE users SET name=%s WHERE id=%s", (name, g.user["id"]))
    return jsonify({**g.user, "name": name})


@bp.post("/password")
@login_required()
def change_password():
    data = body()
    row = db.one("SELECT password_hash FROM users WHERE id=%s", (g.user["id"],))
    if not check_password_hash(row["password_hash"], str(data.get("current", ""))):
        raise ApiError("Current password is wrong")
    new = str(data.get("new", ""))
    if len(new) < 8:
        raise ApiError("New password needs at least 8 characters")
    db.run("UPDATE users SET password_hash=%s WHERE id=%s",
           (generate_password_hash(new), g.user["id"]))
    return jsonify(ok=True)
