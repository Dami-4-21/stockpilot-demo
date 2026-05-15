from flask import Blueprint, g, jsonify, request

from app.permissions import api_login_required, api_roles_required
from app.services.inventory_service import InventoryService
from app.validators import optional_text, parse_json_payload, require_int, require_text


stocks_bp = Blueprint("inventory", __name__)


@stocks_bp.route("/dashboard", methods=["GET"])
@api_login_required
def dashboard():
    return jsonify(InventoryService.dashboard()), 200


@stocks_bp.route("/inventory", methods=["GET"])
@api_login_required
def inventory():
    query = (request.args.get("query") or "").strip()
    low_stock_only = request.args.get("low_stock_only", "false").lower() == "true"
    return jsonify({"items": InventoryService.inventory(query, low_stock_only)}), 200


@stocks_bp.route("/movements", methods=["GET"])
@api_login_required
def movements():
    filters = {
        "query": (request.args.get("query") or "").strip(),
        "movement_type": (request.args.get("movement_type") or "").strip().upper(),
    }
    if not filters["movement_type"]:
        filters["movement_type"] = None
    return jsonify({"items": InventoryService.movements(filters)}), 200


@stocks_bp.route("/movements", methods=["POST"])
@api_roles_required("Admin", "Manager", "Employee")
def create_movement():
    payload = parse_json_payload(request)
    movement_type = require_text(payload, "movement_type", "Movement type", 20).upper()
    if movement_type == "ADJUSTMENT" and g.current_user["role"] != "Admin":
        return jsonify({"message": "Only admins can create adjustments."}), 403

    result = InventoryService.create_movement(
        product_id=require_int(payload, "product_id", "Product", 1),
        movement_type=movement_type,
        quantity=require_int(payload, "quantity", "Quantity", 1),
        reason=optional_text(payload, "reason", 280),
        created_by=g.current_user["id"],
        idempotency_key=require_text(payload, "idempotency_key", "Submission key", 80),
    )
    status_code = 200 if result["duplicate"] else 201
    message = "Movement already processed." if result["duplicate"] else "Movement recorded."
    return jsonify({"message": message, **result}), status_code
