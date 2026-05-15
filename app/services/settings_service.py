from flask import current_app

from app.db import get_db


class SettingsService:
    @staticmethod
    def get_settings():
        db = get_db()
        rows = db.execute(
            "SELECT key, value FROM app_settings ORDER BY key"
        ).fetchall()
        data = {row["key"]: row["value"] for row in rows}
        data["session_timeout_minutes"] = str(
            int(current_app.config["PERMANENT_SESSION_LIFETIME"].total_seconds() // 60)
        )
        return data

    @staticmethod
    def update_settings(company_name, actor_user_id):
        db = get_db()
        db.execute(
            """
            INSERT INTO app_settings (key, value, updated_by, updated_at)
            VALUES ('company_name', ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(key)
            DO UPDATE SET value = excluded.value, updated_by = excluded.updated_by, updated_at = CURRENT_TIMESTAMP
            """,
            (company_name, actor_user_id),
        )
        db.commit()
