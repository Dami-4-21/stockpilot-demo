from flask import Blueprint, g, jsonify, request

from app.permissions import api_roles_required
from app.services.audit_service import AuditService
from app.services.user_service import UserService
from app.validators import parse_json_payload, require_text


users_bp = Blueprint("users", __name__)


@users_bp.route("/", methods=["GET"])
@api_roles_required("Admin")
def list_users():
    return jsonify({"items": UserService.list_users()}), 200


@users_bp.route("/", methods=["POST"])
@api_roles_required("Admin")
def create_user():
    payload = parse_json_payload(request)
    user_id = UserService.create_user(
        full_name=require_text(payload, "full_name", "Full name", 140),
        email=require_text(payload, "email", "Email", 150).lower(),
        password=require_text(payload, "password", "Password", 255),
        role=require_text(payload, "role", "Role", 20),
        actor_user_id=g.current_user["id"],
    )
    AuditService.log(
        action="user_created",
        target_type="user",
        target_id=user_id,
        actor_user_id=g.current_user["id"],
    )
    from app.db import get_db

    get_db().commit()
    return jsonify({"message": "User created.", "id": user_id}), 201


@users_bp.route("/<int:user_id>", methods=["PUT"])
@api_roles_required("Admin")
def update_user(user_id):
    payload = parse_json_payload(request)
    UserService.update_user(
        user_id=user_id,
        full_name=require_text(payload, "full_name", "Full name", 140),
        role=require_text(payload, "role", "Role", 20),
        is_active=1 if payload.get("is_active", True) else 0,
    )
    AuditService.log(
        action="user_updated",
        target_type="user",
        target_id=user_id,
        actor_user_id=g.current_user["id"],
    )
    from app.db import get_db

    get_db().commit()
    return jsonify({"message": "User updated."}), 200


@users_bp.route("/<int:user_id>/reset-password", methods=["POST"])
@api_roles_required("Admin")
def reset_password(user_id):
    payload = parse_json_payload(request)
    UserService.reset_password(
        user_id=user_id,
        password=require_text(payload, "password", "Password", 255),
    )
    AuditService.log(
        action="user_password_reset",
        target_type="user",
        target_id=user_id,
        actor_user_id=g.current_user["id"],
    )
    from app.db import get_db

    get_db().commit()
    return jsonify({"message": "Password reset."}), 200
