"""Question bank: manual questions, AI generation, review and approval."""
import json

from flask import Blueprint, jsonify, request

from .. import db
from ..errors import ApiError
from ..security import body, login_required, number, require_course, text
from ..services import ai
from .courses import require_topic

bp = Blueprint("questions", __name__)
DIFFICULTIES = ("easy", "medium", "hard")


def _difficulty(data):
    if data.get("difficulty") not in DIFFICULTIES:
        raise ApiError("Choose a difficulty")
    return data["difficulty"]


def _fields(data):
    options = data.get("options")
    if not isinstance(options, list) or len(options) != 4:
        raise ApiError("Give exactly four options")
    options = [str(o).strip() for o in options]
    if not all(options) or len(set(options)) != 4:
        raise ApiError("The four options must be filled in and different")
    return (text(data, "text", "Question"), json.dumps(options),
            number(data, "correct_index", 0, 3, "Correct option"),
            text(data, "explanation", required=False), _difficulty(data))


def _insert(course_id, topic_id, fields, source, status):
    return db.one("""INSERT INTO questions
        (course_id,topic_id,text,options,correct_index,explanation,difficulty,source,status)
        VALUES (%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s) RETURNING id""",
        (course_id, topic_id, *fields, source, status))


@bp.get("/courses/<int:course_id>/questions")
@login_required("admin", "instructor")
def list_questions(course_id):
    require_course(course_id, manage=True)
    a = request.args
    status, difficulty, topic = a.get("status", ""), a.get("difficulty", ""), a.get("topic_id", type=int) or 0
    return jsonify(db.query(
        """SELECT q.*, t.name AS topic,
              EXISTS (SELECT 1 FROM assessment_questions aq JOIN assessments x ON x.id=aq.assessment_id
                      WHERE aq.question_id=q.id AND x.is_published) AS locked
           FROM questions q JOIN topics t ON t.id=q.topic_id
           WHERE q.course_id=%s AND q.text ILIKE %s AND (%s='' OR q.status=%s)
             AND (%s='' OR q.difficulty=%s) AND (%s=0 OR q.topic_id=%s)
           ORDER BY (q.status='pending') DESC, q.id DESC""",
        (course_id, f"%{a.get('q', '')}%", status, status, difficulty, difficulty, topic, topic)))


@bp.post("/courses/<int:course_id>/questions")
@login_required("admin", "instructor")
def add_question(course_id):
    require_course(course_id, manage=True)
    data = body()
    topic = require_topic(course_id, data.get("topic_id"))
    return jsonify(_insert(course_id, topic["id"], _fields(data), "manual", "approved")), 201


@bp.post("/courses/<int:course_id>/questions/generate")
@login_required("admin", "instructor")
def generate(course_id):
    course = require_course(course_id, manage=True)
    data = body()
    topic = require_topic(course_id, data.get("topic_id"))
    difficulty, count = _difficulty(data), number(data, "count", 1, 10, "Number of questions")
    material = ""
    if data.get("material_id"):
        row = db.one("SELECT content_text FROM materials WHERE id=%s AND course_id=%s",
                     (data["material_id"], course_id))
        if not row or not row["content_text"].strip():
            raise ApiError("That material has no readable text")
        material = row["content_text"]
    items = ai.generate(course["title"], topic["name"], difficulty, count, material)
    for q in items:  # AI questions always start as 'pending'
        _insert(course_id, topic["id"],
                (q["text"], json.dumps(q["options"]), q["correct_index"], q["explanation"], difficulty),
                "ai", "pending")
    return jsonify(created=len(items)), 201


def _editable(question_id):
    question = db.one("SELECT * FROM questions WHERE id=%s", (question_id,))
    if not question:
        raise ApiError("Question not found", 404)
    require_course(question["course_id"], manage=True)
    if db.one("""SELECT 1 FROM assessment_questions aq JOIN assessments a ON a.id=aq.assessment_id
                 WHERE aq.question_id=%s AND a.is_published""", (question_id,)):
        raise ApiError("This question is in a published assessment and is locked", 409)
    return question


@bp.put("/questions/<int:question_id>")
@login_required("admin", "instructor")
def edit_question(question_id):
    question = _editable(question_id)
    data = body()
    topic = require_topic(question["course_id"], data.get("topic_id"))
    db.run("""UPDATE questions SET text=%s,options=%s::jsonb,correct_index=%s,explanation=%s,
              difficulty=%s,topic_id=%s WHERE id=%s""", (*_fields(data), topic["id"], question_id))
    return jsonify(ok=True)


@bp.post("/questions/<int:question_id>/review")
@login_required("admin", "instructor")
def review(question_id):
    _editable(question_id)
    status = body().get("status")
    if status not in ("approved", "rejected"):
        raise ApiError("Choose approve or reject")
    db.run("UPDATE questions SET status=%s WHERE id=%s", (status, question_id))
    if status == "rejected":
        db.run("DELETE FROM assessment_questions WHERE question_id=%s", (question_id,))
    return jsonify(ok=True)
