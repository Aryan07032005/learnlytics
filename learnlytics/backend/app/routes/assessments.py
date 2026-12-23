"""Create, publish and release assessments."""
from flask import Blueprint, g, jsonify

from .. import db
from ..errors import ApiError
from ..security import body, login_required, number, require_course, text
from ..services.grading import finalize_expired

bp = Blueprint("assessments", __name__)


def get_assessment(assessment_id, manage=False, lock=""):
    row = db.one(f"SELECT * FROM assessments WHERE id=%s {lock}", (assessment_id,))
    if not row:
        raise ApiError("Assessment not found", 404)
    require_course(row["course_id"], manage)
    return row


@bp.get("/courses/<int:course_id>/assessments")
@login_required()
def list_assessments(course_id):
    require_course(course_id)
    finalize_expired()
    student = g.user["role"] == "student"
    rows = db.query(
        """SELECT a.*,
             (SELECT count(*) FROM assessment_questions q WHERE q.assessment_id=a.id)::int AS question_count,
             (SELECT count(*) FROM attempts t WHERE t.assessment_id=a.id)::int AS attempt_count,
             m.id AS attempt_id, m.submitted_at
           FROM assessments a
           LEFT JOIN attempts m ON m.assessment_id=a.id AND m.student_id=%s
           WHERE a.course_id=%s AND (%s = FALSE OR a.is_published)
           ORDER BY a.id DESC""", (g.user["id"], course_id, student))
    if student:
        for row in rows:
            row.pop("attempt_count")
    return jsonify(rows)


def _settings(data):
    return (text(data, "title", "Title", limit=150),
            number(data, "duration_minutes", 1, 300, "Duration"),
            number(data, "passing_percent", 0, 100, "Passing percentage"))


def _set_questions(assessment, ids):
    if not isinstance(ids, list):
        raise ApiError("Choose questions")
    db.run("DELETE FROM assessment_questions WHERE assessment_id=%s", (assessment["id"],))
    for question_id in set(ids):
        added = db.run("""INSERT INTO assessment_questions
                          SELECT %s, id FROM questions WHERE id=%s AND course_id=%s AND status='approved'""",
                       (assessment["id"], question_id, assessment["course_id"]))
        if not added:
            raise ApiError("Only approved questions from this course can be used")


@bp.post("/courses/<int:course_id>/assessments")
@login_required("admin", "instructor")
def create(course_id):
    require_course(course_id, manage=True)
    data = body()
    row = db.one("""INSERT INTO assessments (course_id,title,duration_minutes,passing_percent)
                    VALUES (%s,%s,%s,%s) RETURNING id, course_id""", (course_id, *_settings(data)))
    _set_questions(row, data.get("question_ids", []))
    return jsonify(id=row["id"]), 201


@bp.get("/assessments/<int:assessment_id>")
@login_required("admin", "instructor")
def detail(assessment_id):
    row = get_assessment(assessment_id, manage=True)
    row["question_ids"] = [r["question_id"] for r in db.query(
        "SELECT question_id FROM assessment_questions WHERE assessment_id=%s", (assessment_id,))]
    return jsonify(row)


@bp.put("/assessments/<int:assessment_id>")
@login_required("admin", "instructor")
def update(assessment_id):
    row = get_assessment(assessment_id, manage=True, lock="FOR UPDATE")
    if row["is_published"]:
        raise ApiError("Unpublish the assessment before editing it", 409)
    data = body()
    db.run("UPDATE assessments SET title=%s,duration_minutes=%s,passing_percent=%s WHERE id=%s",
           (*_settings(data), assessment_id))
    _set_questions(row, data.get("question_ids", []))
    return jsonify(ok=True)


def _has_attempts(assessment_id):
    return db.one("SELECT 1 FROM attempts WHERE assessment_id=%s LIMIT 1", (assessment_id,))


@bp.post("/assessments/<int:assessment_id>/publish")
@login_required("admin", "instructor")
def publish(assessment_id):
    get_assessment(assessment_id, manage=True, lock="FOR UPDATE")
    if not body().get("published"):
        if _has_attempts(assessment_id):
            raise ApiError("Students have already started this assessment", 409)
        db.run("UPDATE assessments SET is_published=FALSE WHERE id=%s", (assessment_id,))
        return jsonify(ok=True)
    counts = db.one("""SELECT count(*)::int AS total,
                         count(*) FILTER (WHERE q.status<>'approved')::int AS unapproved
                       FROM assessment_questions aq JOIN questions q ON q.id=aq.question_id
                       WHERE aq.assessment_id=%s""", (assessment_id,))
    if not counts["total"]:
        raise ApiError("Add at least one question first")
    if counts["unapproved"]:
        raise ApiError("Every question must be approved before publishing")
    if db.one("""SELECT 1 FROM assessment_questions mine
                 JOIN assessment_questions other ON other.question_id=mine.question_id
                 JOIN assessments a ON a.id=other.assessment_id
                 WHERE mine.assessment_id=%s AND a.id<>%s AND a.results_released""",
              (assessment_id, assessment_id)):
        raise ApiError("Some questions have answers already released. Choose different ones.", 409)
    db.run("UPDATE assessments SET is_published=TRUE WHERE id=%s", (assessment_id,))
    return jsonify(ok=True)


@bp.post("/assessments/<int:assessment_id>/release")
@login_required("admin", "instructor")
def release(assessment_id):
    finalize_expired()
    row = get_assessment(assessment_id, manage=True, lock="FOR UPDATE")
    if not row["is_published"]:
        raise ApiError("Publish the assessment first")
    if db.one("SELECT 1 FROM attempts WHERE assessment_id=%s AND submitted_at IS NULL", (assessment_id,)):
        raise ApiError("A student is still taking this assessment", 409)
    if db.one("""SELECT 1 FROM assessment_questions mine
                 JOIN assessment_questions other ON other.question_id=mine.question_id
                 JOIN assessments a ON a.id=other.assessment_id
                 WHERE mine.assessment_id=%s AND a.id<>%s AND a.is_published AND NOT a.results_released""",
              (assessment_id, assessment_id)):
        raise ApiError("Another open assessment uses some of these questions. Release or unpublish it first.", 409)
    # Releasing is final and closes the assessment, because answers are now visible.
    db.run("UPDATE assessments SET results_released=TRUE WHERE id=%s", (assessment_id,))
    return jsonify(ok=True)


@bp.delete("/assessments/<int:assessment_id>")
@login_required("admin", "instructor")
def delete(assessment_id):
    get_assessment(assessment_id, manage=True, lock="FOR UPDATE")
    if _has_attempts(assessment_id):
        raise ApiError("Assessments with student attempts cannot be deleted", 409)
    db.run("DELETE FROM assessments WHERE id=%s", (assessment_id,))
    return jsonify(ok=True)
