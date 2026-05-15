import json

from app.db import get_db


class AuditService:
    @staticmethod
    def log(action, target_type, target_id=None, actor_user_id=None, details=None, ip_address=None):
        db = get_db()
        db.execute(
            """
            INSERT INTO audit_logs (
                actor_user_id,
                action,
                target_type,
                target_id,
                details,
                ip_address
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                actor_user_id,
                action,
                target_type,
                target_id,
                json.dumps(details or {}, ensure_ascii=True),
                ip_address,
            ),
        )
