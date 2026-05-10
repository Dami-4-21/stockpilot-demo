from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from app import get_db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data or not data.get('email') or not data.get('mot_de_passe'):
        return jsonify({'message': 'Email et mot de passe requis'}), 400
    try:
        conn   = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM utilisateurs WHERE email = %s AND actif = 1",
            (data['email'],)
        )
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        if not user or user['mot_de_passe'] != data['mot_de_passe']:
            return jsonify({'message': 'Email ou mot de passe incorrect'}), 401
        token = create_access_token(identity={
            'id':    user['id'],
            'email': user['email'],
            'role':  user['role']
        })
        return jsonify({
            'message': 'Connexion reussie',
            'token': token,
            'user': {
                'id':     user['id'],
                'nom':    user['nom'],
                'prenom': user['prenom'],
                'email':  user['email'],
                'role':   user['role']
            }
        }), 200
    except Exception as e:
        return jsonify({'message': str(e)}), 500

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def me():
    return jsonify(get_jwt_identity()), 200