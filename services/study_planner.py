import json
from datetime import date, datetime, timedelta

from services import ai_service


WINDOW_START_MIN = 9 * 60
WINDOW_END_MIN = 21 * 60
MAX_SESSIONS_PER_DAY = 8
PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}
TYPE_RANK = {"final": 0, "midterm": 1, "quiz": 2, "assignment": 3}


def build_weekly_plan(subjects, tasks, timetable_entries, manual_sessions, preferences, start_date=None):
    """Build a validated weekly plan and return schedule metadata plus session rows."""
    start_date = start_date or date.today()
    preferences = _normalise_preferences(preferences)
    if not subjects and not tasks:
        return None, "Add at least one subject or academic task before generating a study plan."
    slots = _build_available_slots(
        preferences,
        timetable_entries,
        manual_sessions,
        start_date,
    )

    if not slots:
        return None, "No study time is available with the current preferences and timetable."

    ai_result = _try_ai_assignment(slots, subjects, tasks, preferences)
    if ai_result:
        assignments, summary, method = ai_result
    else:
        assignments, summary = _assign_sessions_locally(slots, subjects, tasks)
        method = "local-scheduler"

    sessions = []
    for slot, assignment in zip(slots, assignments):
        sessions.append(
            {
                "subject_id": assignment.get("subject_id"),
                "subject_name": assignment.get("subject_name", "General"),
                "title": assignment["title"],
                "session_date": slot["date"],
                "start_time": slot["start_time"],
                "end_time": slot["end_time"],
                "duration_minutes": slot["duration_minutes"],
                "status": "planned",
                "source": "generated",
                "reason": assignment.get("reason", ""),
            }
        )

    metadata = {
        "method": method,
        "summary": summary,
        "sessions": sessions,
        "preferences": preferences,
    }
    return metadata, None


def _normalise_preferences(preferences):
    data = dict(preferences or {})
    try:
        study_hours = float(data.get("study_hours_per_day", 2))
    except (TypeError, ValueError):
        study_hours = 2.0
    try:
        session_duration = int(data.get("session_duration", 50))
    except (TypeError, ValueError):
        session_duration = 50
    try:
        break_duration = int(data.get("break_duration", 10))
    except (TypeError, ValueError):
        break_duration = 10

    days = set()
    for value in str(data.get("preferred_days", "0,1,2,3,4")).split(","):
        value = value.strip()
        if value.isdigit() and 0 <= int(value) <= 6:
            days.add(int(value))
    if not days:
        days = set(range(7))

    return {
        "student_name": str(data.get("student_name", "Student")).strip() or "Student",
        "study_hours_per_day": max(0.5, min(12.0, study_hours)),
        "preferred_days": sorted(days),
        "session_duration": max(15, min(180, session_duration)),
        "break_duration": max(0, min(60, break_duration)),
        "additional_preferences": str(data.get("additional_preferences", "")).strip(),
    }


def _build_available_slots(preferences, timetable_entries, manual_sessions, start_date):
    slots = []
    session_duration = preferences["session_duration"]
    break_duration = preferences["break_duration"]
    available_minutes = int(preferences["study_hours_per_day"] * 60)

    sessions_by_date = {}
    for session in manual_sessions:
        sessions_by_date.setdefault(session["session_date"], []).append(session)

    for offset in range(7):
        current = start_date + timedelta(days=offset)
        date_key = current.isoformat()
        if current.weekday() not in preferences["preferred_days"]:
            continue

        session_count = _max_sessions_that_fit(available_minutes, session_duration, break_duration)
        if session_count <= 0:
            continue

        busy = _busy_intervals(current, timetable_entries, sessions_by_date.get(date_key, []))
        block_size = (WINDOW_END_MIN - WINDOW_START_MIN) / session_count

        for index in range(session_count):
            desired_start = WINDOW_START_MIN + int(index * block_size)
            found = _find_free_interval(desired_start, session_duration, busy)
            if not found:
                continue
            start_min, end_min = found
            busy.append((start_min, end_min))
            busy.sort()
            slots.append(
                {
                    "slot_id": len(slots) + 1,
                    "date": date_key,
                    "weekday": current.strftime("%A"),
                    "start_time": _minutes_to_hhmm(start_min),
                    "end_time": _minutes_to_hhmm(end_min),
                    "duration_minutes": session_duration,
                }
            )
    return slots


def _max_sessions_that_fit(available_minutes, session_duration, break_duration):
    count = 0
    used = 0
    while count < MAX_SESSIONS_PER_DAY:
        needed = session_duration if count == 0 else session_duration + break_duration
        if used + needed > available_minutes:
            break
        used += needed
        count += 1
    return count


def _busy_intervals(current_date, timetable_entries, existing_sessions):
    intervals = []
    weekday = current_date.weekday()
    for entry in timetable_entries:
        if int(entry["day_of_week"]) == weekday:
            intervals.append((_time_to_minutes(entry["start_time"]), _time_to_minutes(entry["end_time"])))

    for session in existing_sessions:
        intervals.append((_time_to_minutes(session["start_time"]), _time_to_minutes(session["end_time"])))

    return sorted(interval for interval in intervals if interval[1] > interval[0])


def _find_free_interval(desired_start, duration, busy_intervals):
    latest_start = WINDOW_END_MIN - duration
    for offset in range(0, 121, 15):
        start = desired_start + offset
        if start > latest_start:
            break
        end = start + duration
        if all(end <= busy_start or start >= busy_end for busy_start, busy_end in busy_intervals):
            return start, end
    return None


def _try_ai_assignment(slots, subjects, tasks, preferences):
    if not subjects and not tasks:
        return None

    subject_names = {subject["name"].strip().lower(): subject for subject in subjects}
    payload = {
        "preferences": preferences,
        "subjects": [
            {"id": subject["id"], "name": subject["name"], "code": subject["code"]}
            for subject in subjects
        ],
        "upcoming_tasks": [_task_payload(task, subject_names) for task in tasks[:40]],
        "study_slots": slots,
    }

    prompt = f"""
You are StudyBuddy's academic scheduling engine.

Assign every provided study slot to the most useful academic focus. Use the student's subjects,
upcoming deadlines, priorities, and weekly timetable constraints.

Return JSON only in this exact shape:
{{
  "summary": "One concise paragraph explaining the weekly strategy",
  "assignments": [
    {{
      "slot_id": 1,
      "subject": "Exact subject name",
      "task_title": "Exact upcoming task title, or a short revision topic",
      "reason": "Short reason for this allocation"
    }}
  ]
}}

Rules:
- Return one assignment for every slot_id.
- Use an exact subject name from the subjects list whenever possible.
- Prioritise tasks due sooner and higher-priority tasks.
- Distribute work across subjects instead of repeating one subject every slot.
- task_title should reference an actual upcoming task when one is relevant.
- Keep every reason under 24 words.
- Do not invent subjects, tasks, dates, or times.

Data:
{json.dumps(payload, indent=2)}
"""

    try:
        data = ai_service.generate_json(prompt, max_tokens=5000)
    except ai_service.AIServiceError:
        return None

    raw_assignments = data.get("assignments") if isinstance(data, dict) else None
    if not isinstance(raw_assignments, list):
        return None

    by_slot = {}
    for item in raw_assignments:
        if not isinstance(item, dict):
            continue
        try:
            slot_id = int(item.get("slot_id"))
        except (TypeError, ValueError):
            continue
        by_slot[slot_id] = item

    assignments = []
    valid_count = 0
    for slot in slots:
        item = by_slot.get(slot["slot_id"], {})
        subject = _match_subject(str(item.get("subject", "")), subject_names)
        task_title = str(item.get("task_title", "")).strip()[:140]
        reason = str(item.get("reason", "")).strip()[:220]

        if subject:
            valid_count += 1
            assignment = {
                "subject_id": subject["id"],
                "subject_name": subject["name"],
                "title": f"Study {subject['name']}: {task_title}" if task_title else f"Revise {subject['name']}",
                "reason": reason or "Allocated by AI study planner.",
            }
        else:
            fallback = _fallback_for_slot(slot, subjects, tasks)
            assignment = fallback
        assignments.append(assignment)

    if valid_count < max(1, len(slots) // 2):
        return None

    summary = str(data.get("summary", "")).strip()[:800] or "AI-generated weekly study plan."
    return assignments, summary, "groq-ai"


def _assign_sessions_locally(slots, subjects, tasks):
    subjects_by_id = {subject["id"]: subject for subject in subjects}
    subjects_by_name = {subject["name"].strip().lower(): subject for subject in subjects}
    focus_items = [
        _normalise_focus(
            task,
            subjects_by_id.get(task.get("subject_id"))
            or subjects_by_name.get(str(task.get("subject_name") or "").strip().lower()),
        )
        for task in tasks
    ]
    if not focus_items and subjects:
        focus_items = [
            {
                "id": f"subject-{subject['id']}",
                "subject_id": subject["id"],
                "subject_name": subject["name"],
                "title": f"Revise {subject['name']}",
                "reason": "Regular subject revision.",
            }
            for subject in subjects
        ]

    counts = {}
    assignments = []
    for slot in slots:
        if focus_items:
            item = min(
                focus_items,
                key=lambda focus: (_urgency_score(focus) + counts.get(focus["id"], 0) * 14),
            )
            counts[item["id"]] = counts.get(item["id"], 0) + 1
            assignments.append(
                {
                    "subject_id": item.get("subject_id"),
                    "subject_name": item.get("subject_name", "General"),
                    "title": f"Study {item['subject_name']}: {item['title']}"
                    if item.get("subject_name") != "General"
                    else f"Study: {item['title']}",
                    "reason": item.get("reason", "Allocated by local study scheduler."),
                }
            )
        else:
            assignments.append(
                {
                    "subject_id": None,
                    "subject_name": "General",
                    "title": "Academic review session",
                    "reason": "No subjects or tasks are available yet.",
                }
            )

    return assignments, "Local fallback schedule generated because Groq was unavailable or returned unusable data."


def _fallback_for_slot(slot, subjects, tasks):
    fallback_assignments, _ = _assign_sessions_locally([slot], subjects, tasks)
    return fallback_assignments[0]


def _task_payload(task, subject_names):
    subject = subject_names.get(str(task["subject_name"] or "").strip().lower())
    return {
        "id": task["id"],
        "title": task["title"],
        "subject": task["subject_name"] or "General",
        "subject_id": subject["id"] if subject else task.get("subject_id"),
        "task_type": task["task_type"],
        "due_date": task["due_date"],
        "priority": task["priority"],
        "description": str(task["description"] or "")[:220],
    }


def _normalise_focus(task, subject):
    subject_name = subject["name"] if subject else "General"
    due_date = task["due_date"]
    priority = task["priority"]
    days = _days_until(due_date)
    if days is not None and days >= 0:
        reason = f"{task['task_type'].title()} due {due_date} in {days} day{'s' if days != 1 else ''}."
    else:
        reason = f"{task['task_type'].title()} due {due_date}."
    return {
        "id": f"task-{task['id']}",
        "subject_id": task.get("subject_id"),
        "subject_name": subject_name,
        "title": task["title"],
        "reason": reason,
        "due_date": due_date,
        "priority": priority,
        "task_type": task["task_type"],
    }


def _urgency_score(focus):
    days = _days_until(focus.get("due_date"))
    due_score = (days * 10) if days is not None else 180
    return due_score + PRIORITY_RANK.get(focus.get("priority"), 1) * 8 + TYPE_RANK.get(focus.get("task_type"), 3) * 3


def _match_subject(name, subject_names):
    return subject_names.get(name.strip().lower())


def _days_until(date_string):
    try:
        return (datetime.strptime(date_string, "%Y-%m-%d").date() - date.today()).days
    except (TypeError, ValueError):
        return None


def _time_to_minutes(value):
    try:
        hour, minute = str(value).split(":")[:2]
        return int(hour) * 60 + int(minute)
    except (TypeError, ValueError):
        return 0


def _minutes_to_hhmm(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"
