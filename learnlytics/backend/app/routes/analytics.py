"""Dashboards, results report and CSV export."""
import csv
import io

from flask import Blueprint, Response, g, jsonify, request

from .. import db
from ..security import login_required
from ..services.grading import finalize_expired
from ..services.recommendations import recommendations, topic_performance

bp = Blueprint("analytics", __name__)


def result_rows():
    """Submitted results the current user may see, with search and filters."""
    u, a = g.user, request.args
    student_id = u["id"] if u["role"] == "student" else 0
    instructor_id = u["id"] if u["role"] == "instructor" else 0
    course = a.get("course_id", type=int) or 0
    assessment = a.get("assessment_id", type=int) or 0
    outcome = a.get("outcome", "")
    search = f"%{a.get('q', '')}%"
    rows = db.query(
        """SELECT t.id AS attempt_id, s.name AS student, s.email, c.code AS course, x.id AS assessment_id, x.title AS assessment,
                  t.score, t.total, t.percent, t.passed, t.submitted_at, x.results_released AS released
           FROM attempts t
           JOIN users s ON s.id=t.student_id
           JOIN assessments x ON x.id=t.assessment_id
           JOIN courses c ON c.id=x.course_id
           WHERE t.submitted_at IS NOT NULL
             AND (%s=0 OR t.student_id=%s) AND (%s=0 OR c.instructor_id=%s)
             AND (%s=0 OR EXISTS (SELECT 1 FROM enrollments e WHERE e.course_id=c.id AND e.student_id=%s))
             AND (%s=0 OR c.id=%s) AND (%s=0 OR x.id=%s)
             AND (s.name ILIKE %s OR x.title ILIKE %s)
           ORDER BY t.submitted_at DESC""",
        (student_id, student_id, instructor_id, instructor_id, student_id, student_id,
         course, course, assessment, assessment, search, search))
    if student_id:  # hide marks until the instructor releases them
        for row in rows:
            if not row["released"]:
                row.update(score=None, total=None, percent=None, passed=None)
    if outcome in ("pass", "fail"):
        rows = [r for r in rows if r["passed"] is (outcome == "pass")]
    return rows


@bp.get("/results")
@login_required()
def results():
    finalize_expired()
    return jsonify(result_rows())


def _safe_cell(value):
    """Stop spreadsheet programs from running a name like '=HYPERLINK(...)' as a formula."""
    value = "" if value is None else str(value)
    return "'" + value if value.startswith(("=", "+", "-", "@")) else value


@bp.get("/results.csv")
@login_required()
def results_csv():
    finalize_expired()
    columns = ["student", "email", "course", "assessment", "score", "total", "percent", "passed", "submitted_at"]
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(columns)
    for row in result_rows():
        writer.writerow([_safe_cell(row[c]) for c in columns])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=results.csv"})


def hardest_questions(instructor_id):
    """The five questions answered correctly least often. 0 means all instructors."""
    return db.query(
        """SELECT q.id, q.text, c.code AS course, count(*)::int AS attempts,
             (100.0 * count(*) FILTER (WHERE s.selected_index=q.correct_index) / count(*))::float AS percent
           FROM attempts a
           JOIN assessment_questions aq ON aq.assessment_id=a.assessment_id
           JOIN questions q ON q.id=aq.question_id
           JOIN courses c ON c.id=q.course_id
           LEFT JOIN answers s ON s.attempt_id=a.id AND s.question_id=q.id
           WHERE a.submitted_at IS NOT NULL AND (%s=0 OR c.instructor_id=%s)
           GROUP BY q.id, q.text, c.code
           ORDER BY percent, attempts DESC, q.id LIMIT 5""", (instructor_id, instructor_id))


@bp.get("/dashboard")
@login_required()
def dashboard():
    finalize_expired()
    u = g.user
    rows = result_rows()
    graded = [r for r in rows if r["percent"] is not None]
    summary = {
        "submissions": len(rows),
        "average_percent": round(sum(r["percent"] for r in graded) / len(graded), 1) if graded else None,
        "pass_rate": round(100 * sum(r["passed"] for r in graded) / len(graded), 1) if graded else None,
    }
    data = {"summary": summary, "recent": rows[:8]}
    if u["role"] == "student":
        summary["courses"] = db.one("SELECT count(*)::int AS n FROM enrollments WHERE student_id=%s", (u["id"],))["n"]
        data["topics"] = topic_performance(student_id=u["id"], released_only=True)
        data["recommendations"] = recommendations(u["id"])
        data["progress"] = [r for r in reversed(rows) if r["percent"] is not None][-10:]  # oldest first
        return jsonify(data)
    owner = u["id"] if u["role"] == "instructor" else 0
    data["topics"] = topic_performance(instructor_id=owner)
    data["hard_questions"] = hardest_questions(owner)
    counts = db.one(
        """SELECT count(*)::int AS courses,
             (SELECT count(DISTINCT e.student_id) FROM enrollments e JOIN courses c ON c.id=e.course_id
              WHERE %s=0 OR c.instructor_id=%s)::int AS students
           FROM courses WHERE %s=0 OR instructor_id=%s""", (owner,) * 4)
    summary.update(counts)
    if u["role"] == "admin":
        summary["instructors"] = db.one("SELECT count(*)::int AS n FROM users WHERE role='instructor' AND is_active")["n"]
    by_student = {}
    for r in graded:
        by_student.setdefault((r["student"], r["email"]), []).append(r["percent"])
    data["at_risk"] = sorted(
        ({"student": name, "email": email, "average": round(sum(p) / len(p), 1)}
         for (name, email), p in by_student.items() if sum(p) / len(p) < 50),
        key=lambda item: item["average"])
    return jsonify(data)
