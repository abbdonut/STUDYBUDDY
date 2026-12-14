# StudyBuddy User Guide

This guide explains how to use each implemented feature.

## Dashboard

The dashboard is the first page after opening StudyBuddy.

It shows:

- A personalised welcome using the name saved in planner preferences.
- The current date.
- Total subjects, pending tasks, upcoming exams, and average quiz score.
- Upcoming deadlines.
- Today’s scheduled study sessions.
- Academic progress bars.
- Recent quiz results.
- Quick actions for the AI Tutor, Planner, and Quiz Generator.

Use the dashboard as a daily summary before deciding what to study next.

## Subjects

Open **Subjects** from the sidebar/menu.

### Add a subject

1. Click **Add subject**.
2. Enter the subject name.
3. Optionally enter a course code.
4. Choose a colour.
5. Click **Save subject**.

### Edit a subject

Click the edit button on a subject card, change the fields, and save.

### Delete a subject

Click delete and confirm. Timetable entries for that subject are removed, while academic tasks remain but lose the subject link.

## University Timetable

Open **Timetable**.

Each entry represents one weekly university class and contains:

- Subject
- Day of week
- Start time
- End time
- Optional location

Add classes with **Add class**. Edit or delete entries from the weekly cards.

The AI planner uses these entries to avoid scheduling study sessions during lectures.

## Assignments and examinations

Open **Tasks**.

You can add:

- Assignments
- Quizzes
- Midterms
- Final examinations

Each task includes:

- Title
- Optional subject
- Type
- Optional description
- Due date
- Priority: low, medium, or high

Use the check button to mark a task complete. Overdue and due-soon tasks are highlighted. Completed tasks remain visible for record keeping.

## AI Study Planner

Open **AI Planner**.

### Set preferences

Configure:

- Student name
- Study hours per day
- Preferred study days
- Session duration
- Break duration
- Additional preferences

Click **Save preferences** to store settings without generating a schedule, or **Generate weekly plan** to create sessions.

### What the planner does

The planner:

- Reads your subjects, pending tasks, priorities, due dates, timetable, and manual sessions.
- Builds study blocks only on preferred days.
- Avoids university class times and manual sessions.
- Prioritises nearer deadlines and higher-priority work.
- Uses Groq for allocation when configured.
- Falls back to a deterministic local scheduler if Groq is unavailable.

Generated sessions appear grouped by date. Mark sessions as completed or skipped when appropriate. Regenerating replaces future generated sessions but keeps completed history.

## AI Tutor chatbot

Open **AI Tutor**.

Ask questions such as:

- “Explain normalisation in databases.”
- “Summarise this topic for my midterm.”
- “Give me a revision plan for tomorrow.”
- “Explain this concept step by step.”

The chatbot:

- Sends messages with Enter or the Send button.
- Shows a typing indicator while Groq responds.
- Keeps recent conversation context.
- Can be cleared with **New chat**.

Groq must be configured for this feature.

## PDF upload and quiz generation

Open **Quiz Generator**.

### Upload a PDF

1. Choose a PDF file.
2. Select the number of questions.
3. Select difficulty: Easy, Medium, or Hard.
4. Click **Extract text & generate quiz**.

StudyBuddy will:

- Validate that the file is a PDF.
- Check the upload size.
- Extract text using `pypdf`.
- Sample long documents into chunks.
- Ask Groq to create MCQs based on the document.
- Store the PDF metadata, questions, and quiz attempt in SQLite.

If the PDF is scanned/image-only or encrypted, text extraction may fail with a clear message.

## Attempting a quiz

After generation, you are taken to the quiz page.

- Use **Previous** and **Next** to move between questions.
- Select one answer per question.
- Submit when finished.
- Unanswered questions are treated as incorrect.

## Quiz results

After submission, the results page shows:

- Percentage score.
- Number of correct answers.
- Performance feedback.
- Every question with your selected answer, the correct answer, and the explanation.

Completed quizzes appear on the Quiz Generator page and in Progress.

## Progress tracking

Open **Progress**.

The page shows:

- Assignments, quizzes, midterms, and finals completed versus total.
- Completed study sessions and total study minutes.
- Quiz attempts, average score, best score, and correct-answer totals.
- Upcoming midterms and finals.
- Recent quiz results.

All statistics are calculated from stored database records.

## Signing in

StudyBuddy now requires an account. Open the app, click **Log in** (or **Create account** on the login page). Your subjects, timetable, tasks, planner sessions, chat history, PDFs and quiz attempts are private to your account. Use the **Log out** button in the top menu when finished.
