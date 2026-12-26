"""One test per business rule. Uses a separate database that is wiped each time:
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/learnlytics_test  python -m pytest"""
import io
import json
import os
from concurrent.futures import ThreadPoolExecutor

import pytest

URL = os.getenv("TEST_DATABASE_URL")
if not URL:
    pytest.skip("Set TEST_DATABASE_URL to a throwaway database", allow_module_level=True)
os.environ["DATABASE_URL"] = URL

from app import create_app  # noqa: E402
from app.db import connect  # noqa: E402
from app.services import ai  # noqa: E402
from seed import seed  # noqa: E402

H = {"X-Requested-With": "fetch"}


def sql(statement):
    with connect() as c:
        c.execute(statement)


@pytest.fixture
def app():
    sql("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
    with connect() as c:
        seed(c)
    return create_app()


def login(app, who, password=None):
    client = app.test_client()
    password = password or {"admin": "Admin@123", "instructor": "Teach@123"}.get(who, "Student@123")
    r = client.post("/api/login", json={"email": f"{who}@demo.test", "password": password}, headers=H)
    assert r.status_code == 200, r.json
    return client


def open_quiz(client, course=1):
    return next(a for a in client.get(f"/api/courses/{course}/assessments").json if not a["results_released"])


def start(client):
    return client.post(f"/api/assessments/{open_quiz(client)['id']}/start", headers=H).json["id"]


def test_login_roles_and_csrf(app):
    assert app.test_client().get("/api/courses").status_code == 401
    student = login(app, "student")
    assert student.get("/api/users").status_code == 403
    assert student.get("/api/courses/1/questions").status_code == 403
    assert student.post("/api/logout").status_code == 403  # missing custom header


def test_students_only_see_enrolled_courses(app):
    admin, student = login(app, "admin"), login(app, "student")
    assert admin.put("/api/courses/2/students/3", json={"enrolled": False}, headers=H).status_code == 200
    assert [c["id"] for c in student.get("/api/courses").json] == [1]
    for path in ("", "/materials", "/assessments"):
        assert student.get("/api/courses/2" + path).status_code == 403
    assert all(r["course"] == "CS101" for r in student.get("/api/results").json)


def test_answers_hidden_until_release(app):
    student, teacher = login(app, "student"), login(app, "instructor")
    attempt = start(student)
    data = student.get(f"/api/attempts/{attempt}").json
    assert "correct_index" not in json.dumps(data) and "explanation" not in json.dumps(data)
    student.post(f"/api/attempts/{attempt}/submit", headers=H)
    data = student.get(f"/api/attempts/{attempt}").json
    assert "questions" not in data and "score" not in data
    mine = next(r for r in student.get("/api/results").json if r["attempt_id"] == attempt)
    assert mine["percent"] is None
    assert attempt and "correct_index" not in student.get("/api/dashboard").get_data(as_text=True)
    quiz = open_quiz(teacher)["id"]
    assert teacher.post(f"/api/assessments/{quiz}/release", headers=H, json={}).status_code == 200
    data = student.get(f"/api/attempts/{attempt}").json
    assert data["score"] == 0 and "correct_index" in data["questions"][0]


def test_timer_survives_refresh_and_expiry_auto_submits(app):
    student = login(app, "student")
    attempt = start(student)
    sql(f"UPDATE attempts SET expires_at = now() + interval '100 seconds' WHERE id={attempt}")
    assert start(student) == attempt  # starting again resumes the same attempt
    data = student.get(f"/api/attempts/{attempt}").json
    assert 0 < data["remaining_seconds"] <= 100
    q = data["questions"][0]["id"]
    answer = {"question_id": q, "selected_index": 0}
    assert student.put(f"/api/attempts/{attempt}/answer", json=answer, headers=H).status_code == 200
    assert student.get(f"/api/attempts/{attempt}").json["questions"][0]["selected_index"] == 0
    sql(f"UPDATE attempts SET expires_at = now() - interval '1 second' WHERE id={attempt}")
    assert student.put(f"/api/attempts/{attempt}/answer", json=answer, headers=H).status_code == 409
    assert student.get(f"/api/attempts/{attempt}").json["submitted"] is True


def test_duplicate_submission_blocked_even_when_simultaneous(app):
    student = login(app, "student")
    attempt = start(student)
    clients = [login(app, "student") for _ in range(5)]
    with ThreadPoolExecutor(5) as pool:
        codes = list(pool.map(lambda c: c.post(f"/api/attempts/{attempt}/submit", headers=H).status_code, clients))
    assert sorted(codes) == [200, 409, 409, 409, 409]


def test_students_cannot_read_each_others_attempts(app):
    attempt = start(login(app, "student"))
    assert login(app, "student2").get(f"/api/attempts/{attempt}").status_code == 404


def test_ai_questions_need_approval(app, monkeypatch):
    teacher = login(app, "instructor")
    reply = [{"text": "New AI question?", "options": ["a", "b", "c", "d"], "correct_index": 1, "explanation": "x"},
             {"text": "broken", "options": ["a"], "correct_index": 9}]
    monkeypatch.setattr(ai, "call_model", lambda prompt: json.dumps(reply))
    body = {"topic_id": 1, "difficulty": "easy", "count": 2}
    r = teacher.post("/api/courses/1/questions/generate", json=body, headers=H)
    assert r.json == {"created": 1}
    q = teacher.get("/api/courses/1/questions?status=pending").json[0]
    quiz = {"title": "T", "duration_minutes": 5, "passing_percent": 50, "question_ids": [q["id"]]}
    assert teacher.post("/api/courses/1/assessments", json=quiz, headers=H).status_code == 400
    teacher.post(f"/api/questions/{q['id']}/review", json={"status": "approved"}, headers=H)
    created = teacher.post("/api/courses/1/assessments", json=quiz, headers=H).json["id"]
    assert teacher.post(f"/api/assessments/{created}/publish", json={"published": True}, headers=H).status_code == 200
    assert teacher.put(f"/api/questions/{q['id']}", json=q, headers=H).status_code == 409


def test_ai_without_key_gives_clear_message(app, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    r = login(app, "instructor").post("/api/courses/1/questions/generate",
                                      json={"topic_id": 1, "difficulty": "easy", "count": 1}, headers=H)
    assert r.status_code == 503 and "GEMINI_API_KEY" in r.json["error"]


def test_statistics_and_recommendations_come_from_records(app):
    weak = login(app, "student4")  # seeded with 1/4 in each topic
    data = weak.get("/api/dashboard").json
    assert data["summary"]["average_percent"] == 25.0
    assert len(data["recommendations"]) == 4 and data["recommendations"][0]["materials"]
    strong = login(app, "student").get("/api/dashboard").json
    assert strong["recommendations"] == []
    teacher = login(app, "instructor").get("/api/dashboard").json
    assert teacher["summary"]["submissions"] == 10 and teacher["at_risk"][0]["student"] == "Rahul Nair"


def test_upload_download_search_and_csv(app):
    teacher, student = login(app, "instructor"), login(app, "student")
    r = teacher.post("/api/courses/1/materials", headers=H, data={
        "topic_id": "1", "title": "Handout", "file": (io.BytesIO(b"zebra notes"), "a.txt")})
    assert r.status_code == 201, r.json
    assert student.get("/api/courses/1/materials?q=zebra").json[0]["title"] == "Handout"
    assert student.get(f"/api/materials/{r.json['id']}/file").data == b"zebra notes"
    csv = teacher.get("/api/results.csv?q=Asha&outcome=pass").get_data(as_text=True)
    assert "Asha Rao" in csv and "Vikram" not in csv


def test_admin_manages_users_and_courses(app):
    admin = login(app, "admin")
    user = {"name": "New", "email": "new@demo.test", "password": "Passw0rd!", "role": "student"}
    uid = admin.post("/api/users", json=user, headers=H).json["id"]
    assert admin.post("/api/users", json=user, headers=H).status_code == 409
    course = {"code": "x1", "title": "X", "instructor_id": "2"}
    assert admin.post("/api/courses", json=course, headers=H).status_code == 201
    client = login(app, "new", "Passw0rd!")
    admin.put(f"/api/users/{uid}", json={**user, "password": "", "is_active": False}, headers=H)
    assert client.get("/api/me").status_code == 401
    assert admin.delete("/api/courses/1", headers=H).status_code == 200


def test_signup_creates_students_only_and_profile_updates(app):
    client = app.test_client()
    data = {"name": "Neo", "email": "neo@demo.test", "password": "Passw0rd!", "role": "admin"}
    r = client.post("/api/register", json=data, headers=H)
    assert r.status_code == 201 and r.json["role"] == "student"
    assert client.get("/api/users").status_code == 403
    assert client.get("/api/courses").json == []
    assert app.test_client().post("/api/register", json=data, headers=H).status_code == 409
    client.put("/api/account", json={"name": "Neo B"}, headers=H)
    assert client.get("/api/account").json["name"] == "Neo B"


def test_dashboard_progress_and_hardest_questions(app):
    assert len(login(app, "student").get("/api/dashboard").json["progress"]) == 2
    hard = login(app, "instructor").get("/api/dashboard").json["hard_questions"]
    assert len(hard) == 5 and hard[0]["percent"] <= hard[-1]["percent"]
