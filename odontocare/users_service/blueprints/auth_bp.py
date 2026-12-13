from datetime import datetime as dt

from auth_utils import generate_token, hash_token
from extensions import db
from flask import Blueprint, jsonify, request
from models import Doctor, Paciente, TokenRevocado, Usuario
from schemas import LOGIN_SCHEMA, validate_payload

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login", methods=["POST"])
def login():
    """Comprueba las credenciales y devuelve un JWT con los datos del usuario."""
    data = request.get_json(silent=True)
    err = validate_payload(data, LOGIN_SCHEMA)
    if err:
        return jsonify({"error": f"Validacion fallida: {err}"}), 400

    username = data["username"].strip()
    password = data["password"]

    user = Usuario.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Credenciales invalidas"}), 401

    payload = {
        "sub": str(user.id_usuario),
        "id_usuario": user.id_usuario,
        "username": user.username,
        "rol": user.rol
    }

    if user.rol == "paciente":
        paciente = Paciente.query.filter_by(id_usuario=user.id_usuario).first()
        if paciente:
            payload["id_paciente"] = paciente.id_paciente
            payload["nombre"] = paciente.nombre
            payload["apellido"] = paciente.apellido
    elif user.rol == "medico":
        doctor = Doctor.query.filter_by(id_usuario=user.id_usuario).first()
        if doctor:
            payload["id_doctor"] = doctor.id_doctor
            payload["nombre"] = doctor.nombre
            payload["apellido"] = doctor.apellido

    token = generate_token(user, extra_claims=payload)
    return jsonify({
        "message": "Autenticacion exitosa",
        "access_token": token,
        "token_type": "Bearer",
        "usuario": user.to_dict(),
    }), 200

@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Guarda el hash del token Bearer para impedir que vuelva a utilizarse."""
    auth_header = request.headers.get("Authorization", "").strip()
    if auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        if token:
            t_hash = hash_token(token)
            if not TokenRevocado.query.filter_by(token_hash=t_hash).first():
                revoked_token = TokenRevocado(token_hash=t_hash)
                db.session.add(revoked_token)
                db.session.commit()
            return jsonify({"message": "Logout exitoso, token revocado"}), 200

    return jsonify({"mensaje": "No existe una sesión activa o el token no es válido"}), 200