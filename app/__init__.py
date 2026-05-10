from flask import Flask
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager
from flask_cors import CORS
import pymysql

bcrypt = Bcrypt()
jwt    = JWTManager()

def create_app():
    app = Flask(__name__)
    app.config.from_object('app.config.Config')

    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })

    bcrypt.init_app(app)
    jwt.init_app(app)

    from app.routes.auth     import auth_bp
    from app.routes.produits import produits_bp
    from app.routes.stocks   import stocks_bp

    app.register_blueprint(auth_bp,     url_prefix='/api/auth')
    app.register_blueprint(produits_bp, url_prefix='/api/produits')
    app.register_blueprint(stocks_bp,   url_prefix='/api/stocks')

    return app

def get_db():
    from flask import current_app as app
    return pymysql.connect(
        host        = app.config['MYSQL_HOST'],
        port        = app.config['MYSQL_PORT'],
        user        = app.config['MYSQL_USER'],
        password    = app.config['MYSQL_PASSWORD'],
        db          = app.config['MYSQL_DB'],
        charset     = 'utf8mb4',
        cursorclass = pymysql.cursors.DictCursor
    )