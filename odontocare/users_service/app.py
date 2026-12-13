import os

from blueprints import admin_bp, auth_bp
from config import Config
from extensions import db
from flask import Flask, jsonify
from seed import ensure_initial_admin


def create_app(config_class=Config) -> Flask:
    """Configura Flask, la base de datos, las rutas y el administrador inicial."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    db_uri = app.config["SQLALCHEMY_DATABASE_URI"]
    if db_uri.startswith("sqlite:///"):
        db_path = db_uri.replace("sqlite:///", "", 1)
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)

    db.init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    with app.app_context():
        db.create_all()
        ensure_initial_admin(
            app.config["INITIAL_ADMIN_USER"],
            app.config["INITIAL_ADMIN_PASS"],
            app.config["INITIAL_ADMIN_NOMBRE"],
            app.config["INITIAL_ADMIN_APELLIDO"],
        )

    @app.route("/health", methods=["GET"])
    def health():
        """Devuelve el estado de disponibilidad del servicio de usuarios."""
        return jsonify({"status": "ok", "service": "users_service"}), 200

    @app.errorhandler(404)
    def handle_not_found(err):
        """Devuelve una respuesta JSON para recursos inexistentes."""
        return jsonify({"error": "Recurso no encontrado"}), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(err):
        """Devuelve una respuesta JSON para métodos HTTP no permitidos."""
        return jsonify({"error": "Metodo HTTP no permitido"}), 405

    @app.errorhandler(Exception)
    def handle_unexpected_exception(err):
        """Convierte excepciones no controladas en una respuesta JSON."""
        return jsonify({"error": f"Error interno del servidor: {err!s}"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5001")), debug=False)
