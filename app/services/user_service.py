from app import bcrypt
from app.db import get_db
from app.exceptions import AppError


class UserService:
    ALLOWED_ROLES = {"Admin", "Manager", "Employee"}

    @staticmethod
    def list_users(include_inactive=True):
        db = get_db()
        conditions = ""
        params = []
        if not include_inactive:
            conditions = "WHERE is_active = 1"
        rows = db.execute(
            f"""
            SELECT id, full_name, email, role, is_active, last_login_at, created_at, updated_at
            FROM users
            {conditions}
            ORDER BY full_name
            """,
            params,
        ).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def create_user(full_name, email, password, role, actor_user_id):
        if role not in UserService.ALLOWED_ROLES:
            raise AppError("Invalid role selected.", 400)
        if len(password) < 8:
            raise AppError("Password must contain at least 8 characters.", 400)

        db = get_db()
        try:
            cursor = db.execute(
                """
                INSERT INTO users (
                    full_name, email, password_hash, role, is_active, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """,
                (
                    full_name,
                    email.lower(),
                    bcrypt.generate_password_hash(password).decode("utf-8"),
                    role,
                ),
            )
            db.commit()
        except Exception as exc:
            raise AppError("A user with that email already exists.", 409) from exc
        return cursor.lastrowid

    @staticmethod
    def update_user(user_id, full_name, role, is_active):
        if role not in UserService.ALLOWED_ROLES:
            raise AppError("Invalid role selected.", 400)

        db = get_db()
        cursor = db.execute(
            """
            UPDATE users
            SET full_name = ?, role = ?, is_active = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (full_name, role, is_active, user_id),
        )
        if cursor.rowcount == 0:
            raise AppError("User not found.", 404)
        db.commit()

    @staticmethod
    def reset_password(user_id, password):
        if len(password) < 8:
            raise AppError("Password must contain at least 8 characters.", 400)
        db = get_db()
        cursor = db.execute(
            """
            UPDATE users
            SET password_hash = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (bcrypt.generate_password_hash(password).decode("utf-8"), user_id),
        )
        if cursor.rowcount == 0:
            raise AppError("User not found.", 404)
        db.commit()
