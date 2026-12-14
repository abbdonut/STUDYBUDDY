# Testing Documentation

This document records what was actually tested during development. It does not claim browser/device coverage that was not performed.

## Test environment

- macOS, Python 3.15.3
- Flask development server on `127.0.0.1:5000`
- SQLite database auto-created at `database/studybuddy.db`
- Groq API configured through `.env` for AI tests
- Headless Edge used for screenshot capture; browser_tab used for navigation/computed-style checks

## Verified feature tests

| Area | Procedure | Expected result | Actual result |
|---|---|---|---|
| App startup | Ran `.venv/bin/python app.py` | Flask serves on port 5000 | Passed; app started and pages returned 200 |
| Database creation | Started app with no existing DB | `database/studybuddy.db` created automatically | Passed |
| Page rendering | Requested `/`, `/subjects`, `/timetable`, `/tasks`, `/planner`, `/chatbot`, `/quiz`, `/progress` | HTTP 200 for each page | Passed |
| Subject CRUD | Posted subject add/edit/delete through routes | Records created/updated/deleted | Passed during development testing |
| Timetable CRUD | Posted timetable entries for weekdays | Entries stored and rendered by day | Passed during development testing |
| Task CRUD | Posted assignment/quiz/midterm/final tasks | Tasks stored with type/priority/due date | Passed during development testing |
| Task completion | Toggled task completion | `is_completed` updates and UI reflects status | Passed during development testing |
| Planner preferences | Saved planner preferences | Preferences persisted in `preferences` row | Passed |
| Planner local fallback | Generated plan without usable Groq output | Deterministic sessions created and saved | Passed; method `local-scheduler` |
| Planner AI path | Generated plan with mocked Groq JSON | Method `groq-ai`, sessions persisted | Passed with mocked Groq response |
| Planner real Groq | Called `build_weekly_plan()` with real Groq after key setup | Method `groq-ai`, sensible subject/task allocation | Passed at service level |
| Timetable conflict avoidance | Generated plan with Monday 09:00–11:00 class | Sessions did not overlap class block | Passed in generated schedule review |
| Chatbot missing key | Posted message before `.env` key existed | Friendly JSON error, no traceback/key exposure | Passed |
| Chatbot real Groq | Posted a chat message after key setup | Assistant reply returned and stored | Passed |
| Chat clear | Posted `/chatbot/clear` | Chat messages deleted | Passed |
| AI status endpoint | Requested `/api/ai/status` | Reports configured/model/reply without key | Passed |
| PDF extraction | Generated a simple text PDF and extracted with `pypdf` | Readable text returned | Passed |
| Quiz generation real Groq | Uploaded/generated quiz from text PDF after key setup | Attempt created and redirected to quiz page | Passed (`/quiz/attempt/2`) |
| Quiz large-context fix | Sent ~144k-character synthetic context before fix | Groq 413/TPM error reproduced | Reproduced, then fixed by reducing context |
| Quiz generation after fix | Retried large synthetic context and 15 hard questions | Questions generated successfully | Passed |
| Quiz submission/scoring | Submitted answers through attempt route | Score, status, and review rendered | Passed using mocked generated questions during earlier test |
| Navigation fix | Opened mobile offcanvas and clicked Subjects | Navigated to `/subjects` | Passed after removing `data-bs-dismiss` from nav links |
| Text contrast | Checked computed styles in browser | Card/secondary/assistant text near-white | Passed after Bootstrap variable override |
| Placeholder contrast | Checked `::placeholder` computed colour | Near-white placeholder | Passed |

## AI API failure testing

- Missing `GROQ_API_KEY`: `/api/ai/status` returned `configured: false`; chatbot returned a readable error.
- Unavailable model: initial `llama-3.3-70b-versatile` produced a friendly model error; model was changed to `openai/gpt-oss-120b`.
- Rate/size limit: a very large quiz context produced Groq `rate_limit_exceeded`/TPM error. The app now samples PDF context to ~16,000 characters and returns a clearer message.
- JSON mode fallback: `generate_json()` retries without `response_format` if Groq rejects JSON mode.

## PDF upload testing

- Text-based PDF: extraction and quiz generation succeeded.
- Large text document: context sampling prevented TPM failure after fix.
- Scanned/image-only PDFs: code path raises a clear “no readable text” error; a real scanned PDF was not available for end-to-end testing.
- Non-PDF files: extension validation exists; not separately exercised in the final test pass.
- Oversized files: Flask `MAX_CONTENT_LENGTH` and error handler exist; not separately exercised with a real oversized file.

## Database persistence testing

- App was restarted multiple times during development; subjects, tasks, timetable entries, schedules, sessions, chat messages, and quiz attempts remained stored in SQLite.
- Fresh-database startup was verified after deleting the development database; schema recreated automatically.
- Uploaded files and `.db` files are gitignored.

## Known bugs and limitations

- Single-user/local app; no authentication or multi-tenancy.
- No OCR for scanned/image-only PDFs.
- Planner uses a fixed 09:00–21:00 window and a 7-day horizon.
- Long PDFs are sampled rather than fully sent to the model.
- Groq free/on-demand rate limits can affect very large prompts or long conversations.
- Quiz generation depends on PDF text quality.
- Manual study-session creation is supported by the schema but there is no dedicated UI form for ad-hoc manual sessions.
- Responsive layout was checked at mobile width during debugging; comprehensive device testing was not performed.

## Edge cases handled in code

- Duplicate subject `(name, code)` integrity errors.
- Duplicate timetable slot integrity errors.
- Invalid task type/priority/date/time validation.
- End time must be after start time for timetable entries.
- Missing/invalid subject IDs are handled or rejected.
- Groq missing key, invalid key, rate limits, unavailable model, empty responses, and invalid JSON.
- PDF encrypted/password-protected and no-text cases.
- Quiz attempts cannot be submitted twice.
- Unanswered quiz questions are treated as incorrect.

## Recommended manual checklist

See `TESTING_CHECKLIST.md` for the final pre-demo checklist covering UI flows, responsive behaviour, and real Groq usage.

## Multi-user auth tests (verified locally)

- `/health` returns `{"status":"ok"}`.
- Unauthenticated `/` redirects to `/login?next=/`; `/login` and `/signup` return 200.
- Admin login (`admin`/`change-me`) succeeds; signup of a second user succeeds.
- Data isolation verified: user A sees only their subjects; user B sees only theirs.
- Subject creation, dashboard, subjects, timetable, tasks (`/tasks`), planner, chatbot, quiz, progress pages all return 200 when authenticated.
- Chatbot `/chatbot/message` returned a real Groq reply; `/api/ai/status` reported `ok: true`.
- Note: the tasks page URL is `/tasks` (feature is "Assignments" in docs).
- PostgreSQL path implemented but not tested against a live Postgres server.
