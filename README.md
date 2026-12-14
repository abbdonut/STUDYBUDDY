# StudyBuddy

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Flask](https://img.shields.io/badge/Flask-3.x-red)
![SQLite](https://img.shields.io/badge/SQLite-persistent-green)
![Groq](https://img.shields.io/badge/Groq-LLM-orange)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3)
![License](https://img.shields.io/badge/License-Academic%20Project-lightgrey)

**StudyBuddy** is an AI-powered student study planning and learning assistant for university students. It combines academic organisation, timetable-aware study scheduling, an AI tutor, PDF-based quiz generation, and progress tracking in one local web application.

## Project overview

Students often manage lectures, assignments, quizzes, midterms, finals, and study time across separate notebooks, calendars, and chat messages. StudyBuddy centralises this information and uses AI to turn it into practical daily and weekly study plans.

The application is designed as a **single-student, local-first** academic assistant. It runs on a laptop, stores data in SQLite, keeps uploaded PDFs private on disk, and calls the Groq API only from the Flask backend.

## Problem statement

University students frequently face three connected problems:

1. **Scattered academic information** — subjects, deadlines, lecture times, and study notes are stored in different places.
2. **Poor time allocation** — students struggle to distribute limited study hours across competing deadlines.
3. **Passive revision** — uploaded notes are rarely converted into active recall activities such as quizzes and explanations.

StudyBuddy addresses these problems by providing one structured workspace where academic responsibilities can be entered once and reused by dashboards, planners, chat, quizzes, and progress reports.

## Project objectives

- Provide a clean dashboard for deadlines, sessions, and progress.
- Let students manage subjects, weekly classes, and academic tasks.
- Generate personalised study schedules that avoid lecture clashes.
- Offer an AI tutor for explanations, summaries, and revision strategies.
- Convert PDF study material into interactive MCQ quizzes.
- Track task completion, study sessions, and quiz performance.
- Keep the implementation simple, readable, and suitable for a first-semester ICT project.

## Main features

| Feature | Description |
|---|---|
| Dashboard | Welcome message, current date, stats, upcoming deadlines, today’s sessions, recent quiz results, quick actions |
| Subjects | Add, edit, and delete subjects with course codes and colours |
| Timetable | Weekly class timetable used by the planner to avoid conflicts |
| Tasks | Assignments, quizzes, midterms, and finals with due dates, priorities, descriptions, and completion status |
| AI Study Planner | Generates weekly study blocks from availability, deadlines, priorities, and timetable constraints |
| AI Tutor | Groq-powered chatbot with conversation context for academic help |
| PDF Quiz Generator | Uploads PDFs, extracts text, samples long documents, and generates MCQs with explanations |
| Quiz Attempt | Interactive question navigation, answer selection, scoring, and review |
| Progress | Task completion by type, study-session totals, quiz averages, best scores, and upcoming exams |

## Technologies and tools

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, Bootstrap 5, vanilla JavaScript |
| Backend | Python 3, Flask |
| Database | SQLite |
| AI | Groq API via the official `groq` Python SDK |
| PDF processing | `pypdf` |
| Configuration | `.env` loaded with `python-dotenv` |
| Development | Cursor, Git, GitHub |

## Screenshots

Screenshots were captured from the running application using demo academic data.

| Dashboard | Subjects | Timetable |
|---|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Subjects](docs/screenshots/subjects.png) | ![Timetable](docs/screenshots/timetable.png) |

| Assignments & Exams | AI Study Planner | AI Tutor |
|---|---|---|
| ![Assignments](docs/screenshots/assignments.png) | ![Planner](docs/screenshots/planner.png) | ![Chatbot](docs/screenshots/chatbot.png) |

| Quiz Generator | Progress |
|---|---|
| ![Quiz](docs/screenshots/quiz.png) | ![Progress](docs/screenshots/progress.png) |

## Project structure

```text
StudyBuddy/
├── app.py                         # Flask application and routes
├── config.py                      # Environment-backed configuration
├── requirements.txt               # Python dependencies
├── .env.example                   # Safe environment template
├── .gitignore                     # Excludes secrets, DB, uploads, caches
├── database/
│   ├── db.py                      # SQLite helpers
│   └── schema.sql                 # Tables, constraints, indexes
├── services/
│   ├── ai_service.py              # Groq client, chat, JSON, quiz generation
│   ├── pdf_service.py             # PDF validation, storage, text extraction
│   └── study_planner.py           # Constraint-aware schedule builder
├── templates/                     # Server-rendered HTML templates
├── static/
│   ├── css/style.css              # Dark academic UI theme
│   ├── js/main.js                 # Shared frontend behaviour
│   └── images/favicon.svg
├── uploads/                       # Private uploaded PDFs (gitignored)
├── docs/                          # Detailed documentation
└── TESTING_CHECKLIST.md           # Manual pre-demo checklist
```

## Installation

For full step-by-step instructions, see [`docs/INSTALLATION.md`](docs/INSTALLATION.md).

Quick start on macOS/Linux:

```bash
git clone https://github.com/YOUR_USERNAME/StudyBuddy.git
cd StudyBuddy
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

On Windows PowerShell:

```powershell
git clone https://github.com/YOUR_USERNAME/StudyBuddy.git
cd StudyBuddy
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

## Configuration

Edit `.env` after copying `.env.example`:

```env
SECRET_KEY=change-this-to-a-long-random-string
GROQ_API_KEY=your-groq-api-key
GROQ_MODEL=openai/gpt-oss-120b
MAX_UPLOAD_MB=10
# Optional: use PostgreSQL instead of SQLite
# DATABASE_URL=postgresql://user:password@host:5432/dbname
```

- `GROQ_API_KEY` is required for the AI tutor, AI quiz generation, and Groq-assisted planner allocation.
- `GROQ_MODEL` is configurable. The default `openai/gpt-oss-120b` supports JSON mode and a large context window.
- `SECRET_KEY` signs session cookies; set a long random value in production.
- `DATABASE_URL` is optional. Without it the app uses SQLite at `database/studybuddy.db`. With it (e.g. Render Postgres) the app uses PostgreSQL automatically.
- The planner still works through a deterministic local fallback if Groq is unavailable or returns unusable data.
- Never commit `.env`. It is ignored by `.gitignore`.

## Running the application

With the virtual environment activated:

```bash
python app.py
```

Then open:

```text
http://127.0.0.1:5000
```

The database is created automatically on first startup — SQLite at `database/studybuddy.db` locally, or PostgreSQL when `DATABASE_URL` is set.

On first startup an **admin** account is created:

- Username: `admin`
- Password: `change-me`

Log in at `http://127.0.0.1:5000/login`. Everyone must sign up or log in before using the app; each account's data is private.

## Groq API key setup

1. Create a Groq account at <https://console.groq.com>.
2. Open **API Keys** and create a key.
3. Paste it into `.env` as `GROQ_API_KEY=...`.
4. Restart the Flask app.
5. Test the connection:

```bash
curl http://127.0.0.1:5000/api/ai/status
```

Expected successful response:

```json
{"configured": true, "ok": true, "model": "openai/gpt-oss-120b", "reply": "StudyBuddy OK"}
```

## Usage guide

See [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md) for detailed instructions.

Short version:

0. Log in or create an account.
1. Add subjects.
2. Add weekly classes.
3. Add tasks/exams.
4. Set planner preferences and generate a weekly schedule.
5. Ask the AI tutor questions.
6. Upload a PDF and generate a quiz.
7. Review progress.

## Documentation

| Document | Purpose |
|---|---|
| [`docs/INSTALLATION.md`](docs/INSTALLATION.md) | Detailed installation and troubleshooting |
| [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md) | Step-by-step feature guide |
| [`docs/TECHNICAL_DOCUMENTATION.md`](docs/TECHNICAL_DOCUMENTATION.md) | Architecture and workflows |
| [`docs/DATABASE.md`](docs/DATABASE.md) | SQLite schema and relationships |
| [`docs/TESTING.md`](docs/TESTING.md) | Verified tests, limitations, and edge cases |
| [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) | Development and pull-request guide |
| [`DEPLOYMENT.md`](DEPLOYMENT.md) | Step-by-step Render deployment guide |
| [`PROJECT_REPORT.md`](PROJECT_REPORT.md) | Formal ICT project report |

## AI planner behaviour

The planner is constraint-aware rather than generic:

- It reads subjects, pending tasks, priorities, due dates, timetable entries, and manual sessions.
- It builds candidate study blocks inside preferred days and study-hours preferences.
- It avoids blocks that overlap university classes or manual sessions.
- It asks Groq to allocate slots to subjects/tasks when configured.
- If Groq is unavailable or returns unusable data, it falls back to a deterministic local scheduler.
- Generated sessions are stored in SQLite and can be marked completed or skipped.

## PDF and quiz behaviour

- Only PDF uploads are accepted.
- Upload size is limited by `MAX_UPLOAD_MB`.
- Text is extracted with `pypdf`.
- Long documents are sampled in chunks to stay within Groq limits.
- Scanned/image-only PDFs may not contain extractable text.
- Questions, options, answers, explanations, attempts, and scores are stored in SQLite.

## Security notes

- API keys remain server-side in `.env` and are never sent to the browser.
- SQL queries use parameterised statements.
- Uploaded files are restricted to PDFs and stored with generated filenames.
- Server errors are logged but users see generic error pages.
- Multi-user authentication is implemented: passwords are salted SHA-256 hashes, sessions use secure cookies on HTTPS, and every query is scoped to the logged-in user's `user_id`.
- SQLite locally, PostgreSQL via `DATABASE_URL` for deployed environments.

## Future improvements

- OCR support for scanned PDFs.
- Calendar export for generated study sessions.
- Notifications/reminders for approaching deadlines.
- More question types beyond MCQs.
- Richer analytics and streak tracking.
- Optional cloud deployment with managed secrets.

## Limitations

- Single-user/local deployment only.
- No OCR for image-only PDFs.
- Planner uses a fixed daytime window and weekly horizon.
- Groq rate limits can affect very large documents or long chats.
- Quiz generation depends on extractable PDF text quality.
- No email/push reminders yet.

## Acknowledgements

Built as an ICT laboratory project using Flask, SQLite, Bootstrap 5, vanilla JavaScript, `pypdf`, and the Groq API. Documentation and architecture were designed to remain understandable for beginner full-stack development.

## License

This project is provided for academic demonstration purposes.
