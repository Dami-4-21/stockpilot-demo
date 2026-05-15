import os
from datetime import timedelta
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"


class Config:
    ENV = os.getenv("FLASK_ENV", "development")
    SECRET_KEY = os.getenv("SECRET_KEY") or (
        "dev-inventory-secret-change-me" if ENV != "production" else None
    )
    DATABASE_PATH = os.getenv(
        "DATABASE_PATH",
        str(INSTANCE_DIR / "inventory.sqlite3"),
    )

    SESSION_COOKIE_NAME = "inventory_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    PERMANENT_SESSION_LIFETIME = timedelta(
        minutes=int(os.getenv("SESSION_TIMEOUT_MINUTES", "480"))
    )

    INITIAL_ADMIN_EMAIL = os.getenv("INITIAL_ADMIN_EMAIL", "").strip().lower()
    INITIAL_ADMIN_PASSWORD = os.getenv("INITIAL_ADMIN_PASSWORD", "")
    INITIAL_ADMIN_NAME = os.getenv("INITIAL_ADMIN_NAME", "Admin")

    LOGIN_RATE_LIMIT_WINDOW_MINUTES = int(
        os.getenv("LOGIN_RATE_LIMIT_WINDOW_MINUTES", "15")
    )
    LOGIN_RATE_LIMIT_ATTEMPTS = int(
        os.getenv("LOGIN_RATE_LIMIT_ATTEMPTS", "5")
    )

    DEFAULT_COMPANY_NAME = os.getenv("DEFAULT_COMPANY_NAME", "Gestion des Stock")
