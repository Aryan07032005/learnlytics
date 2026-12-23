-- Run automatically by seed.py. Safe to run more than once.
CREATE TABLE IF NOT EXISTS users (
  id            SERIAL PRIMARY KEY,
  name          TEXT NOT NULL,
  email         TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role          TEXT NOT NULL CHECK (role IN ('admin','instructor','student')),
  is_active     BOOLEAN NOT NULL DEFAULT TRUE,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS courses (
  id            SERIAL PRIMARY KEY,
  code          TEXT NOT NULL UNIQUE,
  title         TEXT NOT NULL,
  description   TEXT NOT NULL DEFAULT '',
  instructor_id INT REFERENCES users(id) ON DELETE SET NULL,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS enrollments (
  course_id  INT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
  student_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  PRIMARY KEY (course_id, student_id)
);
CREATE TABLE IF NOT EXISTS topics (
  id        SERIAL PRIMARY KEY,
  course_id INT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
  name      TEXT NOT NULL,
  UNIQUE (course_id, name)
);
CREATE TABLE IF NOT EXISTS materials (
  id           SERIAL PRIMARY KEY,
  course_id    INT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
  topic_id     INT NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
  title        TEXT NOT NULL,
  content_text TEXT NOT NULL DEFAULT '',   -- notes, or text extracted from the file
  url          TEXT NOT NULL DEFAULT '',
  file_name    TEXT,
  file_data    BYTEA,                      -- stored in the DB: free hosts wipe their disks
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS questions (
  id            SERIAL PRIMARY KEY,
  course_id     INT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
  topic_id      INT NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
  text          TEXT NOT NULL,
  options       JSONB NOT NULL,            -- exactly four strings
  correct_index INT NOT NULL CHECK (correct_index BETWEEN 0 AND 3),
  explanation   TEXT NOT NULL DEFAULT '',
  difficulty    TEXT NOT NULL CHECK (difficulty IN ('easy','medium','hard')),
  source        TEXT NOT NULL CHECK (source IN ('ai','manual')),
  status        TEXT NOT NULL CHECK (status IN ('pending','approved','rejected')),
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS assessments (
  id               SERIAL PRIMARY KEY,
  course_id        INT NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
  title            TEXT NOT NULL,
  duration_minutes INT NOT NULL CHECK (duration_minutes BETWEEN 1 AND 300),
  passing_percent  INT NOT NULL CHECK (passing_percent BETWEEN 0 AND 100),
  is_published     BOOLEAN NOT NULL DEFAULT FALSE,
  results_released BOOLEAN NOT NULL DEFAULT FALSE,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS assessment_questions (
  assessment_id INT NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
  question_id   INT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
  PRIMARY KEY (assessment_id, question_id)
);
CREATE TABLE IF NOT EXISTS attempts (
  id            SERIAL PRIMARY KEY,
  assessment_id INT NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
  student_id    INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  started_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  expires_at    TIMESTAMPTZ NOT NULL,      -- the server owns the timer
  submitted_at  TIMESTAMPTZ,
  score         INT,
  total         INT,
  percent       DOUBLE PRECISION,
  passed        BOOLEAN,
  UNIQUE (assessment_id, student_id)       -- one attempt per student, enforced by the database
);
CREATE TABLE IF NOT EXISTS answers (
  attempt_id     INT NOT NULL REFERENCES attempts(id) ON DELETE CASCADE,
  question_id    INT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
  selected_index INT NOT NULL CHECK (selected_index BETWEEN 0 AND 3),
  PRIMARY KEY (attempt_id, question_id)
);
