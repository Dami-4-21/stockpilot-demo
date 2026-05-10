from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app import get_db

produits_bp = Blueprint('produits', __name__)

@produits_bp.route('/', methods=['GET'])
@jwt_required()
def get_produits():
    try:
        conn   = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.id, p.nom, p.description, p.prix_unitaire,
                   p.seuil_alerte, c.nom as categorie,
                   COALESCE(s.quantite, 0) as quantite
            FROM produits p
            LEFT JOIN categories c ON p.categorie_id = c.id
            LEFT JOIN stocks s     ON p.id = s.produit_id
            ORDER BY p.nom
        """)
        produits = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(produits), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@produits_bp.route('/', methods=['POST'])
@jwt_required()
def add_produit():
    data = request.get_json()
    try:
        conn   = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO produits
                (nom, description, prix_unitaire, seuil_alerte, categorie_id)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            data['nom'],
            data.get('description', ''),
            data['prix_unitaire'],
            data.get('seuil_alerte', 5),
            data['categorie_id']
        ))
        produit_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO stocks (produit_id, quantite) VALUES (%s, 0)",
            (produit_id,)
        )
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': 'Produit ajoute', 'id': produit_id}), 201
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@produits_bp.route('/<int:id>', methods=['PUT'])
@jwt_required()
def update_produit(id):
    data = request.get_json()
    try:
        conn   = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE produits
            SET nom=%s, description=%s, prix_unitaire=%s, seuil_alerte=%s
            WHERE id=%s
        """, (
            data['nom'], data.get('description', ''),
            data['prix_unitaire'], data.get('seuil_alerte', 5), id
        ))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': 'Produit modifie'}), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@produits_bp.route('/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_produit(id):
    try:
        conn   = get_db()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM produits WHERE id = %s", (id,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': 'Produit supprime'}), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500