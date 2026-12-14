import sqlite3
from pathlib import Path

from flask import current_app


def _is_postgres():
    return current_app.config.get("DATABASE_URL", "").startswith(("postgres://", "postgresql://"))


def _translate(query):
    if _is_postgres():
        return query.replace("?", "%s")
    return query


def get_db():
    if _is_postgres():
        import psycopg
        from psycopg.rows import dict_row

        connection = psycopg.connect(
            current_app.config["DATABASE_URL"], row_factory=dict_row
        )
        return connection

    db = sqlite3.connect(current_app.config["DATABASE_PATH"])
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_db():
    if _is_postgres():
        schema_path = Path(__file__).with_name("schema_postgres.sql")
        connection = get_db()
        try:
            statements = [
                statement.strip()
                for statement in schema_path.read_text().split(";")
                if statement.strip()
            ]
            for statement in statements:
                connection.execute(statement)
            connection.commit()
        finally:
            connection.close()
        return

    db_path = Path(current_app.config["DATABASE_PATH"])
    db_path.parent.mkdir(parents=True, exist_ok=True)
    schema_path = Path(__file__).with_name("schema.sql")
    with sqlite3.connect(db_path) as connection:
        connection.executescript(schema_path.read_text())
    _migrate_sqlite_users(db_path)


def _migrate_sqlite_users(db_path):
    """Add auth/user_id columns to an existing pre-auth SQLite database."""
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys = OFF")
        _ensure_users_table(connection)
        admin_id = _ensure_admin_user(connection)

        _migrate_subjects_table(connection, admin_id)

        owned_tables = [
            "timetable_entries",
            "academic_tasks",
            "schedules",
            "study_sessions",
            "pdf_documents",
            "quiz_attempts",
            "chat_messages",
        ]
        for table in owned_tables:
            _ensure_user_column(connection, table, admin_id)

        _migrate_preferences_table(connection, admin_id)
        _ensure_user_indexes(connection)
        connection.commit()
    finally:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.close()


def _ensure_users_table(connection):
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            display_name TEXT NOT NULL DEFAULT '',
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )


def _ensure_admin_user(connection):
    row = connection.execute("SELECT id FROM users ORDER BY id LIMIT 1").fetchone()
    if row:
        return row["id"]

    legacy_has_data = _legacy_data_exists(connection)
    if not legacy_has_data:
        return None

    from werkzeug.security import generate_password_hash

    username = current_app.config["BOOTSTRAP_ADMIN_USERNAME"]
    password = current_app.config["BOOTSTRAP_ADMIN_PASSWORD"]
    display_name = "Admin"
    connection.execute(
        "INSERT INTO users (username, display_name, password_hash) VALUES (?, ?, ?)",
        (username, display_name, generate_password_hash(password, method="scrypt")),
    )
    return connection.execute("SELECT last_insert_rowid()").fetchone()[0]


def _legacy_data_exists(connection):
    checks = [
        "SELECT COUNT(*) FROM subjects",
        "SELECT COUNT(*) FROM timetable_entries",
        "SELECT COUNT(*) FROM academic_tasks",
        "SELECT COUNT(*) FROM schedules",
        "SELECT COUNT(*) FROM study_sessions",
        "SELECT COUNT(*) FROM pdf_documents",
        "SELECT COUNT(*) FROM quiz_attempts",
        "SELECT COUNT(*) FROM chat_messages",
    ]
    for query in checks:
        try:
            if connection.execute(query).fetchone()[0]:
                return True
        except sqlite3.OperationalError:
            continue
    try:
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(preferences)")}
        if "id" in columns and connection.execute("SELECT COUNT(*) FROM preferences").fetchone()[0]:
            return True
    except sqlite3.OperationalError:
        pass
    return False


def _ensure_user_column(connection, table, admin_id):
    columns = {row["name"] for row in connection.execute(f"PRAGMA table_info({table})")}
    if "user_id" in columns:
        return
    connection.execute(
        f"ALTER TABLE {table} ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE CASCADE"
    )
    if admin_id:
        connection.execute(f"UPDATE {table} SET user_id = ? WHERE user_id IS NULL", (admin_id,))


def _migrate_subjects_table(connection, admin_id):
    columns = {row["name"] for row in connection.execute("PRAGMA table_info(subjects)")}
    if "user_id" in columns:
        return

    connection.execute(
        """
        CREATE TABLE subjects_new (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            name TEXT NOT NULL,
            code TEXT NOT NULL DEFAULT '',
            color TEXT NOT NULL DEFAULT '#4f8cff',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, name, code)
        )
        """
    )
    if admin_id:
        connection.execute(
            """
            INSERT INTO subjects_new (id, user_id, name, code, color, created_at)
            SELECT id, ?, name, code, color, created_at
            FROM subjects
            """,
            (admin_id,),
        )
    connection.execute("DROP TABLE subjects")
    connection.execute("ALTER TABLE subjects_new RENAME TO subjects")


def _ensure_user_indexes(connection):
    connection.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_tasks_user_due ON academic_tasks(user_id, due_date, is_completed);
        CREATE INDEX IF NOT EXISTS idx_sessions_user_date ON study_sessions(user_id, session_date, status);
        CREATE INDEX IF NOT EXISTS idx_quiz_attempts_user ON quiz_attempts(user_id);
        CREATE INDEX IF NOT EXISTS idx_chat_user ON chat_messages(user_id, id);
        """
    )


def _migrate_preferences_table(connection, admin_id):
    columns = {row["name"] for row in connection.execute("PRAGMA table_info(preferences)")}
    if "user_id" in columns:
        return

    connection.execute("ALTER TABLE preferences RENAME TO preferences_legacy")
    connection.execute(
        """
        CREATE TABLE preferences (
            user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            student_name TEXT NOT NULL DEFAULT 'Student',
            study_hours_per_day REAL NOT NULL DEFAULT 2.0,
            preferred_days TEXT NOT NULL DEFAULT '0,1,2,3,4',
            session_duration INTEGER NOT NULL DEFAULT 50,
            break_duration INTEGER NOT NULL DEFAULT 10,
            additional_preferences TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    if admin_id:
        connection.execute(
            """
            INSERT INTO preferences
            (user_id, student_name, study_hours_per_day, preferred_days,
             session_duration, break_duration, additional_preferences, updated_at)
            SELECT ?, student_name, study_hours_per_day, preferred_days,
                   session_duration, break_duration, additional_preferences, updated_at
            FROM preferences_legacy
            ORDER BY id
            LIMIT 1
            """,
            (admin_id,),
        )
    connection.execute("DROP TABLE preferences_legacy")


def query_db(query, args=(), one=False):
    db = get_db()
    try:
        rows = db.execute(_translate(query), tuple(args)).fetchall()
        return (rows[0] if rows else None) if one else rows
    finally:
        db.close()


def execute_db(query, args=(), returning=False):
    db = get_db()
    translated = _translate(query)
    try:
        if _is_postgres() and returning:
            cursor = db.execute(f"{translated} RETURNING id", tuple(args))
            row = cursor.fetchone()
            db.commit()
            return row["id"] if row else None
        cursor = db.execute(translated, tuple(args))
        db.commit()
        return getattr(cursor, "lastrowid", None)
    finally:
        db.close()
