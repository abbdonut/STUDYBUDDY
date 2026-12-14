# Database Documentation

StudyBuddy uses a single SQLite database file, created automatically at `database/studybuddy.db` unless `DATABASE_PATH` is overridden.

The schema is defined in `database/schema.sql` and applied by `database/db.py:init_db()` on application startup. All tables use `CREATE TABLE IF NOT EXISTS`, so startup is idempotent.

## Conventions

- Primary keys are `INTEGER PRIMARY KEY AUTOINCREMENT` unless the table is a singleton.
- Dates are stored as `YYYY-MM-DD` text.
- Times are stored as `HH:MM` 24-hour text.
- Booleans are stored as `INTEGER` values `0` or `1`.
- `day_of_week` uses Python/ISO weekday numbering: `0 = Monday` through `6 = Sunday`.
- `preferred_days` is a comma-separated string such as `0,1,2,3,4`.
- JSON payloads are stored as `TEXT` containing JSON (`options_json`, `user_answers_json`).
- Foreign keys are enabled per connection with `PRAGMA foreign_keys = ON`.

## Entity relationship diagram

```mermaid
erDiagram
    subjects ||--o{ timetable_entries : "has classes"
    subjects ||--o{ academic_tasks : "has tasks"
    subjects ||--o{ study_sessions : "focuses"
    schedules ||--o{ study_sessions : "contains"
    pdf_documents ||--o{ quiz_attempts : "has attempts"
    quiz_attempts ||--o{ quiz_questions : "contains"

    subjects {
        int id PK
        text name
        text code
        text color
        text created_at
    }

    timetable_entries {
        int id PK
        int subject_id FK
        int day_of_week
        text start_time
        text end_time
        text location
        text created_at
    }

    academic_tasks {
        int id PK
        text title
        int subject_id FK
        text task_type
        text description
        text due_date
        text priority
        int is_completed
        text created_at
    }

    schedules {
        int id PK
        text generated_at
        text method
        text summary
    }

    study_sessions {
        int id PK
        int schedule_id FK
        int subject_id FK
        text title
        text session_date
        text start_time
        text end_time
        int duration_minutes
        text status
        text source
        text reason
        text notes
        text created_at
    }

    preferences {
        int id PK
        text student_name
        real study_hours_per_day
        text preferred_days
        int session_duration
        int break_duration
        text additional_preferences
        text updated_at
    }

    pdf_documents {
        int id PK
        text original_filename
        text stored_filename
        int file_size
        text extracted_text
        int text_length
        text created_at
    }

    quiz_attempts {
        int id PK
        int pdf_id FK
        text title
        int total_questions
        int correct_count
        real score_percentage
        text user_answers_json
        text status
        text created_at
        text completed_at
    }

    quiz_questions {
        int id PK
        int attempt_id FK
        int question_number
        text question_text
        text options_json
        int correct_answer
        text explanation
        text difficulty
        text created_at
    }

    chat_messages {
        int id PK
        text role
        text content
        text created_at
    }
```

## Tables

### `subjects`

Stores university subjects.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Subject identifier |
| `name` | TEXT | NOT NULL | Subject name |
| `code` | TEXT | NOT NULL DEFAULT `''` | Optional course code |
| `color` | TEXT | NOT NULL DEFAULT `'#4f8cff'` | UI accent colour |
| `created_at` | TEXT | NOT NULL DEFAULT `CURRENT_TIMESTAMP` | Creation timestamp |

Unique constraint: `(name, code)`.

### `timetable_entries`

Stores weekly university classes.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Entry identifier |
| `subject_id` | INTEGER | NOT NULL, FK → `subjects.id` | Related subject |
| `day_of_week` | INTEGER | NOT NULL, CHECK 0–6 | Monday=0 … Sunday=6 |
| `start_time` | TEXT | NOT NULL | Class start `HH:MM` |
| `end_time` | TEXT | NOT NULL | Class end `HH:MM` |
| `location` | TEXT | NOT NULL DEFAULT `''` | Room/location |
| `created_at` | TEXT | NOT NULL DEFAULT `CURRENT_TIMESTAMP` | Creation timestamp |

Foreign key: `subject_id` → `subjects.id` `ON DELETE CASCADE`.
Unique constraint: `(subject_id, day_of_week, start_time)`.

### `academic_tasks`

Stores assignments, quizzes, midterms, and finals.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Task identifier |
| `title` | TEXT | NOT NULL | Task title |
| `subject_id` | INTEGER | FK → `subjects.id` | Optional subject |
| `task_type` | TEXT | CHECK in `assignment`, `quiz`, `midterm`, `final` | Task category |
| `description` | TEXT | NOT NULL DEFAULT `''` | Optional notes |
| `due_date` | TEXT | NOT NULL | Due date `YYYY-MM-DD` |
| `priority` | TEXT | CHECK in `low`, `medium`, `high` | Priority |
| `is_completed` | INTEGER | CHECK 0/1 | Completion flag |
| `created_at` | TEXT | NOT NULL DEFAULT `CURRENT_TIMESTAMP` | Creation timestamp |

Foreign key: `subject_id` → `subjects.id` `ON DELETE SET NULL`.

### `schedules`

Stores metadata for generated study plans.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Schedule identifier |
| `generated_at` | TEXT | NOT NULL DEFAULT `CURRENT_TIMESTAMP` | Generation timestamp |
| `method` | TEXT | NOT NULL | `groq-ai` or `local-scheduler` |
| `summary` | TEXT | NOT NULL DEFAULT `''` | AI/local strategy summary |

### `study_sessions`

Stores planned/completed/skipped study blocks.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Session identifier |
| `schedule_id` | INTEGER | FK → `schedules.id` | Parent generated schedule |
| `subject_id` | INTEGER | FK → `subjects.id` | Optional subject focus |
| `title` | TEXT | NOT NULL | Session title |
| `session_date` | TEXT | NOT NULL | Date `YYYY-MM-DD` |
| `start_time` | TEXT | NOT NULL | Start `HH:MM` |
| `end_time` | TEXT | NOT NULL | End `HH:MM` |
| `duration_minutes` | INTEGER | NOT NULL | Planned duration |
| `status` | TEXT | CHECK `planned`, `completed`, `skipped` | Session status |
| `source` | TEXT | CHECK `manual`, `generated` | Origin |
| `reason` | TEXT | NOT NULL DEFAULT `''` | Planner rationale |
| `notes` | TEXT | NOT NULL DEFAULT `''` | Optional notes |
| `created_at` | TEXT | NOT NULL DEFAULT `CURRENT_TIMESTAMP` | Creation timestamp |

Foreign keys: `schedule_id` → `schedules.id` and `subject_id` → `subjects.id`, both `ON DELETE SET NULL`.

### `preferences`

Singleton planner preferences row (`id = 1`).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, CHECK `id = 1` | Singleton key |
| `student_name` | TEXT | NOT NULL DEFAULT `'Student'` | Dashboard greeting name |
| `study_hours_per_day` | REAL | NOT NULL DEFAULT `2.0` | Daily availability |
| `preferred_days` | TEXT | NOT NULL DEFAULT `'0,1,2,3,4'` | Comma-separated weekdays |
| `session_duration` | INTEGER | NOT NULL DEFAULT `50` | Session length minutes |
| `break_duration` | INTEGER | NOT NULL DEFAULT `10` | Break minutes |
| `additional_preferences` | TEXT | NOT NULL DEFAULT `''` | Free-text preferences |
| `updated_at` | TEXT | NOT NULL DEFAULT `CURRENT_TIMESTAMP` | Last update |

### `pdf_documents`

Stores uploaded PDF metadata and extracted text.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Document identifier |
| `original_filename` | TEXT | NOT NULL | User-facing filename |
| `stored_filename` | TEXT | NOT NULL UNIQUE | UUID-prefixed disk filename |
| `file_size` | INTEGER | NOT NULL | Bytes |
| `extracted_text` | TEXT | NOT NULL DEFAULT `''` | Extracted PDF text |
| `text_length` | INTEGER | NOT NULL DEFAULT `0` | Character count |
| `created_at` | TEXT | NOT NULL DEFAULT `CURRENT_TIMESTAMP` | Upload timestamp |

### `quiz_attempts`

Stores quiz attempts and scores.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Attempt identifier |
| `pdf_id` | INTEGER | NOT NULL, FK → `pdf_documents.id` | Source document |
| `title` | TEXT | NOT NULL | Attempt title |
| `total_questions` | INTEGER | NOT NULL | Question count |
| `correct_count` | INTEGER | NOT NULL DEFAULT `0` | Correct answers |
| `score_percentage` | REAL | NOT NULL DEFAULT `0` | Score |
| `user_answers_json` | TEXT | NOT NULL DEFAULT `'{}'` | JSON map of question id → selected option |
| `status` | TEXT | CHECK `in_progress`, `completed` | Attempt status |
| `created_at` | TEXT | NOT NULL DEFAULT `CURRENT_TIMESTAMP` | Creation timestamp |
| `completed_at` | TEXT | nullable | Completion timestamp |

Foreign key: `pdf_id` → `pdf_documents.id` `ON DELETE CASCADE`.

### `quiz_questions`

Stores generated MCQ questions for an attempt.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Question identifier |
| `attempt_id` | INTEGER | NOT NULL, FK → `quiz_attempts.id` | Parent attempt |
| `question_number` | INTEGER | NOT NULL | Display order |
| `question_text` | TEXT | NOT NULL | Question prompt |
| `options_json` | TEXT | NOT NULL | JSON array of four options |
| `correct_answer` | INTEGER | NOT NULL | Correct option index 0–3 |
| `explanation` | TEXT | NOT NULL DEFAULT `''` | Explanation |
| `difficulty` | TEXT | NOT NULL DEFAULT `'medium'` | easy/medium/hard |
| `created_at` | TEXT | NOT NULL DEFAULT `CURRENT_TIMESTAMP` | Creation timestamp |

Foreign key: `attempt_id` → `quiz_attempts.id` `ON DELETE CASCADE`.

### `chat_messages`

Stores chatbot conversation history.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Message identifier |
| `role` | TEXT | CHECK `user`, `assistant` | Sender role |
| `content` | TEXT | NOT NULL | Message body |
| `created_at` | TEXT | NOT NULL DEFAULT `CURRENT_TIMESTAMP` | Timestamp |

## Relationships and deletion behaviour

- Deleting a subject removes its timetable entries (`CASCADE`) but keeps tasks/sessions with `subject_id = NULL` (`SET NULL`).
- Deleting a PDF document removes its quiz attempts and questions through cascading foreign keys.
- Generated schedules keep completed/past sessions when a new plan is generated; only future generated planned/skipped sessions are replaced.

## Indexes

- `idx_tasks_due_date` on `academic_tasks(due_date, is_completed)`
- `idx_sessions_date` on `study_sessions(session_date, status)`
- `idx_quiz_attempts_pdf` on `quiz_attempts(pdf_id)`

## Data retrieval patterns

- Dashboard queries aggregate counts and fetch small ordered lists.
- Planner fetches all subjects/tasks/timetable/manual sessions before generating.
- Quiz pages join `quiz_attempts` to `pdf_documents` for filenames.
- Progress queries use `SUM`, `COUNT`, `AVG`, and `MAX` over stored records.

## Multi-user update

A `users` table was added. Every data table now has a `user_id` column referencing `users(id)` with `ON DELETE CASCADE`. All application queries are scoped to the logged-in user. `preferences` is now per-user (primary key `user_id`) instead of a singleton row. The same schema is available for PostgreSQL in `database/schema_postgres.sql`, selected automatically when `DATABASE_URL` is set.
