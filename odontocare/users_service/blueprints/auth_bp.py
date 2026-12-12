from auth_utils import generate_token
from flask import Blueprint, jsonify, request
from models import Usuario
from schemas import LOGIN_SCHEMA, validate_payload

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    err = validate_payload(data, LOGIN_SCHEMA)
    if err:
        return jsonify({"error": f"Validacion fallida: {err}"}), 400

    username = data["username"].strip()
    password = data["password"]

    user = Usuario.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Credenciales invalidas"}), 401

    token = generate_token(user)
    return jsonify({
        "message": "Autenticacion exitosa",
        "access_token": token,
        "token_type": "Bearer",
        "usuario": user.to_dict(),
    }), 200
