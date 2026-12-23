"""Automatic grading. Used when a student submits and when the timer runs out."""
from .. import db


def grade(attempt_id):
    """Grade one attempt exactly once. Returns False if it was already submitted."""
    attempt = db.one("""SELECT a.*, x.passing_percent FROM attempts a
                        JOIN assessments x ON x.id=a.assessment_id
                        WHERE a.id=%s FOR UPDATE OF a""", (attempt_id,))  # row lock stops double grading
    if not attempt or attempt["submitted_at"]:
        return False
    marks = db.one("""SELECT count(*)::int AS total,
                        count(*) FILTER (WHERE s.selected_index=q.correct_index)::int AS score
                      FROM assessment_questions aq
                      JOIN questions q ON q.id=aq.question_id
                      LEFT JOIN answers s ON s.question_id=q.id AND s.attempt_id=%s
                      WHERE aq.assessment_id=%s""", (attempt_id, attempt["assessment_id"]))
    percent = round(100 * marks["score"] / marks["total"], 2) if marks["total"] else 0
    db.run("""UPDATE attempts SET submitted_at=LEAST(now(), expires_at), score=%s, total=%s,
              percent=%s, passed=%s WHERE id=%s""",
           (marks["score"], marks["total"], percent, percent >= attempt["passing_percent"], attempt_id))
    return True


def finalize_expired():
    """Submit any attempt whose time ran out, even if the student closed the browser."""
    for row in db.query("SELECT id FROM attempts WHERE submitted_at IS NULL AND expires_at < now()"):
        grade(row["id"])
    db.conn().commit()
