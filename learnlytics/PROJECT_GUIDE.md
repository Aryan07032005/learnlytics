# Study guide (for your preparation)

## The problem
Instructors need to set tests quickly and see which topics students are weak in. Students need to know what to revise.

## How a request flows
React page → `api.js` → Flask route → `security.py` checks who you are → SQL → JSON back → React redraws.

## Development process
1. Listed roles, features and business rules from the assignment.
2. Designed tables: users → courses → topics → materials/questions → assessments → attempts → answers.
3. Built login and access checks, then each feature's API.
4. Added AI generation with validation and approval.
5. Built the React screens.
6. Wrote a test for each business rule, then clicked through all roles in a browser.

## Read in this order
schema.sql → security.py → routes/auth.py → routes/questions.py + services/ai.py → routes/assessments.py → routes/attempts.py + services/grading.py → services/recommendations.py → frontend main.jsx → pages.

## Questions you should be able to answer
| Question | Short answer |
|---|---|
| Why does refresh not reset the timer? | `expires_at` is saved once in the database; the browser only displays time left. |
| What if the browser is closed? | Answers are already saved; the attempt is graded on the next request that reads results. |
| How are double submissions stopped? | One row per student per test (UNIQUE), and grading locks that row (`FOR UPDATE`). |
| Can a student find answers in the network tab? | No. `correct_index` is not selected until results are released. |
| How is SQL injection prevented? | Values are always passed as `%s` parameters. |
| How are passwords stored? | As salted hashes, never plain text. |
| What is the CSRF protection? | SameSite cookie plus a required custom header. |
| What if the AI returns bad data? | `parse_questions` drops malformed items; everything starts as pending. |
| Why is the API key safe? | Only the server calls Gemini. |
| Why PostgreSQL? | The data is relational and needs constraints and transactions. |

## Practice changes (evaluators may ask)
- Change the weak-topic threshold: `WEAK_BELOW` (and the dashboard texts that say 50%).
- Add a fifth option: schema check, `_fields`, `parse_questions`, editor form.
- Allow two attempts: the UNIQUE constraint and `start()`.

## Video plan (max 15 minutes)
1. Problem and roles (1 min). 2. Demo: admin, instructor with AI, student test with refresh, release, recommendations (6 min).
3. Architecture and database (3 min). 4. AI integration (2 min). 5. Code and business rules (3 min).

## Added features
- Sign-up: `register()` in routes/auth.py. The role is fixed to student, so nobody can make themselves admin.
- Account page: GET/PUT /api/account.
- Progress chart: released scores, oldest first, drawn with plain CSS.
- Hardest questions: SQL in routes/analytics.py, grouped by question.
