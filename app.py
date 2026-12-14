import json
import re
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from flask import (
    Flask,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from database.db import execute_db, get_db, init_db, query_db
from services import ai_service, pdf_service, study_planner

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
TASK_TYPES = {"assignment", "quiz", "midterm", "final"}
PRIORITIES = {"low", "medium", "high"}
SESSION_STATUSES = {"planned", "completed", "skipped"}
PUBLIC_ENDPOINTS = {"static", "login", "login_page", "signup", "signup_page", "health"}
USERNAME_RE = re.compile(r"^[a-z0-9_]{3,30}$")


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    with app.app_context():
        init_db()

    @app.before_request
    def require_auth():
        if request.endpoint in PUBLIC_ENDPOINTS or request.endpoint is None:
            return None
        if session.get("user_id"):
            return None
        wants_json = request.path.startswith("/api/") or request.endpoint == "chatbot_message"
        if wants_json or request.accept_mimetypes.best == "application/json":
            return jsonify({"error": "Authentication required."}), 401
        return redirect(url_for("login", next=request.path))

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", title="Page not found", message="The page you requested does not exist."), 404

    @app.errorhandler(413)
    def file_too_large(_error):
        flash("The uploaded file is too large. Please choose a smaller PDF.", "danger")
        return redirect(url_for("quiz_page"))

    @app.errorhandler(500)
    def server_error(error):
        current_app.logger.exception("Unhandled application error")
        return render_template("error.html", title="Something went wrong", message="StudyBuddy hit an unexpected error. Please try again."), 500

    # ------------------------------- Auth ---------------------------------

    @app.get("/health")
    def health():
        try:
            query_db("SELECT 1", one=True)
            return jsonify({"status": "ok"})
        except Exception:
            current_app.logger.exception("Health check database failure")
            return jsonify({"status": "error"}), 500

    @app.get("/signup")
    def signup_page():
        if session.get("user_id"):
            return redirect(url_for("dashboard"))
        return render_template("signup.html", title="Create account")

    @app.post("/signup")
    def signup():
        username = clean_text(request.form.get("username"), 30).lower()
        password = request.form.get("password", "")
        display_name = clean_text(request.form.get("display_name"), 80)

        if not USERNAME_RE.match(username):
            flash("Username must be 3-30 characters: lowercase letters, numbers, or underscores.", "danger")
            return redirect(url_for("signup_page"))
        if len(password) < 8:
            flash("Password must be at least 8 characters.", "danger")
            return redirect(url_for("signup_page"))
        if query_db("SELECT id FROM users WHERE username = ?", (username,), one=True):
            flash("That username is already taken.", "warning")
            return redirect(url_for("signup_page"))

        user_id = execute_db(
            "INSERT INTO users (username, display_name, password_hash) VALUES (?, ?, ?)",
            (username, display_name or username, generate_password_hash(password, method="scrypt")),
            returning=True,
        )
        session.clear()
        session["user_id"] = user_id
        session["username"] = username
        session["display_name"] = display_name or username
        session.permanent = True
        flash("Account created. Welcome to StudyBuddy!", "success")
        return redirect(url_for("dashboard"))

    @app.get("/login")
    def login_page():
        if session.get("user_id"):
            return redirect(url_for("dashboard"))
        return render_template("login.html", title="Log in")

    @app.post("/login")
    def login():
        username = clean_text(request.form.get("username"), 30).lower()
        password = request.form.get("password", "")
        user = query_db("SELECT * FROM users WHERE username = ?", (username,), one=True)
        if not user or not check_password_hash(user["password_hash"], password):
            flash("Invalid username or password.", "danger")
            return redirect(url_for("login_page"))

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["display_name"] = user["display_name"] or user["username"]
        session.permanent = True
        next_url = _safe_next(request.form.get("next") or request.args.get("next"))
        return redirect(next_url)

    @app.post("/logout")
    def logout():
        session.clear()
        flash("You have been logged out.", "success")
        return redirect(url_for("login_page"))

    # ------------------------------- Dashboard -------------------------------

    @app.get("/")
    def dashboard():
        uid = current_user_id()
        today = date.today().isoformat()
        preferences = get_preferences(uid)

        stats = {
            "subjects": scalar("SELECT COUNT(*) FROM subjects WHERE user_id = ?", (uid,)),
            "pending_tasks": scalar("SELECT COUNT(*) FROM academic_tasks WHERE user_id = ? AND is_completed = 0", (uid,)),
            "completed_tasks": scalar("SELECT COUNT(*) FROM academic_tasks WHERE user_id = ? AND is_completed = 1", (uid,)),
            "upcoming_exams": scalar(
                "SELECT COUNT(*) FROM academic_tasks WHERE user_id = ? AND is_completed = 0 AND task_type IN ('midterm', 'final') AND due_date >= ?",
                (uid, today),
            ),
            "completed_sessions": scalar("SELECT COUNT(*) FROM study_sessions WHERE user_id = ? AND status = 'completed'", (uid,)),
            "planned_sessions": scalar("SELECT COUNT(*) FROM study_sessions WHERE user_id = ? AND status = 'planned' AND session_date >= ?", (uid, today)),
            "quiz_attempts": scalar("SELECT COUNT(*) FROM quiz_attempts WHERE user_id = ? AND status = 'completed'", (uid,)),
        }
        stats["total_tasks"] = stats["pending_tasks"] + stats["completed_tasks"]
        stats["task_completion_rate"] = round(stats["completed_tasks"] / stats["total_tasks"] * 100) if stats["total_tasks"] else 0
        stats["session_completion_rate"] = round(
            stats["completed_sessions"] / max(1, stats["completed_sessions"] + stats["planned_sessions"]) * 100
        )

        quiz_row = query_db(
            "SELECT COUNT(*) AS attempts, AVG(score_percentage) AS average_score, MAX(score_percentage) AS best_score FROM quiz_attempts WHERE user_id = ? AND status = 'completed'",
            (uid,),
            one=True,
        )
        stats["average_quiz_score"] = round(quiz_row["average_score"] or 0, 1)
        stats["best_quiz_score"] = round(quiz_row["best_score"] or 0, 1)

        upcoming_tasks = [
            serialise_task(row)
            for row in query_db(
                """
                SELECT t.*, s.name AS subject_name, s.code AS subject_code
                FROM academic_tasks t
                LEFT JOIN subjects s ON s.id = t.subject_id
                WHERE t.is_completed = 0 AND t.user_id = ?
                ORDER BY t.due_date ASC, CASE t.priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END
                LIMIT 6
                """,
                (uid,),
            )
        ]

        today_sessions = [
            dict(row)
            for row in query_db(
                """
                SELECT ss.*, s.name AS subject_name, s.color AS subject_color
                FROM study_sessions ss
                LEFT JOIN subjects s ON s.id = ss.subject_id
                WHERE ss.session_date = ? AND ss.user_id = ?
                ORDER BY ss.start_time ASC
                LIMIT 8
                """,
                (today, uid),
            )
        ]

        recent_quizzes = [
            dict(row)
            for row in query_db(
                """
                SELECT a.*, p.original_filename
                FROM quiz_attempts a
                JOIN pdf_documents p ON p.id = a.pdf_id
                WHERE a.status = 'completed' AND a.user_id = ?
                ORDER BY a.completed_at DESC
                LIMIT 3
                """,
                (uid,),
            )
        ]

        return render_template(
            "dashboard.html",
            title="Dashboard",
            preferences=preferences,
            stats=stats,
            upcoming_tasks=upcoming_tasks,
            today_sessions=today_sessions,
            recent_quizzes=recent_quizzes,
            today_label=date.today().strftime("%A, %d %B %Y"),
        )

    # ------------------------------- Subjects -------------------------------

    @app.get("/subjects")
    def subjects_page():
        uid = current_user_id()
        subjects = [
            dict(row)
            for row in query_db(
                """
                SELECT s.*,
                       (SELECT COUNT(*) FROM academic_tasks t WHERE t.subject_id = s.id AND t.user_id = s.user_id) AS task_count,
                       (SELECT COUNT(*) FROM timetable_entries te WHERE te.subject_id = s.id AND te.user_id = s.user_id) AS class_count
                FROM subjects s
                WHERE s.user_id = ?
                ORDER BY LOWER(s.name)
                """,
                (uid,),
            )
        ]
        return render_template("subjects.html", title="Subjects", subjects=subjects)

    @app.post("/subjects")
    def add_subject():
        uid = current_user_id()
        name = clean_text(request.form.get("name"), 120)
        code = clean_text(request.form.get("code"), 30).upper()
        color = clean_text(request.form.get("color"), 20) or "#4f8cff"
        if not name:
            flash("Subject name is required.", "danger")
            return redirect(url_for("subjects_page"))
        try:
            execute_db("INSERT INTO subjects (user_id, name, code, color) VALUES (?, ?, ?, ?)", (uid, name, code, color))
            flash("Subject added.", "success")
        except Exception as exc:
            if not _is_duplicate_error(exc):
                raise
            flash("A subject with that name and code already exists.", "warning")
        return redirect(url_for("subjects_page"))

    @app.post("/subjects/<int:subject_id>/edit")
    def edit_subject(subject_id):
        uid = current_user_id()
        name = clean_text(request.form.get("name"), 120)
        code = clean_text(request.form.get("code"), 30).upper()
        color = clean_text(request.form.get("color"), 20) or "#4f8cff"
        if not name:
            flash("Subject name is required.", "danger")
            return redirect(url_for("subjects_page"))
        try:
            execute_db("UPDATE subjects SET name = ?, code = ?, color = ? WHERE id = ? AND user_id = ?", (name, code, color, subject_id, uid))
            flash("Subject updated.", "success")
        except Exception as exc:
            if not _is_duplicate_error(exc):
                raise
            flash("A subject with that name and code already exists.", "warning")
        return redirect(url_for("subjects_page"))

    @app.post("/subjects/<int:subject_id>/delete")
    def delete_subject(subject_id):
        uid = current_user_id()
        execute_db("DELETE FROM subjects WHERE id = ? AND user_id = ?", (subject_id, uid))
        flash("Subject deleted.", "success")
        return redirect(url_for("subjects_page"))

    # ------------------------------ Timetable ------------------------------

    @app.get("/timetable")
    def timetable_page():
        uid = current_user_id()
        subjects = [dict(row) for row in query_db("SELECT * FROM subjects WHERE user_id = ? ORDER BY LOWER(name)", (uid,))]
        week = [{"index": index, "name": DAY_NAMES[index], "entries": []} for index in range(7)]
        entries = query_db(
            """
            SELECT te.*, s.name AS subject_name, s.color AS subject_color
            FROM timetable_entries te
            JOIN subjects s ON s.id = te.subject_id
            WHERE te.user_id = ?
            ORDER BY te.day_of_week, te.start_time
            """,
            (uid,),
        )
        for entry in entries:
            week[int(entry["day_of_week"])]["entries"].append(dict(entry))
        return render_template("timetable.html", title="Timetable", subjects=subjects, week=week, now_weekday=date.today().weekday())

    @app.post("/timetable")
    def add_timetable_entry():
        save_timetable_entry(None)
        return redirect(url_for("timetable_page"))

    @app.post("/timetable/<int:entry_id>/edit")
    def edit_timetable_entry(entry_id):
        save_timetable_entry(entry_id)
        return redirect(url_for("timetable_page"))

    @app.post("/timetable/<int:entry_id>/delete")
    def delete_timetable_entry(entry_id):
        uid = current_user_id()
        execute_db("DELETE FROM timetable_entries WHERE id = ? AND user_id = ?", (entry_id, uid))
        flash("Timetable entry deleted.", "success")
        return redirect(url_for("timetable_page"))

    # ------------------------------- Tasks ---------------------------------

    @app.get("/tasks")
    def tasks_page():
        uid = current_user_id()
        subjects = [dict(row) for row in query_db("SELECT * FROM subjects WHERE user_id = ? ORDER BY LOWER(name)", (uid,))]
        tasks = [
            serialise_task(row)
            for row in query_db(
                """
                SELECT t.*, s.name AS subject_name, s.code AS subject_code
                FROM academic_tasks t
                LEFT JOIN subjects s ON s.id = t.subject_id
                WHERE t.user_id = ?
                ORDER BY t.is_completed ASC, t.due_date ASC
                """,
                (uid,),
            )
        ]
        return render_template("tasks.html", title="Tasks", subjects=subjects, tasks=tasks)

    @app.post("/tasks")
    def add_task():
        save_task(None)
        return redirect(url_for("tasks_page"))

    @app.post("/tasks/<int:task_id>/edit")
    def edit_task(task_id):
        save_task(task_id)
        return redirect(url_for("tasks_page"))

    @app.post("/tasks/<int:task_id>/delete")
    def delete_task(task_id):
        uid = current_user_id()
        execute_db("DELETE FROM academic_tasks WHERE id = ? AND user_id = ?", (task_id, uid))
        flash("Task deleted.", "success")
        return redirect(url_for("tasks_page"))

    @app.post("/tasks/<int:task_id>/toggle")
    def toggle_task(task_id):
        uid = current_user_id()
        execute_db(
            "UPDATE academic_tasks SET is_completed = CASE WHEN is_completed = 1 THEN 0 ELSE 1 END WHERE id = ? AND user_id = ?",
            (task_id, uid),
        )
        return redirect(url_for("tasks_page"))

    # ------------------------------- Planner -------------------------------

    @app.get("/planner")
    def planner_page():
        uid = current_user_id()
        preferences = get_preferences(uid)
        latest_schedule = query_db("SELECT * FROM schedules WHERE user_id = ? ORDER BY id DESC LIMIT 1", (uid,), one=True)
        schedule_sessions = []
        if latest_schedule:
            schedule_sessions = [
                dict(row)
                for row in query_db(
                    """
                    SELECT ss.*, s.name AS subject_name, s.color AS subject_color
                    FROM study_sessions ss
                    LEFT JOIN subjects s ON s.id = ss.subject_id
                    WHERE ss.schedule_id = ? AND ss.user_id = ?
                    ORDER BY ss.session_date ASC, ss.start_time ASC
                    """,
                    (latest_schedule["id"], uid),
                )
            ]
        return render_template(
            "planner.html",
            title="AI Study Planner",
            preferences=preferences,
            latest_schedule=dict(latest_schedule) if latest_schedule else None,
            schedule_sessions=schedule_sessions,
        )

    @app.post("/planner/generate")
    def generate_planner():
        uid = current_user_id()
        preferences = save_preferences(request.form, uid)
        action = request.form.get("action", "generate")
        if action == "save":
            flash("Study preferences saved.", "success")
            return redirect(url_for("planner_page"))

        subjects = [dict(row) for row in query_db("SELECT * FROM subjects WHERE user_id = ? ORDER BY LOWER(name)", (uid,))]
        tasks = [
            dict(row)
            for row in query_db(
                """
                SELECT t.*, s.name AS subject_name
                FROM academic_tasks t
                LEFT JOIN subjects s ON s.id = t.subject_id
                WHERE t.is_completed = 0 AND t.user_id = ?
                ORDER BY t.due_date ASC, CASE t.priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END
                LIMIT 60
                """,
                (uid,),
            )
        ]
        timetable_entries = [dict(row) for row in query_db("SELECT * FROM timetable_entries WHERE user_id = ?", (uid,))]
        manual_sessions = [
            dict(row)
            for row in query_db(
                """
                SELECT * FROM study_sessions
                WHERE source = 'manual' AND status != 'skipped' AND session_date >= ? AND user_id = ?
                ORDER BY session_date, start_time
                """,
                (date.today().isoformat(), uid),
            )
        ]

        plan, error = study_planner.build_weekly_plan(
            subjects=subjects,
            tasks=tasks,
            timetable_entries=timetable_entries,
            manual_sessions=manual_sessions,
            preferences=preferences,
        )
        if error:
            flash(error, "warning")
            return redirect(url_for("planner_page"))

        try:
            db = get_db()
            try:
                schedule_id = _insert_id(
                    db,
                    "INSERT INTO schedules (user_id, method, summary) VALUES (?, ?, ?)",
                    (uid, plan["method"], plan["summary"]),
                )
                db.execute(
                    _sql(
                        """
                        DELETE FROM study_sessions
                        WHERE source = 'generated' AND session_date >= ? AND status IN ('planned', 'skipped') AND user_id = ?
                        """
                    ),
                    (date.today().isoformat(), uid),
                )
                for session in plan["sessions"]:
                    db.execute(
                        _sql(
                            """
                            INSERT INTO study_sessions
                            (user_id, schedule_id, subject_id, title, session_date, start_time, end_time,
                             duration_minutes, status, source, reason)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """
                        ),
                        (
                            uid,
                            schedule_id,
                            session["subject_id"],
                            session["title"],
                            session["session_date"],
                            session["start_time"],
                            session["end_time"],
                            session["duration_minutes"],
                            session["status"],
                            session["source"],
                            session["reason"],
                        ),
                    )
                db.commit()
            finally:
                db.close()
        except sqlite3.Error:
            current_app.logger.exception("Failed to save generated study plan")
            flash("The schedule was generated but could not be saved. Please try again.", "danger")
            return redirect(url_for("planner_page"))

        method_label = "Groq AI" if plan["method"] == "groq-ai" else "local scheduler"
        flash(f"Weekly study plan generated with {method_label}. {len(plan['sessions'])} sessions saved.", "success")
        return redirect(url_for("planner_page"))

    @app.post("/planner/sessions/<int:session_id>/status")
    def update_session_status(session_id):
        uid = current_user_id()
        status = request.form.get("status")
        if status not in SESSION_STATUSES:
            abort(400)
        execute_db("UPDATE study_sessions SET status = ? WHERE id = ? AND user_id = ?", (status, session_id, uid))
        flash("Study session updated.", "success")
        return redirect(url_for("planner_page"))

    # ------------------------------- Chatbot -------------------------------

    @app.get("/chatbot")
    def chatbot_page():
        uid = current_user_id()
        messages = [
            dict(row)
            for row in query_db("SELECT * FROM chat_messages WHERE user_id = ? ORDER BY id DESC LIMIT 100", (uid,))[::-1]
        ]
        return render_template("chatbot.html", title="AI Tutor", messages=messages)

    @app.post("/chatbot/message")
    def chatbot_message():
        uid = current_user_id()
        payload = request.get_json(silent=True) or {}
        message = clean_text(payload.get("message"), 4000)
        if not message:
            return jsonify({"error": "Please enter a message."}), 400

        execute_db("INSERT INTO chat_messages (user_id, role, content) VALUES (?, 'user', ?)", (uid, message))

        history = [
            {"role": row["role"], "content": row["content"][:2000]}
            for row in query_db("SELECT role, content FROM chat_messages WHERE user_id = ? ORDER BY id DESC LIMIT 12", (uid,))[::-1]
        ]
        system_prompt = (
            "You are StudyBuddy, a clear and encouraging university ICT tutor. "
            "Answer academic questions accurately, structure explanations with short headings or bullet points when useful, "
            "define difficult terms, and keep responses focused on studying and learning. "
            "If the student asks what to study, use practical revision advice. Do not claim access to private data."
        )
        try:
            reply = ai_service.chat([{"role": "system", "content": system_prompt}, *history])
        except ai_service.AIServiceError as exc:
            return jsonify({"error": str(exc)}), 503

        execute_db("INSERT INTO chat_messages (user_id, role, content) VALUES (?, 'assistant', ?)", (uid, reply))
        return jsonify({"reply": reply})

    @app.post("/chatbot/clear")
    def clear_chat():
        uid = current_user_id()
        execute_db("DELETE FROM chat_messages WHERE user_id = ?", (uid,))
        flash("Conversation cleared.", "success")
        return redirect(url_for("chatbot_page"))

    @app.get("/api/ai/status")
    def ai_status():
        if not current_app.config.get("GROQ_API_KEY"):
            return jsonify({"configured": False, "ok": False, "message": "GROQ_API_KEY is not set."})
        try:
            reply = ai_service.chat(
                [{"role": "user", "content": "Reply with exactly: StudyBuddy OK"}],
                max_tokens=100,
            )
        except ai_service.AIServiceError as exc:
            return jsonify({"configured": True, "ok": False, "message": str(exc)}), 502
        return jsonify(
            {
                "configured": True,
                "ok": True,
                "model": current_app.config.get("GROQ_MODEL"),
                "reply": reply,
            }
        )

    # -------------------------------- Quiz ---------------------------------

    @app.get("/quiz")
    def quiz_page():
        uid = current_user_id()
        documents = [dict(row) for row in query_db("SELECT * FROM pdf_documents WHERE user_id = ? ORDER BY id DESC LIMIT 10", (uid,))]
        attempts = [
            dict(row)
            for row in query_db(
                """
                SELECT a.*, p.original_filename
                FROM quiz_attempts a
                JOIN pdf_documents p ON p.id = a.pdf_id
                WHERE a.user_id = ?
                ORDER BY a.id DESC
                LIMIT 10
                """,
                (uid,),
            )
        ]
        return render_template("quiz.html", title="Quiz Generator", documents=documents, attempts=attempts)

    @app.post("/quiz/generate")
    def generate_quiz():
        uid = current_user_id()
        upload = request.files.get("pdf")
        if not upload or not upload.filename:
            flash("Please choose a PDF file.", "danger")
            return redirect(url_for("quiz_page"))
        if not pdf_service.allowed_file(upload.filename):
            flash("Only PDF files are allowed.", "danger")
            return redirect(url_for("quiz_page"))

        try:
            question_count = int(request.form.get("question_count", 5))
        except (TypeError, ValueError):
            question_count = 5
        question_count = max(3, min(15, question_count))
        difficulty = request.form.get("difficulty", "medium")
        if difficulty not in {"easy", "medium", "hard"}:
            difficulty = "medium"

        pdf_path = None
        committed = False
        try:
            original_name, stored_name, file_size, pdf_path = pdf_service.save_upload(
                upload, current_app.config["UPLOAD_FOLDER"]
            )
            extracted_text = pdf_service.extract_text(pdf_path)
            quiz_context = pdf_service.prepare_quiz_context(extracted_text)
            questions = ai_service.generate_quiz_questions(quiz_context, question_count, difficulty)

            db = get_db()
            try:
                pdf_id = _insert_id(
                    db,
                    """
                    INSERT INTO pdf_documents
                    (user_id, original_filename, stored_filename, file_size, extracted_text, text_length)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (uid, original_name, stored_name, file_size, extracted_text, len(extracted_text)),
                )

                attempt_id = _insert_id(
                    db,
                    """
                    INSERT INTO quiz_attempts (user_id, pdf_id, title, total_questions)
                    VALUES (?, ?, ?, ?)
                    """,
                    (uid, pdf_id, f"{Path(original_name).stem} Quiz", len(questions)),
                )

                for index, question in enumerate(questions, start=1):
                    db.execute(
                        _sql(
                            """
                            INSERT INTO quiz_questions
                            (attempt_id, question_number, question_text, options_json,
                             correct_answer, explanation, difficulty)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                            """
                        ),
                        (
                            attempt_id,
                            index,
                            question["question"],
                            json.dumps(question["options"]),
                            question["correct_answer"],
                            question["explanation"],
                            difficulty,
                        ),
                    )
                db.commit()
                committed = True
            finally:
                db.close()

            flash("Quiz generated successfully. Good luck!", "success")
            return redirect(url_for("quiz_attempt", attempt_id=attempt_id))
        except (ValueError, ai_service.AIServiceError) as exc:
            flash(str(exc), "danger")
        except Exception:
            current_app.logger.exception("Quiz generation failed")
            flash("Quiz generation failed. Please try again.", "danger")
        finally:
            if pdf_path and not committed and Path(pdf_path).exists():
                try:
                    Path(pdf_path).unlink()
                except OSError:
                    pass

        return redirect(url_for("quiz_page"))

    @app.get("/quiz/attempt/<int:attempt_id>")
    def quiz_attempt(attempt_id):
        uid = current_user_id()
        attempt = query_db(
            """
            SELECT a.*, p.original_filename, p.text_length
            FROM quiz_attempts a
            JOIN pdf_documents p ON p.id = a.pdf_id
            WHERE a.id = ? AND a.user_id = ?
            """,
            (attempt_id, uid),
            one=True,
        )
        if not attempt:
            abort(404)

        questions = [
            dict(row)
            for row in query_db("SELECT * FROM quiz_questions WHERE attempt_id = ? ORDER BY question_number", (attempt_id,))
        ]
        for question in questions:
            question["options"] = json.loads(question["options_json"])

        user_answers = {}
        if attempt["status"] == "completed":
            try:
                user_answers = {int(key): value for key, value in json.loads(attempt["user_answers_json"] or "{}").items()}
            except (TypeError, ValueError, json.JSONDecodeError):
                user_answers = {}

        return render_template(
            "quiz_attempt.html",
            title=attempt["title"],
            attempt=dict(attempt),
            questions=questions,
            user_answers=user_answers,
        )

    @app.post("/quiz/attempt/<int:attempt_id>/submit")
    def submit_quiz(attempt_id):
        uid = current_user_id()
        attempt = query_db("SELECT * FROM quiz_attempts WHERE id = ? AND user_id = ?", (attempt_id, uid), one=True)
        if not attempt:
            abort(404)
        if attempt["status"] == "completed":
            return redirect(url_for("quiz_attempt", attempt_id=attempt_id))

        questions = query_db("SELECT * FROM quiz_questions WHERE attempt_id = ? ORDER BY question_number", (attempt_id,))
        answers = {}
        correct_count = 0
        for question in questions:
            raw_answer = request.form.get(f"answer_{question['id']}", "")
            try:
                selected = int(raw_answer) if raw_answer != "" else None
            except ValueError:
                selected = None
            if selected is not None and 0 <= selected <= 3:
                answers[str(question["id"])] = selected
                if selected == question["correct_answer"]:
                    correct_count += 1

        total = len(questions)
        raw_percentage = (correct_count / total) * 100 if total else 0
        percentage = int(round(raw_percentage)) if raw_percentage == int(raw_percentage) else round(raw_percentage, 1)
        execute_db(
            """
            UPDATE quiz_attempts
            SET correct_count = ?, score_percentage = ?, user_answers_json = ?,
                status = 'completed', completed_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (correct_count, percentage, json.dumps(answers), datetime.now().isoformat(timespec="seconds"), attempt_id, uid),
        )
        flash(f"Quiz submitted! You scored {correct_count}/{total} ({percentage}%).", "success")
        return redirect(url_for("quiz_attempt", attempt_id=attempt_id))

    # ------------------------------- Progress ------------------------------

    @app.get("/progress")
    def progress_page():
        uid = current_user_id()
        today = date.today().isoformat()
        task_rows = query_db(
            """
            SELECT task_type,
                   SUM(CASE WHEN is_completed = 1 THEN 1 ELSE 0 END) AS completed,
                   COUNT(*) AS total
            FROM academic_tasks
            WHERE user_id = ?
            GROUP BY task_type
            """,
            (uid,),
        )
        task_type_stats = {row["task_type"]: dict(row) for row in task_rows}

        quiz_row = query_db(
            """
            SELECT COUNT(*) AS attempts,
                   AVG(score_percentage) AS average_score,
                   MAX(score_percentage) AS best_score,
                   SUM(correct_count) AS correct_answers,
                   SUM(total_questions) AS total_questions
            FROM quiz_attempts
            WHERE user_id = ? AND status = 'completed'
            """,
            (uid,),
            one=True,
        )

        session_row = query_db(
            """
            SELECT COUNT(*) AS total_sessions,
                   SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed_sessions,
                   COALESCE(SUM(CASE WHEN status = 'completed' THEN duration_minutes ELSE 0 END), 0) AS completed_minutes
            FROM study_sessions
            WHERE user_id = ?
            """,
            (uid,),
            one=True,
        )

        upcoming_exams = [
            serialise_task(row)
            for row in query_db(
                """
                SELECT t.*, s.name AS subject_name
                FROM academic_tasks t
                LEFT JOIN subjects s ON s.id = t.subject_id
                WHERE t.is_completed = 0 AND t.user_id = ? AND t.task_type IN ('midterm', 'final') AND t.due_date >= ?
                ORDER BY t.due_date ASC
                LIMIT 8
                """,
                (uid, today),
            )
        ]

        recent_quizzes = [
            dict(row)
            for row in query_db(
                """
                SELECT a.*, p.original_filename
                FROM quiz_attempts a
                JOIN pdf_documents p ON p.id = a.pdf_id
                WHERE a.status = 'completed' AND a.user_id = ?
                ORDER BY a.completed_at DESC
                LIMIT 8
                """,
                (uid,),
            )
        ]

        return render_template(
            "progress.html",
            title="Progress",
            task_type_stats=task_type_stats,
            quiz_stats=dict(quiz_row),
            session_stats=dict(session_row),
            upcoming_exams=upcoming_exams,
            recent_quizzes=recent_quizzes,
        )

    return app


# ------------------------------ Shared helpers -----------------------------


def scalar(query, args=()):
    row = query_db(query, args, one=True)
    if not row:
        return 0
    if isinstance(row, dict):
        return next(iter(row.values()))
    return row[0]


def current_user_id():
    return session.get("user_id")


def get_preferences(user_id):
    row = query_db("SELECT * FROM preferences WHERE user_id = ?", (user_id,), one=True)
    if row:
        return dict(row)
    execute_db("INSERT INTO preferences (user_id) VALUES (?)", (user_id,))
    return dict(query_db("SELECT * FROM preferences WHERE user_id = ?", (user_id,), one=True))


def save_preferences(form, user_id):
    student_name = clean_text(form.get("student_name"), 80) or "Student"
    try:
        study_hours = float(form.get("study_hours_per_day", 2))
    except (TypeError, ValueError):
        study_hours = 2.0
    study_hours = max(0.5, min(12.0, study_hours))

    try:
        session_duration = int(form.get("session_duration", 50))
    except (TypeError, ValueError):
        session_duration = 50
    session_duration = max(15, min(180, session_duration))

    try:
        break_duration = int(form.get("break_duration", 10))
    except (TypeError, ValueError):
        break_duration = 10
    break_duration = max(0, min(60, break_duration))

    preferred_days = ",".join(str(day) for day in range(7) if form.get(f"day_{day}")) or "0,1,2,3,4"
    additional = clean_text(form.get("additional_preferences"), 600)

    execute_db(
        """
        INSERT INTO preferences
        (user_id, student_name, study_hours_per_day, preferred_days, session_duration,
         break_duration, additional_preferences, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT (user_id) DO UPDATE SET
            student_name = excluded.student_name,
            study_hours_per_day = excluded.study_hours_per_day,
            preferred_days = excluded.preferred_days,
            session_duration = excluded.session_duration,
            break_duration = excluded.break_duration,
            additional_preferences = excluded.additional_preferences,
            updated_at = excluded.updated_at
        """,
        (
            user_id,
            student_name,
            study_hours,
            preferred_days,
            session_duration,
            break_duration,
            additional,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    return get_preferences(user_id)


def save_timetable_entry(entry_id):
    uid = current_user_id()
    subject_id = parse_int(request.form.get("subject_id"))
    day = parse_int(request.form.get("day_of_week"))
    start_time = clean_text(request.form.get("start_time"), 5)
    end_time = clean_text(request.form.get("end_time"), 5)
    location = clean_text(request.form.get("location"), 120)

    if not subject_id or query_db("SELECT id FROM subjects WHERE id = ? AND user_id = ?", (subject_id, uid), one=True) is None:
        flash("Please choose a valid subject.", "danger")
        return
    if day is None or not 0 <= day <= 6:
        flash("Please choose a valid day.", "danger")
        return
    if not valid_time(start_time) or not valid_time(end_time) or end_time <= start_time:
        flash("Please enter a valid start and end time.", "danger")
        return

    values = (uid, subject_id, day, start_time, end_time, location)
    try:
        if entry_id:
            execute_db(
                "UPDATE timetable_entries SET subject_id = ?, day_of_week = ?, start_time = ?, end_time = ?, location = ? WHERE id = ? AND user_id = ?",
                (subject_id, day, start_time, end_time, location, entry_id, uid),
            )
            flash("Timetable entry updated.", "success")
        else:
            execute_db(
                "INSERT INTO timetable_entries (user_id, subject_id, day_of_week, start_time, end_time, location) VALUES (?, ?, ?, ?, ?, ?)",
                values,
            )
            flash("Timetable entry added.", "success")
    except Exception as exc:
        if not _is_duplicate_error(exc):
            raise
        flash("That timetable slot already exists for this subject.", "warning")


def save_task(task_id):
    uid = current_user_id()
    title = clean_text(request.form.get("title"), 160)
    subject_id = parse_int(request.form.get("subject_id"))
    task_type = clean_text(request.form.get("task_type"), 20)
    due_date = clean_text(request.form.get("due_date"), 10)
    priority = clean_text(request.form.get("priority"), 20) or "medium"
    description = clean_text(request.form.get("description"), 1000)

    if not title:
        flash("Task title is required.", "danger")
        return
    if task_type not in TASK_TYPES:
        flash("Please choose a valid task type.", "danger")
        return
    if priority not in PRIORITIES:
        priority = "medium"
    if not valid_date(due_date):
        flash("Please enter a valid due date.", "danger")
        return
    if subject_id and query_db("SELECT id FROM subjects WHERE id = ? AND user_id = ?", (subject_id, uid), one=True) is None:
        subject_id = None

    values = (title, subject_id, task_type, description, due_date, priority)
    if task_id:
        execute_db(
            """
            UPDATE academic_tasks
            SET title = ?, subject_id = ?, task_type = ?, description = ?, due_date = ?, priority = ?
            WHERE id = ? AND user_id = ?
            """,
            (*values, task_id, uid),
        )
        flash("Task updated.", "success")
    else:
        execute_db(
            """
            INSERT INTO academic_tasks (user_id, title, subject_id, task_type, description, due_date, priority)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (uid, *values),
        )
        flash("Task added.", "success")


def serialise_task(row):
    data = dict(row)
    data["subject_name"] = data.get("subject_name") or "General"
    data["is_completed_bool"] = bool(data.get("is_completed"))
    try:
        data["days_left"] = (date.fromisoformat(data["due_date"]) - date.today()).days
    except (TypeError, ValueError):
        data["days_left"] = None
    data["is_overdue"] = data["days_left"] is not None and data["days_left"] < 0 and not data["is_completed_bool"]
    data["is_due_soon"] = data["days_left"] is not None and 0 <= data["days_left"] <= 3 and not data["is_completed_bool"]
    return data


def clean_text(value, max_length):
    return " ".join(str(value or "").split())[:max_length]


def _sql(query):
    if current_app.config.get("DATABASE_URL"):
        return query.replace("?", "%s")
    return query


def _insert_id(db, query, params):
    if current_app.config.get("DATABASE_URL"):
        cursor = db.execute(_sql(f"{query} RETURNING id"), tuple(params))
        row = cursor.fetchone()
        return row["id"] if row else None
    cursor = db.execute(query, tuple(params))
    return cursor.lastrowid


def _is_duplicate_error(exc):
    message = str(exc).lower()
    return isinstance(exc, sqlite3.IntegrityError) or "unique" in message or "duplicate" in message


def parse_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def valid_date(value):
    try:
        date.fromisoformat(value)
        return True
    except (TypeError, ValueError):
        return False


def valid_time(value):
    try:
        datetime.strptime(value, "%H:%M")
        return True
    except (TypeError, ValueError):
        return False


def _safe_next(value):
    if value and value.startswith("/") and not value.startswith("//"):
        return value
    return url_for("dashboard")


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
