import logging
from functools import wraps

from flask import Flask, g, jsonify, redirect, render_template, request, session, url_for
from flask_bcrypt import Bcrypt

from app.config import Config
from app.db import close_db, init_app as init_db_app, initialize_database
from app.exceptions import AppError


bcrypt = Bcrypt()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY must be configured in production.")

    logging.basicConfig(level=logging.INFO)

    bcrypt.init_app(app)
    init_db_app(app)

    with app.app_context():
        initialize_database()

    from app.services.auth_service import AuthService

    from app.routes.auth import auth_bp
    from app.routes.categories import categories_bp
    from app.routes.produits import produits_bp
    from app.routes.settings import settings_bp
    from app.routes.stocks import stocks_bp
    from app.routes.users import users_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(categories_bp, url_prefix="/api/categories")
    app.register_blueprint(produits_bp, url_prefix="/api/products")
    app.register_blueprint(settings_bp, url_prefix="/api/settings")
    app.register_blueprint(stocks_bp, url_prefix="/api")
    app.register_blueprint(users_bp, url_prefix="/api/users")

    @app.before_request
    def load_current_user():
        g.current_user = AuthService.load_session_user()

    @app.teardown_appcontext
    def teardown_db(_exception):
        close_db()

    @app.errorhandler(AppError)
    def handle_app_error(error):
        payload = {"message": error.message}
        if error.extra:
            payload.update(error.extra)
        return jsonify(payload), error.status_code

    @app.errorhandler(404)
    def handle_not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({"message": "Resource not found."}), 404
        return render_template("404.html"), 404

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception("Unhandled application error", exc_info=error)
        if request.path.startswith("/api/"):
            return jsonify({"message": "An unexpected error occurred."}), 500
        return render_template("500.html"), 500

    def login_required_page(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not g.current_user:
                return redirect(url_for("login_page"))
            return view(*args, **kwargs)

        return wrapped

    @app.route("/")
    def home_page():
        if g.current_user:
            return redirect(url_for("app_page"))
        return redirect(url_for("login_page"))

    @app.route("/login")
    def login_page():
        if g.current_user:
            return redirect(url_for("app_page"))
        return render_template("login.html")

    @app.route("/app")
    @login_required_page
    def app_page():
        return render_template("app.html")

    @app.route("/health")
    def healthcheck():
        return jsonify({"status": "ok"}), 200

    return app
