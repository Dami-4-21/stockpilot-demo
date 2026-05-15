from datetime import datetime, timedelta, timezone

from flask import current_app, g, request, session

from app import bcrypt
from app.db import get_db
from app.exceptions import AppError
from app.services.audit_service import AuditService


class AuthService:
    @staticmethod
    def _now():
        return datetime.now(timezone.utc)

    @staticmethod
    def _now_iso():
        return AuthService._now().isoformat(timespec="seconds")

    @staticmethod
    def load_session_user():
        user_id = session.get("user_id")
        expires_at = session.get("expires_at")

        if not user_id or not expires_at:
            session.clear()
            return None

        if datetime.fromisoformat(expires_at) < AuthService._now():
            session.clear()
            return None

        db = get_db()
        user = db.execute(
            """
            SELECT id, full_name, email, role, is_active, last_login_at
            FROM users
            WHERE id = ?
            """,
            (user_id,),
        ).fetchone()

        if not user or not user["is_active"]:
            session.clear()
            return None

        session["expires_at"] = (
            AuthService._now() + current_app.config["PERMANENT_SESSION_LIFETIME"]
        ).isoformat(timespec="seconds")
        session.modified = True
        return dict(user)

    @staticmethod
    def _check_rate_limit(email, ip_address):
        db = get_db()
        window_start = (
            AuthService._now()
            - timedelta(minutes=current_app.config["LOGIN_RATE_LIMIT_WINDOW_MINUTES"])
        ).isoformat(timespec="seconds")
        failure_count = db.execute(
            """
            SELECT COUNT(*) AS total
            FROM audit_logs
            WHERE action = 'login_failed'
              AND created_at >= ?
              AND (
                ip_address = ?
                OR details LIKE ?
              )
            """,
            (window_start, ip_address, f'%"{email}"%'),
        ).fetchone()["total"]

        if failure_count >= current_app.config["LOGIN_RATE_LIMIT_ATTEMPTS"]:
            raise AppError(
                "Too many failed login attempts. Please wait a few minutes and try again.",
                429,
            )

    @staticmethod
    def login(email, password):
        email = email.strip().lower()
        ip_address = request.headers.get("X-Forwarded-For", request.remote_addr)
        AuthService._check_rate_limit(email, ip_address)

        db = get_db()
        user = db.execute(
            """
            SELECT id, full_name, email, password_hash, role, is_active
            FROM users
            WHERE email = ?
            """,
            (email,),
        ).fetchone()

        if not user or not user["is_active"] or not bcrypt.check_password_hash(
            user["password_hash"],
            password,
        ):
            AuditService.log(
                action="login_failed",
                target_type="user",
                details={"email": email},
                ip_address=ip_address,
            )
            db.commit()
            raise AppError("Invalid email or password.", 401)

        now_iso = AuthService._now_iso()
        db.execute(
            "UPDATE users SET last_login_at = ?, updated_at = ? WHERE id = ?",
            (now_iso, now_iso, user["id"]),
        )
        AuditService.log(
            action="login_succeeded",
            target_type="user",
            target_id=user["id"],
            actor_user_id=user["id"],
            details={"email": email},
            ip_address=ip_address,
        )
        db.commit()

        session.clear()
        session.permanent = True
        session["user_id"] = user["id"]
        session["expires_at"] = (
            AuthService._now() + current_app.config["PERMANENT_SESSION_LIFETIME"]
        ).isoformat(timespec="seconds")

        return AuthService.load_session_user()

    @staticmethod
    def logout():
        current_user = g.get("current_user")
        if current_user:
            AuditService.log(
                action="logout",
                target_type="user",
                target_id=current_user["id"],
                actor_user_id=current_user["id"],
                ip_address=request.headers.get("X-Forwarded-For", request.remote_addr),
            )
            get_db().commit()
        session.clear()

    @staticmethod
    def ensure_initial_admin():
        db = get_db()
        admin_exists = db.execute(
            "SELECT id FROM users WHERE role = 'Admin' LIMIT 1"
        ).fetchone()
        if admin_exists:
            return

        email = current_app.config["INITIAL_ADMIN_EMAIL"]
        password = current_app.config["INITIAL_ADMIN_PASSWORD"]
        name = current_app.config["INITIAL_ADMIN_NAME"]

        if not email or not password:
            return

        now_iso = AuthService._now_iso()
        db.execute(
            """
            INSERT INTO users (
                full_name,
                email,
                password_hash,
                role,
                is_active,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, 'Admin', 1, ?, ?)
            """,
            (
                name,
                email,
                bcrypt.generate_password_hash(password).decode("utf-8"),
                now_iso,
                now_iso,
            ),
        )
        db.commit()
