# Contributing to StudyBuddy

Thanks for contributing. StudyBuddy is a semester ICT project, so contributions should keep the codebase simple, readable, and easy to demonstrate.

## Repository setup

```bash
git clone https://github.com/YOUR_USERNAME/StudyBuddy.git
cd StudyBuddy
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

On Windows, use:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

## Development workflow

1. Create a branch from `main`:

```bash
git checkout -b feature/your-change
```

2. Make focused changes.
3. Test the affected pages/features locally.
4. Commit with a clear message.
5. Push the branch and open a pull request.

## Coding conventions

- Keep backend logic in `app.py` routes and `services/` modules.
- Keep database access parameterised through `database/db.py` helpers.
- Do not put secrets in Python, HTML, JavaScript, templates, or committed files.
- Keep the frontend server-rendered unless a feature truly needs client-side state.
- Reuse Bootstrap classes and the existing dark theme in `static/css/style.css`.
- Prefer small, readable functions over clever abstractions.
- Add or update documentation when behaviour changes.
- Do not commit `database/studybuddy.db`, `.env`, or files under `uploads/`.

## Testing expectations

Before submitting a pull request:

- Run `python -m py_compile app.py config.py database/db.py services/*.py`.
- Start the app and verify affected routes return `200`.
- Test CRUD or AI paths affected by the change.
- If Groq behaviour changes, verify `/api/ai/status` or the relevant AI page.
- Update `docs/TESTING.md` or `TESTING_CHECKLIST.md` if the verified behaviour changes.

## Pull request guidelines

- Describe what changed and why.
- Include screenshots for UI changes.
- Mention any new environment variables or dependencies.
- Do not include personal data, API keys, uploaded PDFs, or database files.
- Keep PRs focused; avoid unrelated formatting churn.

## Reporting bugs

When reporting a bug, include:

- Steps to reproduce
- Expected and actual behaviour
- Browser/OS if UI-related
- Relevant page URL
- Error message shown in the UI, but never include API keys or private file contents
