"""Creates the tables and, only if the database is empty, fictional demo data."""
import json
from pathlib import Path

from werkzeug.security import generate_password_hash

from app.db import connect

TOPICS = {
    "CS101": ("Python Programming", {
        "Variables and Types": [
            ("Which type is the value 3.14?", ["float", "int", "str", "bool"]),
            ("Which name is a valid variable?", ["total_1", "1total", "total-1", "class"]),
            ("What does type('5') show?", ["str", "int", "float", "list"]),
            ("What is int('7') + 1?", ["8", "71", "An error", "7"]),
        ],
        "Loops": [
            ("How many times does 'for i in range(4)' run?", ["4", "3", "5", "0"]),
            ("Which keyword leaves a loop early?", ["break", "continue", "pass", "exit"]),
            ("Which keyword skips to the next iteration?", ["continue", "break", "pass", "skip"]),
            ("What is the last value from range(2, 6)?", ["5", "6", "4", "2"]),
        ],
    }),
    "DB201": ("Database Systems", {
        "SQL Basics": [
            ("Which statement reads rows?", ["SELECT", "INSERT", "UPDATE", "DELETE"]),
            ("Which clause filters rows?", ["WHERE", "ORDER BY", "FROM", "LIMIT"]),
            ("Which function counts rows?", ["COUNT", "SUM", "AVG", "MAX"]),
            ("Which keyword removes duplicate results?", ["DISTINCT", "UNIQUE ROW", "SINGLE", "ONLY"]),
        ],
        "Keys and Relationships": [
            ("What identifies each row uniquely?", ["Primary key", "Index name", "Column type", "View"]),
            ("What links one table to another?", ["Foreign key", "Check constraint", "Default value", "Trigger"]),
            ("Many-to-many relationships need a:", ["Junction table", "Single column", "View", "Sequence"]),
            ("Can a primary key be NULL?", ["No", "Yes", "Only once", "Only in views"]),
        ],
    }),
}
NOTES = {
    "Variables and Types": "A variable is a name that refers to a value. Common types are int, float, str and bool. Use int() and str() to convert between them.",
    "Loops": "A for loop repeats over a sequence. range(n) gives 0 to n-1. break leaves the loop and continue skips to the next round.",
    "SQL Basics": "SELECT reads data, WHERE filters rows, ORDER BY sorts and COUNT, SUM and AVG summarise. DISTINCT removes duplicates.",
    "Keys and Relationships": "A primary key uniquely identifies a row and cannot be NULL. A foreign key refers to another table. Many-to-many needs a junction table.",
}
# Which answers each demo student gets right in (topic 1, topic 2), out of 4.
SCORES = [(4, 3), (4, 1), (1, 3), (1, 1), (3, 4)]
STUDENTS = ["Asha Rao", "Vikram Das", "Meena Iyer", "Rahul Nair", "Sara Khan"]


def seed(db):
    db.execute((Path(__file__).parent / "schema.sql").read_text())
    if db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
        return False

    def insert(sql, params):
        return db.execute(sql + " RETURNING id", params).fetchone()["id"]

    def user(name, email, password, role):
        return insert("INSERT INTO users (name,email,password_hash,role) VALUES (%s,%s,%s,%s)",
                      (name, email, generate_password_hash(password), role))

    user("Admin User", "admin@demo.test", "Admin@123", "admin")
    teacher = user("Dr. Priya Sharma", "instructor@demo.test", "Teach@123", "instructor")
    students = [user(name, "student@demo.test" if i == 0 else f"student{i + 1}@demo.test",
                     "Student@123", "student") for i, name in enumerate(STUDENTS)]

    for code, (title, topics) in TOPICS.items():
        course = insert("INSERT INTO courses (code,title,description,instructor_id) VALUES (%s,%s,%s,%s)",
                        (code, title, f"Introductory course in {title.lower()}.", teacher))
        for student in students:
            db.execute("INSERT INTO enrollments VALUES (%s,%s)", (course, student))
        groups = []
        for name, items in topics.items():
            topic = insert("INSERT INTO topics (course_id,name) VALUES (%s,%s)", (course, name))
            insert("INSERT INTO materials (course_id,topic_id,title,content_text) VALUES (%s,%s,%s,%s)",
                   (course, topic, f"{name}: study notes", NOTES[name]))
            ids = []
            for i, (question, options) in enumerate(items * 2):  # second half feeds the open quiz
                if i >= 4:
                    question = f"Practice: {question}"
                correct = i % 4  # rotate so the answer is not always the first option
                rotated = [options[(k - correct) % 4] for k in range(4)]
                ids.append(insert(
                    """INSERT INTO questions (course_id,topic_id,text,options,correct_index,difficulty,source,status)
                       VALUES (%s,%s,%s,%s::jsonb,%s,'easy','manual','approved')""",
                    (course, topic, question, json.dumps(rotated), correct)))
            groups.append(ids)

        def assessment(name, released, question_ids):
            aid = insert("""INSERT INTO assessments
                (course_id,title,duration_minutes,passing_percent,is_published,results_released)
                VALUES (%s,%s,15,50,TRUE,%s)""", (course, name, released))
            for qid in question_ids:
                db.execute("INSERT INTO assessment_questions VALUES (%s,%s)", (aid, qid))
            return aid

        done = assessment(f"{code} Unit Test 1", True, groups[0][:4] + groups[1][:4])
        assessment(f"{code} Practice Quiz (open)", False, groups[0][4:] + groups[1][4:])
        for student, marks in zip(students, SCORES):
            score = sum(marks)
            attempt = insert("""INSERT INTO attempts
                (assessment_id,student_id,expires_at,submitted_at,score,total,percent,passed)
                VALUES (%s,%s,now(),now(),%s,8,%s,%s)""",
                (done, student, score, score * 12.5, score >= 4))
            for ids, right in zip(groups, marks):
                for i, qid in enumerate(ids[:4]):
                    selected = i % 4 if i < right else (i + 1) % 4
                    db.execute("INSERT INTO answers VALUES (%s,%s,%s)", (attempt, qid, selected))
    return True


if __name__ == "__main__":
    with connect() as connection:
        print("Demo data created." if seed(connection) else "Database ready (data already present).")
