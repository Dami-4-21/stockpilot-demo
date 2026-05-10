from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app import get_db


categories_bp = Blueprint('categories', __name__)


def _pagination_args():
    page = max(request.args.get('page', 1, type=int), 1)
    per_page = min(max(request.args.get('per_page', 10, type=int), 1), 100)
    paginate = request.args.get('paginate', 'false').lower() == 'true'
    return paginate, page, per_page


@categories_bp.route('/', methods=['GET'])
@jwt_required()
def get_categories():
    try:
        paginate, page, per_page = _pagination_args()
        conn = get_db()
        cursor = conn.cursor()
        if paginate:
            cursor.execute("SELECT COUNT(*) AS total FROM categories")
            total = cursor.fetchone()['total']
            offset = (page - 1) * per_page
            cursor.execute(
                """
                SELECT id, nom, description
                FROM categories
                ORDER BY nom
                LIMIT %s OFFSET %s
                """,
                (per_page, offset)
            )
            categories = cursor.fetchall()
        else:
            cursor.execute(
                """
                SELECT id, nom, description
                FROM categories
                ORDER BY nom
                """
            )
            categories = cursor.fetchall()
        cursor.close()
        conn.close()
        if paginate:
            total_pages = (total + per_page - 1) // per_page if total else 0
            return jsonify({
                'items': categories,
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total': total,
                    'total_pages': total_pages,
                }
            }), 200
        return jsonify(categories), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500


@categories_bp.route('/', methods=['POST'])
@jwt_required()
def add_categorie():
    data = request.get_json() or {}
    nom = (data.get('nom') or '').strip()
    description = (data.get('description') or '').strip()

    if not nom:
        return jsonify({'message': 'Le nom de la categorie est requis'}), 400

    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO categories (nom, description) VALUES (%s, %s)",
            (nom, description)
        )
        categorie_id = cursor.lastrowid
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': 'Categorie ajoutee', 'id': categorie_id}), 201
    except Exception as e:
        return jsonify({'message': str(e)}), 500


@categories_bp.route('/<int:category_id>', methods=['PUT'])
@jwt_required()
def update_categorie(category_id):
    data = request.get_json() or {}
    nom = (data.get('nom') or '').strip()
    description = (data.get('description') or '').strip()

    if not nom:
        return jsonify({'message': 'Le nom de la categorie est requis'}), 400

    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE categories SET nom = %s, description = %s WHERE id = %s",
            (nom, description, category_id)
        )
        conn.commit()
        if cursor.rowcount == 0:
            cursor.close()
            conn.close()
            return jsonify({'message': 'Categorie introuvable'}), 404
        cursor.close()
        conn.close()
        return jsonify({'message': 'Categorie modifiee'}), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500


@categories_bp.route('/<int:category_id>', methods=['DELETE'])
@jwt_required()
def delete_categorie(category_id):
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) AS total FROM produits WHERE categorie_id = %s",
            (category_id,)
        )
        linked_products = cursor.fetchone()
        if linked_products and linked_products['total'] > 0:
            cursor.close()
            conn.close()
            return jsonify({
                'message': 'Impossible de supprimer une categorie contenant des produits'
            }), 400

        cursor.execute("DELETE FROM categories WHERE id = %s", (category_id,))
        conn.commit()
        if cursor.rowcount == 0:
            cursor.close()
            conn.close()
            return jsonify({'message': 'Categorie introuvable'}), 404
        cursor.close()
        conn.close()
        return jsonify({'message': 'Categorie supprimee'}), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500