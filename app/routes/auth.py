from flask import Blueprint, g, jsonify, request

from app.permissions import api_login_required
from app.services.auth_service import AuthService
from app.validators import parse_json_payload, require_text


auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["POST"])
def login():
    payload = parse_json_payload(request)
    email = require_text(payload, "email", "Email", max_length=150).lower()
    password = require_text(payload, "password", "Password", max_length=255)
    user = AuthService.login(email, password)
    return jsonify({"message": "Welcome back.", "user": user}), 200


@auth_bp.route("/logout", methods=["POST"])
@api_login_required
def logout():
    AuthService.logout()
    return jsonify({"message": "You have been logged out."}), 200


@auth_bp.route("/me", methods=["GET"])
@api_login_required
def me():
    return jsonify({"user": g.current_user}), 200
