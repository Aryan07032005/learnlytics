"""Courses, topics and learning materials."""
import io

from flask import Blueprint, g, jsonify, request, send_file

from .. import db
from ..errors import ApiError
from ..security import body, login_required, require_course, text

bp = Blueprint("courses", __name__)


@bp.get("/courses")
@login_required()
def list_courses():
    u = g.user
    search = f"%{request.args.get('q', '')}%"
    return jsonify(db.query(
        """SELECT c.id, c.code, c.title, c.description, c.instructor_id, i.name AS instructor,
                  (SELECT count(*) FROM enrollments e WHERE e.course_id=c.id)::int AS students
           FROM courses c LEFT JOIN users i ON i.id=c.instructor_id
           WHERE (c.title ILIKE %s OR c.code ILIKE %s)
             AND (%s='admin'
                  OR (%s='instructor' AND c.instructor_id=%s)
                  OR EXISTS (SELECT 1 FROM enrollments e WHERE e.course_id=c.id AND e.student_id=%s))
           ORDER BY c.code""",
        (search, search, u["role"], u["role"], u["id"], u["id"])))


@bp.get("/courses/<int:course_id>")
@login_required()
def get_course(course_id):
    course = require_course(course_id)
    course["topics"] = db.query("SELECT id, name FROM topics WHERE course_id=%s ORDER BY name", (course_id,))
    return jsonify(course)


@bp.post("/courses/<int:course_id>/topics")
@login_required("admin", "instructor")
def add_topic(course_id):
    require_course(course_id, manage=True)
    name = text(body(), "name", "Topic name", limit=100)
    row = db.one("INSERT INTO topics (course_id,name) VALUES (%s,%s) ON CONFLICT DO NOTHING RETURNING id",
                 (course_id, name))
    if not row:
        raise ApiError("That topic already exists", 409)
    return jsonify(row), 201


def require_topic(course_id, topic_id):
    topic = db.one("SELECT * FROM topics WHERE id=%s AND course_id=%s", (topic_id, course_id))
    if not topic:
        raise ApiError("Choose a topic from this course")
    return topic


@bp.get("/courses/<int:course_id>/materials")
@login_required()
def list_materials(course_id):
    require_course(course_id)
    search = f"%{request.args.get('q', '')}%"
    topic = request.args.get("topic_id", type=int) or 0
    return jsonify(db.query(
        """SELECT m.id, m.title, m.content_text, m.url, m.file_name, m.topic_id, t.name AS topic
           FROM materials m JOIN topics t ON t.id=m.topic_id
           WHERE m.course_id=%s AND (m.title ILIKE %s OR m.content_text ILIKE %s)
             AND (%s=0 OR m.topic_id=%s)
           ORDER BY t.name, m.title""", (course_id, search, search, topic, topic)))


def extract_text(name, data):
    """Get plain text out of an uploaded file so the AI can write questions from it."""
    extension = name.rsplit(".", 1)[-1].lower()
    if extension in ("txt", "md"):
        return data.decode("utf-8", errors="replace").replace("\x00", "")
    if extension == "pdf":
        from pypdf import PdfReader
        try:
            pages = PdfReader(io.BytesIO(data)).pages
            return "\n".join(p.extract_text() or "" for p in pages).replace("\x00", "")
        except Exception:
            raise ApiError("Could not read that PDF")
    raise ApiError("Upload a PDF, TXT or MD file")


@bp.post("/courses/<int:course_id>/materials")
@login_required("admin", "instructor")
def add_material(course_id):
    require_course(course_id, manage=True)
    form = request.form
    topic = require_topic(course_id, form.get("topic_id", type=int))
    title = text(form, "title", "Title", limit=150)
    content = text(form, "content_text", "Notes", required=False, limit=50000)
    url = text(form, "url", "Link", required=False)
    if url and not url.startswith(("http://", "https://")):
        raise ApiError("Link must start with http:// or https://")
    file_name, file_data = None, None
    upload = request.files.get("file")
    if upload and upload.filename:
        file_name, file_data = upload.filename[:200], upload.read()
        content = (content + "\n" + extract_text(file_name, file_data))[:50000].strip()
    if not (content or url or file_data):
        raise ApiError("Add notes, a link or a file")
    row = db.one("""INSERT INTO materials (course_id,topic_id,title,content_text,url,file_name,file_data)
                    VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
                 (course_id, topic["id"], title, content, url, file_name, file_data))
    return jsonify(row), 201


def _material(material_id, manage=False):
    material = db.one("SELECT * FROM materials WHERE id=%s", (material_id,))
    if not material:
        raise ApiError("Material not found", 404)
    require_course(material["course_id"], manage)
    return material


@bp.get("/materials/<int:material_id>/file")
@login_required()
def download(material_id):
    material = _material(material_id)
    if material["file_data"] is None:
        raise ApiError("This material has no file", 404)
    return send_file(io.BytesIO(bytes(material["file_data"])), as_attachment=True,
                     download_name=material["file_name"])


@bp.delete("/materials/<int:material_id>")
@login_required("admin", "instructor")
def delete_material(material_id):
    _material(material_id, manage=True)
    db.run("DELETE FROM materials WHERE id=%s", (material_id,))
    return jsonify(ok=True)
