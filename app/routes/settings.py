from flask import Blueprint, g, jsonify, request

from app.permissions import api_roles_required
from app.services.audit_service import AuditService
from app.services.settings_service import SettingsService
from app.validators import parse_json_payload, require_text


settings_bp = Blueprint("settings", __name__)


@settings_bp.route("/", methods=["GET"])
@api_roles_required("Admin")
def get_settings():
    return jsonify({"settings": SettingsService.get_settings()}), 200


@settings_bp.route("/", methods=["PUT"])
@api_roles_required("Admin")
def update_settings():
    payload = parse_json_payload(request)
    company_name = require_text(payload, "company_name", "Company name", 120)
    SettingsService.update_settings(company_name, g.current_user["id"])
    AuditService.log(
        action="settings_updated",
        target_type="settings",
        actor_user_id=g.current_user["id"],
        details={"company_name": company_name},
    )
    from app.db import get_db

    get_db().commit()
    return jsonify({"message": "Settings updated."}), 200
