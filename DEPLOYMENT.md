# StudyBuddy Deployment Guide (Render)

This guide deploys StudyBuddy to [Render](https://render.com) as a public website. StudyBuddy now requires each visitor to create an account, and every student's subjects, timetable, tasks, planner sessions, chat history, uploaded PDFs and quiz attempts are private to that account.

> **Cost note:** Render's **free** web service spins down after ~15 minutes of inactivity (cold starts of ~30–60s) and has an **ephemeral filesystem** — files written to local disk are lost on restart/redeploy. The app stores PDFs as extracted text in the database, so quiz generation still works, but uploaded file binaries are not retained on free tier. Render's **free PostgreSQL** expires after **30 days** and is deleted unless you upgrade or recreate it. For a permanent free deployment you can keep recreating the DB or move to a paid plan later. No paid service is required to deploy.

---

## 1. What you need before starting

- A GitHub account with the `StudyBuddy` repository pushed (`github.com/abbdonut/StudyBuddy`).
- Your **Groq API key** (starts with `gsk_`). Get one at https://console.groq.com/keys — keep it secret.
- A Render account: https://render.com/ → **Sign up** (free; you can sign in with GitHub).

## 2. Push the latest code to GitHub

The auth/Postgres changes must be on GitHub before Render can deploy them. In your project folder:

```bash
cd /Users/abbdookie/Downloads/StudyBuddyICT
git status --short          # review changes
git add .
git commit -m "Add multi-user auth, Postgres support, and production config"
git push
```

> If `git push` asks for a password, use a [Personal Access Token](https://github.com/settings/tokens) with `repo` scope as the password, or install `gh` and run `gh auth login`.

## 3. Create the Render Web Service

1. In Render, click **New +** → **Web Service**.
2. Connect your GitHub account if prompted, then select the **`abbdonut/StudyBuddy`** repository.
3. Configure the service:

| Setting | Value |
|---|---|
| **Name** | `studybuddy` (or any name — this becomes part of your URL) |
| **Region** | Closest to you (e.g. `Oregon` / `Frankfurt`) |
| **Branch** | `main` |
| **Runtime** | `Python 3` |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `gunicorn app:app` |

4. Click **Create Web Service**. Render will build and deploy automatically (first build takes a few minutes).

> Render automatically provides the `PORT` environment variable. `gunicorn app:app` binds to `0.0.0.0:$PORT` via the default Gunicorn behavior used in `app.py`'s production path — no extra flags needed. If you prefer explicit binding, use `gunicorn app:app --bind 0.0.0.0:$PORT` as the start command instead.

## 4. Add environment variables

In your Render service → **Environment** → **Add Environment Variable**, add:

| Key | Value | Notes |
|---|---|---|
| `GROQ_API_KEY` | your `gsk_...` key | Required for chatbot/planner/quiz AI |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Optional — this is the default |
| `SECRET_KEY` | a long random string | Required — generate one: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `DATABASE_URL` | *(set automatically in step 5)* | Render injects this when you link a Postgres DB |

> `SECRET_KEY` signs session cookies. If it changes, all users are logged out. Never commit it.

## 5. Create the PostgreSQL database (free tier)

1. In Render dashboard → **New +** → **PostgreSQL**.
2. Name: `studybuddy-db`, region same as web service, plan **Free**.
3. Click **Create Database**.
4. Open the database → **Connections** → copy the **Internal Database URL** (starts with `postgresql://`).
5. Back in your **Web Service** → **Environment**, add `DATABASE_URL` = that URL. Render may also auto-inject it if you use **"Connect"** on the DB page — either works.
6. **Redeploy** the web service (Manual Deploy → Deploy latest commit) so it picks up `DATABASE_URL`.

On first boot the app runs `database/schema_postgres.sql` automatically and creates the schema. No manual SQL needed.

> Free Postgres expires after 30 days. When it does, Render emails you; you can upgrade to a paid instance or create a new free DB and update `DATABASE_URL`. Your app data will need re-entry unless you export/import.

## 6. Verify the deployment

After deploy finishes (Render shows **Live**):

1. Open `https://YOUR-SERVICE.onrender.com` — you should be redirected to `/login`.
2. Click **Create account**, sign up, and you land on the dashboard.
3. Check `https://YOUR-SERVICE.onrender.com/health` returns `{"status":"ok"}`.
4. Test each feature: subjects, timetable, tasks, planner (needs Groq), chatbot, PDF quiz, progress.

The first request after idle may take ~30–60s while the free instance wakes up — this is normal.

## 7. Updating the site after code changes

1. Make changes locally, commit, and `git push` to GitHub.
2. In Render → your service → **Manual Deploy** → **Deploy latest commit** (or enable **Auto-Deploy** in Settings so every push to `main` redeploys automatically).
3. Wait for the deploy to go **Live**, then hard-refresh the site.

## 8. Local development (unchanged)

```bash
cd /Users/abbdookie/Downloads/StudyBuddyICT
source .venv/bin/activate   # or use .venv/bin/python directly
python app.py               # http://127.0.0.1:5000
```

- Local default DB is SQLite at `database/studybuddy.db`.
- First local run creates an admin account: username `admin`, password `change-me` — **log in and change it immediately** (there is no password-change UI yet; update the `users` table or recreate the DB if needed on local only).
- To use Postgres locally, set `DATABASE_URL=postgresql://...` in `.env`.

## 9. Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| Site shows "Application failed to respond" | Check Render **Logs** tab. Usually missing env var (`GROQ_API_KEY`, `SECRET_KEY`) or DB not reachable. |
| Login works but AI features error | `GROQ_API_KEY` missing/invalid, or Groq rate limit (free tier ~8k tokens/min). Wait a minute and retry. |
| `DATABASE_URL` errors on boot | Postgres DB not created or URL copied wrong. Use the **Internal** URL, not the external one. |
| Data "disappears" after redeploy | Expected on free tier if you didn't set `DATABASE_URL` (SQLite is ephemeral). Set up Postgres per step 5. |
| Cold start slowness | Free tier spins down after 15 min idle. First load takes ~30–60s. Upgrade to a paid instance to keep it always-on. |

## 10. Security checklist

- `SECRET_KEY` is set to a strong random value in Render env vars.
- `GROQ_API_KEY` is only in Render env vars / local `.env` — never in code or GitHub.
- `.env` is gitignored; `.env.example` has placeholders only.
- Passwords are stored as salted SHA-256 hashes; sessions use secure cookies on HTTPS.
- Every DB query is scoped to the logged-in `user_id`; quiz attempts and PDFs are owner-checked.
