# StudyBuddy: AI-Powered Student Study Planning and Learning Assistant

## ICT Laboratory Project Report

**Course:** Information and Communication Technology Laboratory  
**Application:** StudyBuddy  
**Submission type:** Full-stack web application project

---

## 1. Introduction

StudyBuddy is a web-based academic assistant designed to help university students organise subjects, classes, deadlines, study time, revision material, and AI-supported learning activities in one application.

Modern students commonly manage academic responsibilities across multiple tools: course outlines in learning management systems, deadlines in calendars, lecture times in notebooks, notes in PDFs, and study reminders in messaging applications. This fragmentation makes it difficult to maintain an accurate picture of what must be studied and when. StudyBuddy addresses this problem by providing a single local application that combines structured academic management with generative AI assistance.

The application was implemented using Python Flask for the backend, SQLite for persistent storage, HTML/CSS/Bootstrap for the interface, vanilla JavaScript for interactive behaviour, and the Groq API for large-language-model features. The project demonstrates practical integration of a relational database, server-side web development, file processing, and third-party AI services.

The scope of this version is a **single-user, locally hosted academic assistant**. It is intended for personal academic organisation and demonstration purposes rather than multi-tenant production deployment.

## 2. Problem Statement

Students face several recurring academic-management problems:

- **Scattered information:** subject details, deadlines, class schedules, notes, and quiz material are stored separately.
- **Inefficient time allocation:** available study hours are often distributed without considering class clashes, deadlines, and task priorities.
- **Weak revision habits:** notes are frequently read passively instead of being converted into active-recall questions and explanations.
- **Cognitive overload:** students must remember what is due, what was scheduled, and what was completed across many contexts.

A useful student assistant should therefore do more than display information. It should help transform academic inputs into actionable schedules, explanations, quizzes, and progress summaries.

## 3. Project Vision

The vision of StudyBuddy is to become a personal academic command centre for students. The system should reduce the mental effort required to organise university work while supporting effective study behaviour.

The intended user experience is simple: a student enters subjects, timetable classes, and tasks once; the system then provides a dashboard, generates a realistic study schedule, answers academic questions, turns PDF notes into quizzes, and reports progress over time.

## 4. Project Objectives

The project objectives were defined as follows:

1. Build a functional Flask web application for academic management.
2. Provide CRUD operations for subjects, weekly timetable entries, and academic tasks.
3. Display a dashboard that summarises deadlines, study sessions, and quiz results.
4. Implement an AI-assisted study planner that avoids timetable conflicts and prioritises urgent work.
5. Integrate Groq for chatbot responses, planner assistance, and quiz generation.
6. Implement PDF upload and text extraction for study material.
7. Generate multiple-choice quiz questions from PDF content.
8. Allow students to attempt quizzes, receive scores, and review explanations.
9. Track academic progress using stored database records.
10. Document the system professionally for academic submission and future development.

## 5. Proposed Solution

StudyBuddy was designed as a modular monolith: a single Flask application backed by SQLite, with separate service modules for AI, PDF processing, and study planning.

The proposed solution consists of five major components:

1. **Academic management module** — subjects, timetable, and tasks.
2. **Planning module** — study preferences and generated weekly schedules.
3. **AI learning module** — Groq-powered tutor and quiz generation.
4. **Assessment module** — PDF upload, MCQ generation, attempts, scoring, and review.
5. **Progress module** — statistics derived from stored records.

This structure keeps the user interface straightforward while separating concerns in the backend.

## 6. Functional Requirements

The following functional requirements were implemented and verified during development.

| ID | Requirement | Implementation |
|---|---|---|
| FR-01 | User can view a dashboard | Dashboard route aggregates counts, deadlines, sessions, progress, and recent quizzes |
| FR-02 | User can add subjects | Subject CRUD with name, optional course code, and colour |
| FR-03 | User can manage weekly classes | Timetable CRUD by subject, weekday, time, and location |
| FR-04 | User can manage tasks | Tasks support assignment, quiz, midterm, final, due date, priority, and completion |
| FR-05 | User can mark tasks complete | Completion toggle updates database and UI status |
| FR-06 | User can save planner preferences | Preferences stored in singleton `preferences` row |
| FR-07 | System can generate a study plan | Planner creates `schedules` and `study_sessions` records |
| FR-08 | Planner avoids class clashes | Candidate blocks are checked against timetable and manual sessions |
| FR-09 | User can update generated sessions | Sessions can be marked completed or skipped |
| FR-10 | User can chat with an AI tutor | Chatbot stores messages and calls Groq through Flask |
| FR-11 | User can upload PDF material | Multipart upload with extension and size validation |
| FR-12 | System can extract PDF text | `pypdf` extracts text and stores it in `pdf_documents` |
| FR-13 | System can generate quiz questions | Groq returns validated MCQs with options, answers, and explanations |
| FR-14 | User can attempt a quiz | Interactive question navigation and answer submission |
| FR-15 | System can score quizzes | Correct answers are calculated and stored with percentage |
| FR-16 | User can review results | Completed attempt page shows correct answers and explanations |
| FR-17 | User can view progress | Progress page shows task/session/quiz statistics and upcoming exams |
| FR-18 | System can report AI status | `/api/ai/status` verifies Groq configuration safely |

## 7. Non-Functional Requirements

| Category | Requirement | How it was addressed |
|---|---|---|
| Usability | Simple, responsive interface | Bootstrap 5 dark theme, mobile offcanvas navigation, clear cards/forms |
| Reliability | Work even if AI fails | Planner has deterministic local fallback; AI errors are handled gracefully |
| Security | Protect secrets and uploads | `.env` is gitignored; API key stays server-side; uploads restricted to PDF |
| Performance | Avoid excessive AI usage | Long PDFs are sampled; chatbot history is trimmed; quiz context is capped |
| Maintainability | Readable project structure | Flask routes, service modules, SQL helpers, and templates are separated |
| Portability | Easy local setup | Standard `requirements.txt`, `.env.example`, auto-created SQLite DB |
| Data integrity | Preserve relationships | Foreign keys, constraints, transactions for quiz generation |
| Documentation | Support academic review | README, docs folder, database documentation, testing notes, and project report |

## 8. Technologies Used

| Technology | Role | Reason for use |
|---|---|---|
| Python 3 | Application language | Readable, widely used for web and AI integration |
| Flask | Backend framework | Lightweight, suitable for a semester project |
| SQLite | Database | Serverless relational database, easy local persistence |
| HTML5/CSS3 | Markup and styling | Standard web interface |
| Bootstrap 5 | UI components | Responsive cards, forms, modals, navigation |
| Vanilla JavaScript | Client-side behaviour | Chat, quiz navigation, modal handling without a framework |
| Groq API | Generative AI | Fast LLM inference for chat, planning, and quiz generation |
| `groq` Python SDK | Groq client | Official client for server-side API calls |
| `pypdf` | PDF processing | Extract text from PDF uploads |
| `python-dotenv` | Configuration | Load `.env` secrets safely |
| Git/GitHub | Version control | Project submission and collaboration |

## 9. System Architecture

StudyBuddy follows a traditional server-rendered web architecture.

```mermaid
flowchart LR
    User[Student browser] --> UI[Bootstrap templates + vanilla JS]
    UI --> Flask[Flask routes in app.py]
    Flask --> DB[(SQLite database)]
    Flask --> PDF[pdf_service.py / pypdf]
    Flask --> Planner[study_planner.py]
    Planner --> AI[ai_service.py]
    PDF --> AI
    Flask --> AI
    AI --> Groq[Groq API]
```

### Layers

- **Presentation layer:** Jinja2 templates, Bootstrap components, static CSS/JS.
- **Application layer:** Flask routes, validation, serialisation, and business workflow.
- **Service layer:** AI calls, PDF extraction, and schedule generation.
- **Data layer:** SQLite through `database/db.py` helpers.

### Request flows

- Standard pages are rendered by Flask route handlers.
- CRUD forms use POST/redirect/GET.
- Chatbot messages use JSON `fetch()` requests.
- Quiz generation uses `multipart/form-data` uploads.
- AI responses are processed server-side before being shown or stored.

## 10. Database Design

The database contains ten tables:

- `subjects` — academic subjects.
- `timetable_entries` — weekly class times.
- `academic_tasks` — assignments, quizzes, midterms, and finals.
- `schedules` — generated plan metadata.
- `study_sessions` — planned/manual study blocks.
- `preferences` — singleton planner settings.
- `pdf_documents` — uploaded PDF metadata and extracted text.
- `quiz_attempts` — quiz attempts and scores.
- `quiz_questions` — generated MCQ questions.
- `chat_messages` — chatbot history.

Key relationships include:

- A subject can have many timetable entries and tasks.
- A schedule can contain many study sessions.
- A PDF document can have many quiz attempts.
- A quiz attempt can contain many questions.

Constraints include primary keys, foreign keys, checks for task/session/question types, unique subject/timetable constraints, and indexes for common dashboard/progress queries. The full schema is documented in `docs/DATABASE.md`.

## 11. Implementation Details

### Flask application

`app.py` implements the application factory pattern through `create_app()`. Routes are grouped by feature and share helper functions for validation, preference upserts, task serialisation, and date/time handling.

### Academic management

Subjects, timetable entries, and tasks use standard CRUD forms with Bootstrap modals. Validation prevents empty required fields and invalid dates/times. Duplicate subject names/codes and duplicate timetable slots are handled through database constraints.

### Study planner

The planner is implemented in `services/study_planner.py`. It:

1. Normalises user preferences.
2. Checks that subjects/tasks exist.
3. Builds candidate study blocks within preferred days and daily study-hour limits.
4. Avoids overlaps with timetable entries and manual sessions.
5. Attempts Groq-based allocation when configured.
6. Falls back to deterministic local allocation if AI output is unusable.
7. Stores the plan in `schedules` and `study_sessions`.

The local fallback uses urgency scoring based on due dates and priority, while balancing focus across subjects.

### PDF and quiz pipeline

`services/pdf_service.py` validates PDF extensions, stores uploaded files safely, extracts text with `pypdf`, and caps stored text length. `services/ai_service.py` asks Groq for structured JSON questions. `app.py` validates the returned questions, stores them transactionally, and scores submitted answers.

### Frontend

Templates extend `base.html`, which provides navigation, flash messages, Bootstrap assets, and shared styling. Page-specific scripts handle modal population, chat submission, quiz navigation, and upload interactions.

## 12. AI Integration

StudyBuddy uses Groq through a single server-side service module, `services/ai_service.py`.

### Configuration

- API key: `GROQ_API_KEY` in `.env`.
- Model: `GROQ_MODEL`, currently `openai/gpt-oss-120b`.
- Client creation is lazy and cached per application instance.

### Chatbot

The chatbot stores user/assistant messages in `chat_messages`, loads recent context, prepends a tutor system prompt, and returns the assistant reply as JSON. Long histories and long messages are trimmed to reduce token usage.

### Planner

The planner sends slot and academic context to Groq with JSON mode when available. It validates returned subject names and slot IDs before using them. If the response is invalid or too small, the local scheduler is used.

### Quiz generation

Quiz generation sends sampled PDF context to Groq and validates each returned question for:

- Non-empty question text.
- Exactly four options.
- Correct answer index between 0 and 3.
- Optional explanation.

Invalid items are discarded. If too few valid questions remain, generation fails safely.

### Error handling

`_friendly_groq_error()` converts API errors into readable messages for rate limits, invalid keys, unavailable models, and oversized requests. API keys and raw provider details are not exposed to the browser.

## 13. Testing and Results

Testing was performed during development using Flask test clients, direct service calls, route requests, curl commands, and browser-based checks. The detailed record is in `docs/TESTING.md`.

Verified results include:

- All main pages returned HTTP 200.
- SQLite schema creation and persistence worked across restarts.
- Subject, timetable, task, and completion flows were exercised.
- Planner preferences and schedule generation worked.
- Timetable conflicts were avoided in generated schedules.
- Chatbot returned a real Groq response after configuration.
- `/api/ai/status` verified the Groq connection without exposing the key.
- PDF extraction succeeded for a generated text PDF.
- Quiz generation succeeded with real Groq for test material.
- A large-context TPM failure was reproduced and fixed by reducing sampled context.
- Quiz scoring/review logic was verified during earlier mocked generation tests.
- Mobile navigation and text contrast issues were found and fixed.

Known limitations remain documented rather than hidden; see Sections 14 and 15.

## 14. Limitations

1. **Single-user deployment:** there is no authentication or multi-user data isolation.
2. **No OCR:** scanned/image-only PDFs are not supported unless text is extractable.
3. **Fixed planner window:** generated study time is limited to configured hours within a 09:00–21:00 window.
4. **Sampled PDF context:** very long documents are represented by chunks rather than sent in full.
5. **Rate limits:** Groq quota limits can affect very large prompts or long conversations.
6. **Text-quality dependency:** quiz quality depends on PDF extraction quality.
7. **Limited question types:** quizzes currently use MCQs only.
8. **No notifications:** the app does not send email or push reminders.

## 15. Future Enhancements

Possible future improvements include:

- User authentication and multi-user support.
- OCR for scanned lecture notes.
- Calendar export for study sessions.
- Deadline notifications and reminders.
- Additional quiz formats such as true/false, fill-in-the-blank, and short answer.
- Richer analytics such as study streaks and subject-wise time tracking.
- Deployment options with managed secrets and hosted SQLite/PostgreSQL.
- Integration with institutional learning management systems.

## 16. Conclusion

StudyBuddy successfully demonstrates how a relatively small Flask application can combine academic organisation, constraint-aware planning, PDF processing, and generative AI into a coherent student assistant.

The project achieved its main objectives: it provides structured management for academic data, generates personalised study schedules, offers AI tutoring, converts PDFs into quizzes, scores attempts, and reports progress. The use of SQLite keeps the system easy to run locally, while Groq provides accessible AI capabilities without requiring the project to host a model.

The implementation also shows the importance of graceful degradation: the planner remains useful without AI, errors are presented clearly, secrets are kept out of source control, and the documentation supports both users and future developers.

## 17. References

- Flask Documentation — <https://flask.palletsprojects.com/>
- SQLite Documentation — <https://www.sqlite.org/docs.html>
- Bootstrap Documentation — <https://getbootstrap.com/docs/5.3/>
- Groq Documentation — <https://console.groq.com/docs/overview>
- `groq` Python SDK — <https://github.com/groq/groq-python>
- `pypdf` Documentation — <https://pypi.org/project/pypdf/>
- `python-dotenv` Documentation — <https://github.com/theskumar/python-dotenv>
- MDN Web Docs — HTML/CSS/JavaScript references — <https://developer.mozilla.org/>
