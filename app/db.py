import sqlite3
from pathlib import Path

from flask import current_app, g


def get_db():
    if "db" not in g:
        database_path = Path(current_app.config["DATABASE_PATH"])
        database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        g.db = connection
    return g.db


def close_db():
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_app(_app):
    return None


def initialize_database():
    db = get_db()
    schema_path = Path(current_app.root_path).parent / "schema_sqlite.sql"
    db.executescript(schema_path.read_text(encoding="utf-8"))
    db.commit()

    company_name = current_app.config["DEFAULT_COMPANY_NAME"]
    db.execute(
        """
        INSERT OR IGNORE INTO app_settings (key, value, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
        """,
        ("company_name", company_name),
    )
    existing_categories = db.execute(
        "SELECT COUNT(*) AS total FROM categories"
    ).fetchone()["total"]
    if existing_categories == 0:
        db.executemany(
            "INSERT INTO categories (name, is_active) VALUES (?, 1)",
            [("Office Supplies",), ("IT Equipment",), ("Maintenance",)],
        )
    db.commit()

    from app.services.auth_service import AuthService

    AuthService.ensure_initial_admin()
