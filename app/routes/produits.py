from flask import Blueprint, g, jsonify, request

from app.permissions import api_login_required, api_roles_required
from app.services.audit_service import AuditService
from app.services.catalog_service import CatalogService
from app.validators import optional_text, parse_json_payload, require_decimal, require_int, require_text


produits_bp = Blueprint("products", __name__)


@produits_bp.route("/", methods=["GET"])
@api_login_required
def list_products():
    query = (request.args.get("query") or "").strip()
    category_id = request.args.get("category_id", type=int)
    include_inactive = request.args.get("include_inactive", "false").lower() == "true"
    items = CatalogService.list_products(query, category_id, include_inactive)
    return jsonify({"items": items}), 200


@produits_bp.route("/<int:product_id>", methods=["GET"])
@api_login_required
def get_product(product_id):
    return jsonify({"item": CatalogService.get_product(product_id)}), 200


@produits_bp.route("/", methods=["POST"])
@api_roles_required("Admin", "Manager")
def create_product():
    payload = parse_json_payload(request)
    product_id = CatalogService.save_product(
        None,
        {
            "sku": require_text(payload, "sku", "SKU", 80).upper(),
            "name": require_text(payload, "name", "Product name", 160),
            "description": optional_text(payload, "description", 500),
            "price": require_decimal(payload, "price", "Unit price", 0),
            "low_stock_threshold": require_int(
                payload, "low_stock_threshold", "Low stock threshold", 0
            ),
            "category_id": require_int(payload, "category_id", "Category", 1),
        },
        g.current_user["id"],
    )
    AuditService.log(
        action="product_created",
        target_type="product",
        target_id=product_id,
        actor_user_id=g.current_user["id"],
    )
    from app.db import get_db

    get_db().commit()
    return jsonify({"message": "Product created.", "id": product_id}), 201


@produits_bp.route("/<int:product_id>", methods=["PUT"])
@api_roles_required("Admin", "Manager")
def update_product(product_id):
    payload = parse_json_payload(request)
    CatalogService.save_product(
        product_id,
        {
            "sku": require_text(payload, "sku", "SKU", 80).upper(),
            "name": require_text(payload, "name", "Product name", 160),
            "description": optional_text(payload, "description", 500),
            "price": require_decimal(payload, "price", "Unit price", 0),
            "low_stock_threshold": require_int(
                payload, "low_stock_threshold", "Low stock threshold", 0
            ),
            "category_id": require_int(payload, "category_id", "Category", 1),
        },
        g.current_user["id"],
    )
    AuditService.log(
        action="product_updated",
        target_type="product",
        target_id=product_id,
        actor_user_id=g.current_user["id"],
    )
    from app.db import get_db

    get_db().commit()
    return jsonify({"message": "Product updated."}), 200


@produits_bp.route("/<int:product_id>", methods=["DELETE"])
@api_roles_required("Admin", "Manager")
def archive_product(product_id):
    CatalogService.archive_product(product_id, g.current_user["id"])
    AuditService.log(
        action="product_archived",
        target_type="product",
        target_id=product_id,
        actor_user_id=g.current_user["id"],
    )
    from app.db import get_db

    get_db().commit()
    return jsonify({"message": "Product archived."}), 200
