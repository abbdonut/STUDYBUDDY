import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or (
        os.urandom(32).hex() if os.getenv("RENDER") else "studybuddy-dev-secret-change-me"
    )

    DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
    DATABASE_PATH = os.getenv(
        "DATABASE_PATH", str(BASE_DIR / "database" / "studybuddy.db")
    )
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "uploads"))

    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
    GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()

    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "10")) * 1024 * 1024
    ALLOWED_EXTENSIONS = {"pdf"}

    # Bootstrap credentials are only used to claim pre-auth local data on first run.
    BOOTSTRAP_ADMIN_USERNAME = os.getenv("BOOTSTRAP_ADMIN_USERNAME", "admin").strip() or "admin"
    BOOTSTRAP_ADMIN_PASSWORD = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "change-me").strip() or "change-me"

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    _secure_default = os.getenv("RENDER", "").strip().lower() in {"1", "true", "yes"}
    SESSION_COOKIE_SECURE = os.getenv(
        "SESSION_COOKIE_SECURE", "true" if _secure_default else ""
    ).strip().lower() in {"1", "true", "yes"}
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
