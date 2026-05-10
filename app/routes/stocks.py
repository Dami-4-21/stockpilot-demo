from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import get_db

stocks_bp = Blueprint('stocks', __name__)

@stocks_bp.route('/', methods=['GET'])
@jwt_required()
def get_stocks():
    try:
        conn   = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.id, p.nom, p.seuil_alerte,
                   COALESCE(s.quantite, 0) as quantite,
                   CASE WHEN COALESCE(s.quantite,0) <= p.seuil_alerte
                        THEN 1 ELSE 0 END as alerte
            FROM produits p
            LEFT JOIN stocks s ON p.id = s.produit_id
            ORDER BY p.nom
        """)
        stocks = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(stocks), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@stocks_bp.route('/mouvement', methods=['POST'])
@jwt_required()
def add_mouvement():
    data         = request.get_json()
    current_user = get_jwt_identity()
    try:
        conn   = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT quantite FROM stocks WHERE produit_id = %s",
            (data['produit_id'],)
        )
        stock = cursor.fetchone()
        if not stock:
            return jsonify({'message': 'Produit introuvable'}), 404
        quantite_actuelle = stock['quantite']
        if data['type_mouvement'] == 'sortie':
            if data['quantite'] > quantite_actuelle:
                return jsonify({
                    'message': f'Stock insuffisant. Disponible: {quantite_actuelle}'
                }), 400
            nouvelle_quantite = quantite_actuelle - data['quantite']
        else:
            nouvelle_quantite = quantite_actuelle + data['quantite']
        cursor.execute(
            "UPDATE stocks SET quantite = %s WHERE produit_id = %s",
            (nouvelle_quantite, data['produit_id'])
        )
        cursor.execute("""
            INSERT INTO mouvements
                (produit_id, utilisateur_id, type_mouvement, quantite, motif)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            data['produit_id'], current_user['id'],
            data['type_mouvement'], data['quantite'],
            data.get('motif', '')
        ))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({
            'message': 'Mouvement enregistre',
            'nouvelle_quantite': nouvelle_quantite
        }), 201
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@stocks_bp.route('/historique', methods=['GET'])
@jwt_required()
def get_historique():
    try:
        conn   = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT m.id, p.nom as produit,
                   u.nom as utilisateur,
                   m.type_mouvement, m.quantite,
                   m.motif, m.date_mouvement
            FROM mouvements m
            JOIN produits p     ON m.produit_id     = p.id
            JOIN utilisateurs u ON m.utilisateur_id = u.id
            ORDER BY m.date_mouvement DESC
            LIMIT 100
        """)
        historique = cursor.fetchall()
        cursor.close()
        conn.close()
        return jsonify(historique), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500