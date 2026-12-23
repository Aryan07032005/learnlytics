"""Taking a test: start, autosave, submit, result."""
from flask import Blueprint, g, jsonify

from .. import db
from ..errors import ApiError
from ..security import body, login_required, number, require_course
from ..services.grading import finalize_expired, grade
from .assessments import get_assessment

bp = Blueprint("attempts", __name__)


@bp.post("/assessments/<int:assessment_id>/start")
@login_required("student")
def start(assessment_id):
    """Start, or resume the same attempt. The end time is fixed on the first start."""
    assessment = get_assessment(assessment_id, lock="FOR SHARE")
    existing = db.one("SELECT id FROM attempts WHERE assessment_id=%s AND student_id=%s",
                      (assessment_id, g.user["id"]))
    if existing:
        return jsonify(existing)
    if not assessment["is_published"] or assessment["results_released"]:
        raise ApiError("This assessment is not open", 409)
    db.run("""INSERT INTO attempts (assessment_id,student_id,expires_at)
              VALUES (%s,%s, now() + make_interval(mins => %s))
              ON CONFLICT (assessment_id,student_id) DO NOTHING""",
           (assessment_id, g.user["id"], assessment["duration_minutes"]))
    return jsonify(db.one("SELECT id FROM attempts WHERE assessment_id=%s AND student_id=%s",
                          (assessment_id, g.user["id"]))), 201


def _attempt(attempt_id, lock=""):
    attempt = db.one(f"SELECT * FROM attempts WHERE id=%s {lock}", (attempt_id,))
    if not attempt or (g.user["role"] == "student" and attempt["student_id"] != g.user["id"]):
        raise ApiError("Attempt not found", 404)
    assessment = db.one("SELECT * FROM assessments WHERE id=%s", (attempt["assessment_id"],))
    require_course(assessment["course_id"], manage=g.user["role"] != "student")
    return attempt, assessment


@bp.get("/attempts/<int:attempt_id>")
@login_required()
def view(attempt_id):
    finalize_expired()
    attempt, assessment = _attempt(attempt_id)
    student = g.user["role"] == "student"
    submitted = attempt["submitted_at"] is not None
    released = assessment["results_released"]
    reveal = not student or released  # the ONLY switch that exposes correct answers
    result = {"id": attempt_id, "title": assessment["title"], "course_id": assessment["course_id"],
              "submitted": submitted, "released": released, "passing_percent": assessment["passing_percent"]}
    if not submitted:
        result["remaining_seconds"] = db.one(
            "SELECT GREATEST(0, EXTRACT(EPOCH FROM expires_at - now()))::int AS s FROM attempts WHERE id=%s",
            (attempt_id,))["s"]
    elif reveal:
        result.update({k: attempt[k] for k in ("score", "total", "percent", "passed")})
    if submitted and not reveal:
        return jsonify(result)

    columns = "q.id, q.text, q.options, s.selected_index"
    if submitted and reveal:
        columns += ", q.correct_index, q.explanation"
    result["questions"] = db.query(
        f"""SELECT {columns} FROM assessment_questions aq
            JOIN questions q ON q.id=aq.question_id
            LEFT JOIN answers s ON s.question_id=q.id AND s.attempt_id=%s
            WHERE aq.assessment_id=%s ORDER BY q.id""", (attempt_id, attempt["assessment_id"]))
    return jsonify(result)


def _open_attempt(attempt_id):
    finalize_expired()
    attempt, _ = _attempt(attempt_id, lock="FOR UPDATE")
    if attempt["submitted_at"]:
        raise ApiError("This assessment has already been submitted", 409)
    return attempt


@bp.put("/attempts/<int:attempt_id>/answer")
@login_required("student")
def save_answer(attempt_id):
    """Every click is saved, so a refresh or power cut loses nothing."""
    attempt = _open_attempt(attempt_id)
    data = body()
    question_id = number(data, "question_id", 1, 2_000_000_000)
    if not db.one("SELECT 1 FROM assessment_questions WHERE assessment_id=%s AND question_id=%s",
                  (attempt["assessment_id"], question_id)):
        raise ApiError("Question is not part of this assessment")
    db.run("""INSERT INTO answers VALUES (%s,%s,%s)
              ON CONFLICT (attempt_id,question_id) DO UPDATE SET selected_index=EXCLUDED.selected_index""",
           (attempt_id, question_id, number(data, "selected_index", 0, 3, "Option")))
    return jsonify(ok=True)


@bp.post("/attempts/<int:attempt_id>/submit")
@login_required("student")
def submit(attempt_id):
    _open_attempt(attempt_id)
    grade(attempt_id)
    return jsonify(ok=True)
