# Learnlytics: Student Learning and Performance Analytics Platform

**Name:** Vallakati Aryan  **Roll number:** 2311cs010663

| | |
|---|---|
| Live application | https://learnlytics-npf6.onrender.com |
| Demo video | https://drive.google.com/file/d/1wLFxyqTVgQYb153qEHSYD19PplgES8h2/view?usp=sharing |

## Highlights
- **Student self sign-up** (`/api/register`): always assigns the `student` role (an admin then enrols the student in courses)
- **One-click demo logins:** Admin, Instructor and Student
- **Account page:** profile, courses and password change
- **Progress chart** of released test scores
- **Hardest questions** table for instructors and admins
- **Recommendations** that link directly to the matching topic filter, opened notes, file download or external URL
- **Results filters** by search, course, assessment and pass/fail, with CSV export and print

## Test logins (fictional demo data)
| Role | Email | Password |
|---|---|---|
| Admin | admin@demo.test | Admin@123 |
| Instructor | instructor@demo.test | Teach@123 |
| Student (strong) | student@demo.test | Student@123 |
| Student (weak, shows recommendations) | student4@demo.test | Student@123 |

Other students: student2, student3, student5 (same password). One-click demo login buttons are also available on the sign-in screen (Admin, Instructor and Student). Each course has one released test with results and one open quiz to attempt.

## Technology
React 19 (frontend), Python Flask (REST API), PostgreSQL, Google Gemini (question generation). One service serves both the API and the built frontend.

## Run locally
Needs Python 3.11+ and a PostgreSQL database (local, or a free Neon database). Node 20+ is only needed if you change the frontend.

```bash
cd learnlytics/backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env   (then edit it)
python seed.py                     # creates tables and demo data
python wsgi.py                     # open http://localhost:5000
```

Frontend changes:
```bash
cd learnlytics/frontend
npm install
npm run build                      # writes backend/app/static/app.js
```

### Environment variables
| Name | Purpose |
|---|---|
| DATABASE_URL | PostgreSQL connection string |
| SECRET_KEY | Signs login cookies (required in production) |
| GEMINI_API_KEY | From Google AI Studio; stays on the server |
| GEMINI_MODELS | Optional, comma separated; default `gemini-flash-latest,gemini-flash-lite-latest` |
| APP_ENV | `production` turns on secure cookies |

## Tests
Use a **separate, empty** database: the tests wipe it.
```bash
# Windows PowerShell: $env:TEST_DATABASE_URL="..." ; python -m pytest
TEST_DATABASE_URL=postgresql://user:pass@localhost:5432/learnlytics_test python -m pytest
```

## Deploy (Render + Neon)
1. Create a database at neon.tech and copy its connection string.
2. Create an API key at aistudio.google.com.
3. Push this repository to GitHub.
4. In Render choose **New > Blueprint**, pick the repository, and enter `DATABASE_URL` and `GEMINI_API_KEY`.
5. Open the URL, log in with each role, and generate one AI question.

## Structure
All paths below are inside the `learnlytics/` folder.
```
backend/
  schema.sql            database tables and constraints
  seed.py               demo data
  app/security.py       login and role/course access checks
  app/routes/           one file per feature (HTTP endpoints)
  app/services/         AI, grading, recommendations (business logic)
  app/static/           built frontend
  tests/                business rule tests
frontend/src/           React pages
```

## Requirement completion checklist
| Requirement | Done | Where |
|---|---|---|
| Authentication and role-based access | ✅ | routes/auth.py, security.py |
| Admin manages students, instructors, courses | ✅ | routes/admin.py |
| Course and learning material management | ✅ | routes/courses.py |
| AI questions by topic, difficulty or material | ✅ | services/ai.py |
| Instructor review, edit, approve | ✅ | routes/questions.py |
| MCQ tests with duration and passing marks (percentage) | ✅ | routes/assessments.py, attempts.py |
| Automatic grading and results | ✅ | services/grading.py |
| Student and instructor dashboards, topic analysis | ✅ | routes/analytics.py |
| Personalised recommendations below 50% | ✅ | services/recommendations.py |
| Search, filtering, reporting (CSV, print) | ✅ | each list page, Results (search, course, assessment, pass/fail) |
| Students see only enrolled courses | ✅ | require_course() |
| Timer continues after refresh | ✅ | server-side expires_at |
| No duplicate submissions | ✅ | UNIQUE constraint and row lock |
| Answers hidden until release | ✅ | routes/attempts.py view() |
| AI questions approved before publishing | ✅ | publish() |
| Statistics from database records | ✅ | SQL queries |
| Responsive UI | ✅ | static/styles.css |

## Assumptions
- One attempt per student per assessment. Passing marks are a percentage.
- Releasing results is final and closes the assessment, so answers cannot leak to later attempts.
- Students see scores, statistics and recommendations only for released results.
- Unanswered questions count as wrong.
- Recommendations are rule-based (topic score and that topic's materials), so they work without AI.
- Students can sign up themselves (with no course enrollments until an admin enrols them); admins create instructor and admin accounts.

## Known limitations
- No password reset email; an admin sets a new password.
- Sign-up does not verify email addresses and is not rate limited.
- AI generation depends on the Gemini free quota.
- Uploads: PDF, TXT, MD up to 5 MB. Scanned PDFs have no extractable text.
- Free hosting sleeps when idle, so the first request can be slow.
- Login rate limiting is kept in memory per server process and keys on `request.remote_addr` (behind a reverse proxy without `ProxyFix`, multiple users can share the same proxy IP).
- No pagination; designed for class-sized data.

## AI usage declaration
I used an AI assistant (Claude) to generate the application code, design, tests and documentation, including later features and fixes. My part was providing the assignment and feature requests, setting up the database and API keys, running the app, and deploying it through GitHub and Render.I reviewed the codebase and business rules, refined the UI styling, dashboard wording, and README, configured and deployed the application on Render with Neon PostgreSQL, rotated database credentials, and tested all user roles and live functionality. Google Gemini is used inside the application to generate draft questions, which an instructor must approve.
