# StudyBuddy Testing Checklist

Use this checklist before demonstrating the project.

## Startup

- [ ] `.venv` exists and dependencies are installed with `pip install -r requirements.txt`
- [ ] `.env` exists and contains a valid `GROQ_API_KEY`
- [ ] `GROQ_MODEL` is set to a supported Groq model
- [ ] App starts with `python app.py`
- [ ] `http://127.0.0.1:5000` opens the dashboard
- [ ] Restarting the app preserves subjects, tasks, timetable entries, schedules, chats, PDFs, and quiz results
- [ ] `/api/ai/status` reports `"ok": true` after `GROQ_API_KEY` is configured

## Core academic management

- [ ] Add a subject with name, optional code, and colour
- [ ] Edit and delete a subject
- [ ] Add a timetable entry and confirm it appears in the correct weekday column
- [ ] Edit and delete a timetable entry
- [ ] Add assignment, quiz, midterm, and final tasks
- [ ] Edit, delete, and mark tasks complete
- [ ] Confirm overdue and due-soon badges appear correctly

## Dashboard and progress

- [ ] Dashboard welcome message uses the planner preference name
- [ ] Upcoming deadlines come from the database
- [ ] Today’s study sessions appear after generating a plan
- [ ] Task and session progress bars update after changes
- [ ] Progress page shows task-by-type completion, quiz averages, best score, and study minutes

## AI study planner

- [ ] Preferences can be saved without generating a schedule
- [ ] Generate a weekly plan and confirm sessions are saved
- [ ] Schedule avoids university class times
- [ ] Schedule only appears on preferred study days
- [ ] High-priority/nearer deadlines receive more relevant sessions
- [ ] Regenerating replaces future generated sessions without deleting completed history
- [ ] Mark a session completed and skipped from the planner
- [ ] If Groq is unavailable, the local fallback still produces a valid schedule

## AI chatbot

- [ ] Send a message with Enter and with the Send button
- [ ] Loading indicator appears while waiting for Groq
- [ ] Assistant replies appear as separate messages
- [ ] Follow-up questions remember recent conversation context
- [ ] “New chat” clears the conversation
- [ ] Invalid/missing API key shows a readable error, not a traceback

## PDF quiz generator

- [ ] Non-PDF files are rejected
- [ ] Oversized files are rejected politely
- [ ] A text-based PDF uploads successfully
- [ ] A scanned/image-only PDF shows a clear extraction error
- [ ] Quiz generation asks for question count and difficulty
- [ ] Generated questions are based on the uploaded PDF content
- [ ] Quiz interface allows previous/next navigation
- [ ] Submit quiz and confirm score is calculated
- [ ] Results show correct/incorrect answers and explanations
- [ ] Quiz appears on the Quiz Generator page and Progress page

## UI and responsiveness

- [ ] Navigation works on desktop and mobile widths
- [ ] Cards, buttons, badges, and forms are readable in dark mode
- [ ] No console errors appear during normal use
- [ ] Long task titles and filenames do not break the layout
