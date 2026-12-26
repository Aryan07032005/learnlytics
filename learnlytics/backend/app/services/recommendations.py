"""Topic-wise performance and learning recommendations, calculated from real rows."""
from .. import db

WEAK_BELOW = 50  # business rule: below 50% in a topic


def topic_performance(student_id=0, course_id=0, instructor_id=0, released_only=False):
    """% of questions answered correctly per topic. 0 means 'no filter'.
    Unanswered questions count as wrong."""
    return db.query(
        """SELECT t.id AS topic_id, t.name AS topic, c.id AS course_id, c.code AS course,
             count(*)::int AS answered,
             (100.0 * count(*) FILTER (WHERE s.selected_index=q.correct_index) / count(*))::float AS percent
           FROM attempts a
           JOIN assessments x ON x.id=a.assessment_id
           JOIN assessment_questions aq ON aq.assessment_id=x.id
           JOIN questions q ON q.id=aq.question_id
           JOIN topics t ON t.id=q.topic_id
           JOIN courses c ON c.id=x.course_id
           LEFT JOIN answers s ON s.attempt_id=a.id AND s.question_id=q.id
           WHERE a.submitted_at IS NOT NULL
             AND (%s=0 OR a.student_id=%s) AND (%s=0 OR c.id=%s) AND (%s=0 OR c.instructor_id=%s)
             AND (%s=FALSE OR x.results_released)
             AND EXISTS (SELECT 1 FROM enrollments e WHERE e.course_id=c.id AND e.student_id=a.student_id)
           GROUP BY t.id, t.name, c.id, c.code
           ORDER BY percent""",
        (student_id, student_id, course_id, course_id, instructor_id, instructor_id, released_only))


def recommendations(student_id):
    result = []
    for topic in topic_performance(student_id=student_id, released_only=True):
        if topic["percent"] >= WEAK_BELOW:
            continue
        materials = db.query("SELECT id, title, url, file_name FROM materials WHERE topic_id=%s ORDER BY id", (topic["topic_id"],))
        action = (f"Revise the {len(materials)} material(s) below, then review your wrong answers."
                  if materials else
                  "Review your wrong answers and ask your instructor for material on this topic.")
        result.append({**topic, "materials": materials,
                       "message": f"You scored {topic['percent']:.0f}% in {topic['topic']}. {action}"})
    return result
