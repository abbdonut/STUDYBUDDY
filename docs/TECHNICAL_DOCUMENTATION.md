# Technical Documentation

This document explains the internal architecture of StudyBuddy.

## Overview

StudyBuddy is a server-rendered Flask application with a small vanilla-JavaScript layer for interactive behaviours. It uses SQLite for persistence, `pypdf` for PDF text extraction, and the Groq API for generative AI features.

The application is intentionally simple: one Flask process, one SQLite file, one uploads directory, and environment-based configuration.

## Frontend architecture

The frontend is not a separate SPA. Flask renders Bootstrap templates on the server, and pages submit normal forms or make small `fetch` calls where needed.

Key files:

- `templates/base.html` — shared layout, sidebar, mobile offcanvas navigation, flash messages, Bootstrap/JS includes.
- `templates/dashboard.html` — dashboard cards and lists.
- `templates/subjects.html`, `timetable.html`, `tasks.html` — CRUD pages with Bootstrap modals.
- `templates/planner.html` — preferences form and generated schedule display.
- `templates/chatbot.html` — chat interface; posts JSON to `/chatbot/message`.
- `templates/quiz.html`, `quiz_attempt.html` — upload form, quiz navigation, and review.
- `templates/progress.html` — statistics and charts using CSS progress bars.
- `static/css/style.css` — dark academic theme and Bootstrap variable overrides.
- `static/js/main.js` — delete confirmations, quiz option highlighting, and shared behaviours.
- Page-specific inline scripts handle modal population, chat submission, quiz navigation, and drag/drop upload styling.

## Backend architecture

`app.py` creates the Flask app and registers all routes inside `create_app()`. Routes are grouped by feature:

- Dashboard and statistics
- Subjects CRUD
- Timetable CRUD
- Tasks CRUD and completion toggling
- Planner preferences, generation, and session status updates
- Chatbot page, message endpoint, clear endpoint, and AI status endpoint
- Quiz upload/generation, attempt page, and submission scoring
- Progress reporting

Shared helpers in `app.py` handle input cleaning, date/time validation, preference upserts, task serialisation, and small scalar queries.

`config.py` loads `.env` with `python-dotenv` and exposes settings through Flask config:

- `SECRET_KEY`
- `DATABASE_PATH`
- `UPLOAD_FOLDER`
- `GROQ_API_KEY`
- `GROQ_MODEL`
- `MAX_CONTENT_LENGTH`

`database/db.py` provides:

- `init_db()` — creates the SQLite file and applies `schema.sql`.
- `get_db()` — returns a `sqlite3` connection with row factory and foreign keys enabled.
- `query_db()` — read helper.
- `execute_db()` — write helper that commits and returns `lastrowid`.

## Database integration

The schema is defined once in `database/schema.sql` and created with `CREATE TABLE IF NOT EXISTS`, so startup is idempotent.

Data access is deliberately simple: routes call `query_db()`/`execute_db()` directly with parameterised SQL. There is no ORM, which keeps the code easy to inspect for a semester project.

Important relationships:

- `timetable_entries.subject_id` → `subjects.id` with `ON DELETE CASCADE`.
- `academic_tasks.subject_id` → `subjects.id` with `ON DELETE SET NULL`.
- `study_sessions.schedule_id` → `schedules.id` and `study_sessions.subject_id` → `subjects.id`, both `ON DELETE SET NULL`.
- `quiz_attempts.pdf_id` → `pdf_documents.id` with `ON DELETE CASCADE`.
- `quiz_questions.attempt_id` → `quiz_attempts.id` with `ON DELETE CASCADE`.

See [`DATABASE.md`](DATABASE.md) for the full schema.

## Groq API integration

All Groq access is centralised in `services/ai_service.py`.

- `_client()` reads `GROQ_API_KEY` from Flask config and creates a `Groq` client.
- `_model()` reads `GROQ_MODEL`.
- `chat()` powers the chatbot.
- `generate_json()` powers structured outputs for the planner and quiz generator, with a fallback if JSON mode is unsupported.
- `generate_quiz_questions()` builds the quiz prompt, calls `generate_json()`, validates questions/options/answers, and returns cleaned Python dictionaries.
- `_friendly_groq_error()` converts provider errors into safe user-facing messages without exposing keys or raw internals.

The same configured client/model is used for chatbot, planner, and quiz generation.

## Chatbot workflow

1. User submits a message from `chatbot.html`.
2. `POST /chatbot/message` accepts JSON `{ "message": "..." }`.
3. The message is validated and stored in `chat_messages`.
4. The backend loads the most recent 12 messages, truncates each to 2,000 characters, prepends a tutor system prompt, and calls `ai_service.chat()`.
5. The assistant reply is stored and returned as JSON.
6. The frontend appends user and assistant messages without reloading.

`POST /chatbot/clear` deletes stored messages for a fresh conversation.

`GET /api/ai/status` performs a tiny Groq request and reports whether the key/model work without exposing the key.

## Study schedule generation workflow

1. `GET /planner` shows current preferences and the latest saved schedule.
2. `POST /planner/generate` saves preferences, then gathers:
   - subjects
   - pending tasks with subject names
   - timetable entries
   - future manual sessions
3. `study_planner.build_weekly_plan()` normalises preferences and refuses to run if there are no subjects/tasks.
4. `_build_available_slots()` computes candidate study blocks for the next 7 days:
   - only preferred weekdays
   - inside a 09:00–21:00 window
   - sized by session duration and break duration
   - limited by daily study hours
   - shifted around timetable/manual-session conflicts
5. `_try_ai_assignment()` sends slots plus academic context to Groq and asks for JSON assignments.
6. The backend validates subject names and slot IDs; invalid/missing assignments fall back per slot.
7. If AI fails or returns too little usable data, `_assign_sessions_locally()` assigns sessions using deadline/priority urgency and subject balancing.
8. The route stores a `schedules` row, deletes future generated sessions, inserts the new `study_sessions`, and commits in one transaction.
9. `POST /planner/sessions/<id>/status` updates planned/completed/skipped status.

## PDF text extraction workflow

1. `POST /quiz/generate` receives a multipart PDF upload.
2. `pdf_service.allowed_file()` requires a `.pdf` extension.
3. `save_upload()` sanitises the filename, stores it under `uploads/` with a UUID prefix, and records size.
4. `extract_text()` uses `pypdf.PdfReader`, handles encrypted PDFs where possible, concatenates page text, and caps stored text at 200,000 characters.
5. Image-only/scanned PDFs with no extractable text raise a user-facing `ValueError`.
6. If generation fails before commit, the uploaded file is cleaned up.

## AI quiz generation workflow

1. `prepare_quiz_context()` normalises whitespace and, for long documents, samples up to four 4,000-character chunks into a maximum 16,000-character context.
2. `ai_service.generate_quiz_questions()` prompts Groq for JSON containing question text, four options, a correct answer index, and an explanation.
3. The backend validates every question: non-empty text, exactly four non-empty options, integer answer index 0–3.
4. The route inserts `pdf_documents`, `quiz_attempts`, and `quiz_questions` in one transaction.
5. The user is redirected to `/quiz/attempt/<id>`.
6. `POST /quiz/attempt/<id>/submit` reads `answer_<question_id>` form values, scores correct answers, stores `user_answers_json`, percentage, status, and completion time.
7. The completed attempt page renders score, feedback, selected answers, correct answers, and explanations.

## Communication between frontend and backend

- Most pages use server-rendered templates and standard POST/redirect/GET form flows.
- The chatbot uses `fetch()` JSON for a smoother chat experience.
- Quiz submission uses a normal form POST so all radio answers are submitted together.
- File upload uses `multipart/form-data`.
- Flash messages communicate validation and success/error states.

## Error handling

- Input validation happens in route helpers before database writes.
- SQLite integrity errors are caught for duplicate subjects/timetable slots.
- Groq errors are converted by `AIServiceError` and `_friendly_groq_error()`.
- PDF extraction errors are shown as flash messages.
- Generic 404/413/500 handlers prevent raw tracebacks from reaching users.
- Quiz generation cleans up uploaded files if the database transaction does not commit.

## Security considerations

- Secrets are loaded from `.env`, which is gitignored.
- The Groq key is only read inside `services/ai_service.py`.
- SQL uses parameterised queries.
- Uploads are restricted to `.pdf`, size-limited, sanitised with `secure_filename`, and stored with UUID-prefixed names.
- Uploaded file contents are never executed.
- Error responses avoid exposing stack traces or API keys.
- This is a local single-user app; it does not implement authentication or multi-tenancy.

## Authentication and multi-tenancy

StudyBuddy now has session-based authentication. `users` stores usernames and salted SHA-256 password hashes. `before_request` guards all non-public routes; `g.user_id` scopes every query. Login/signup/logout are at `/login`, `/signup`, `/logout`. Sessions use secure cookies when `SESSION_COOKIE_SECURE` is enabled (automatic on Render). The database layer supports both SQLite (default) and PostgreSQL via `DATABASE_URL`, translating `?` placeholders to `%s` for psycopg.
