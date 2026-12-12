from datetime import UTC, datetime, timedelta
from functools import wraps

import jwt
from flask import current_app, g, jsonify, request
from models import Usuario


def generate_token(user: Usuario) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user.id_usuario),
        "id_usuario": user.id_usuario,
        "username": user.username,
        "rol": user.rol,
        "nombre": user.nombre,
        "apellido": user.apellido,
        "iat": now,
        "exp": now + timedelta(hours=current_app.config["JWT_EXP_HOURS"]),
    }
    return jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm=current_app.config["JWT_ALGORITHM"],
    )


def decode_token(token: str) -> dict:
    return jwt.decode(
        token,
        current_app.config["JWT_SECRET_KEY"],
        algorithms=[current_app.config["JWT_ALGORITHM"]],
    )


def token_required(allowed_roles=None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            auth_header = request.headers.get("Authorization", "")
            parts = auth_header.split()
            if len(parts) != 2 or parts[0].lower() != "bearer":
                return jsonify({
                    "error": "Token ausente o formato invalido. Use: Authorization: Bearer <token>"
                }), 401

            try:
                payload = decode_token(parts[1])
            except jwt.ExpiredSignatureError:
                return jsonify({"error": "El token ha expirado"}), 401
            except jwt.InvalidTokenError:
                return jsonify({"error": "Token invalido"}), 401

            user = db_user_from_payload(payload)
            if not user:
                return jsonify({"error": "Usuario asociado al token no encontrado"}), 401

            if allowed_roles and user.rol not in allowed_roles:
                return jsonify({
                    "error": f"Acceso denegado. Rol requerido: {allowed_roles}"
                }), 403

            g.current_user = user
            g.jwt_payload = payload
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def db_user_from_payload(payload: dict):
    user_id = payload.get("id_usuario") or payload.get("sub")
    if not user_id:
        return None
    return Usuario.query.get(int(user_id))
