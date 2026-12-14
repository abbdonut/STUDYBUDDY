# Installation Guide

This guide explains how to install and run StudyBuddy on a clean machine.

## Prerequisites

- Python 3.10 or newer
- `pip`
- Git
- A Groq API key for AI features
- macOS, Linux, or Windows

Check Python and pip:

```bash
python3 --version
python3 -m pip --version
```

On Windows, `python` may be used instead of `python3`.

## Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/StudyBuddy.git
cd StudyBuddy
```

Replace `YOUR_USERNAME` with your GitHub username and `StudyBuddy` with the repository name you created.

## Create a virtual environment

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

## Install dependencies

```bash
pip install -r requirements.txt
```

This installs Flask, python-dotenv, the Groq SDK, and pypdf.

## Configure environment variables

Copy the example environment file:

macOS/Linux:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
copy .env.example .env
```

Edit `.env`:

```env
SECRET_KEY=change-this-to-a-long-random-string
GROQ_API_KEY=your-groq-api-key
GROQ_MODEL=openai/gpt-oss-120b
MAX_UPLOAD_MB=10
```

- `GROQ_API_KEY` is required for chatbot, quiz generation, and Groq-assisted planner allocation.
- `GROQ_MODEL` can be changed to another supported Groq model.
- `SECRET_KEY` should be changed for any non-local deployment.
- Do not commit `.env`.

## Database setup

No manual database setup is required. When the Flask app starts, `database/db.py` creates `database/studybuddy.db` and applies `database/schema.sql` automatically.

To use a different database location, set `DATABASE_PATH` in `.env`.

## Run the application

With the virtual environment activated:

```bash
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

Alternative Flask command:

```bash
flask --app app run
```

## Test the Groq connection

After configuring `.env`, restart the app and run:

```bash
curl http://127.0.0.1:5000/api/ai/status
```

A working response looks like:

```json
{"configured": true, "ok": true, "model": "openai/gpt-oss-120b", "reply": "StudyBuddy OK"}
```

## Troubleshooting

### `python3: command not found`

Install Python from <https://www.python.org/downloads/> and ensure it is added to PATH. On macOS, you can also use the Python installed by Xcode command line tools if available.

### `pip: command not found`

Use:

```bash
python3 -m pip --version
python3 -m pip install -r requirements.txt
```

### Virtual environment activation fails on Windows

Try:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.venv\Scripts\Activate.ps1
```

### Port 5000 is already in use

Stop the other Flask process or run on another port:

```bash
python -c "from app import app; app.run(port=5001)"
```

### “Groq is not configured yet”

Create `.env` from `.env.example` and add a valid `GROQ_API_KEY`, then restart the app.

### “The configured Groq model is unavailable”

Check `GROQ_MODEL` in `.env` and use a currently supported Groq model.

### PDF says no readable text was found

The PDF is probably scanned/image-only or encrypted. Use a text-based PDF or OCR the document first.

### Quiz request too large

Use fewer questions or a shorter PDF. StudyBuddy samples long documents, but very large requests can still hit Groq rate limits.

## Accounts and database options (added for deployment)

- The app now requires login. On first startup an admin account is created: username `admin`, password `change-me`. Log in at `/login` and create additional accounts via `/signup`.
- Optional PostgreSQL: set `DATABASE_URL=postgresql://user:password@host:5432/dbname` in `.env` to use Postgres instead of SQLite. The schema is applied automatically on first boot.
