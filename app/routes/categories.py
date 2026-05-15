from flask import Blueprint, g, jsonify, request

from app.permissions import api_login_required, api_roles_required
from app.services.catalog_service import CatalogService
from app.validators import parse_json_payload, require_text


categories_bp = Blueprint("categories", __name__)


@categories_bp.route("/", methods=["GET"])
@api_login_required
def list_categories():
    return jsonify({"items": CatalogService.list_categories()}), 200


@categories_bp.route("/", methods=["POST"])
@api_roles_required("Admin", "Manager")
def create_category():
    payload = parse_json_payload(request)
    category_id = CatalogService.create_category(
        name=require_text(payload, "name", "Category name", 120),
        actor_user_id=g.current_user["id"],
    )
    return jsonify({"message": "Category created.", "id": category_id}), 201
