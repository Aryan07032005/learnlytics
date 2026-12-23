"""Application factory: builds the Flask app and plugs in every module."""
import os
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from flask.json.provider import DefaultJSONProvider
from werkzeug.exceptions import HTTPException

from . import db
from .errors import ApiError


def load_env_file():
    """Read backend/.env for local development. Real environment variables win."""
    path = Path(__file__).resolve().parent.parent / ".env"
    if path.exists():
        for line in path.read_text().splitlines():
            key, sep, value = line.partition("=")
            if sep and not key.strip().startswith("#"):
                os.environ.setdefault(key.strip(), value.strip())


load_env_file()


class IsoJSON(DefaultJSONProvider):
    @staticmethod
    def default(o):
        return o.isoformat() if isinstance(o, datetime) else DefaultJSONProvider.default(o)


def create_app():
    app = Flask(__name__)
    app.json = IsoJSON(app)
    production = os.getenv("APP_ENV") == "production"
    secret = os.getenv("SECRET_KEY")
    if production and not secret:
        raise RuntimeError("SECRET_KEY must be set in production")
    app.config.update(
        SECRET_KEY=secret or "local-development-only",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=production,
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,  # 5 MB uploads
    )

    from .routes import admin, analytics, assessments, attempts, auth, courses, questions
    for module in (auth, admin, courses, questions, assessments, attempts, analytics):
        app.register_blueprint(module.bp, url_prefix="/api")

    db.init_app(app)

    @app.before_request
    def require_custom_header():
        # CSRF protection: other websites cannot add this header to a cross-site request.
        if request.method not in ("GET", "HEAD", "OPTIONS") and \
                request.headers.get("X-Requested-With") != "fetch":
            raise ApiError("Request blocked", 403)

    @app.errorhandler(ApiError)
    def api_error(e):
        return jsonify(error=e.message), e.status

    @app.errorhandler(HTTPException)
    def http_error(e):
        message = "File is larger than 5 MB" if e.code == 413 else e.description
        return jsonify(error=message), e.code

    @app.errorhandler(Exception)
    def unexpected(e):
        app.logger.exception(e)
        return jsonify(error="Something went wrong on the server"), 500

    @app.get("/")
    def index():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/api/health")
    def health():
        return jsonify(ok=True)

    return app
