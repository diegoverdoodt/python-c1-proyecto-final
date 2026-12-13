import hashlib
from datetime import UTC, datetime, timedelta
from functools import wraps

import jwt
from flask import current_app, g, jsonify, request
from models import TokenRevocado, Usuario


def generate_token(user: Usuario, extra_claims: dict | None = None) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user.id_usuario),
        "id_usuario": user.id_usuario,
        "id_paciente": getattr(user, "id_paciente", None),
        "id_doctor": getattr(user, "id_doctor", None),
        "username": user.username,
        "rol": user.rol,
        "nombre": user.nombre,
        "apellido": user.apellido,
        "iat": now,
        "exp": now + timedelta(hours=current_app.config["JWT_EXP_HOURS"]),
    }
    if extra_claims:
        payload.update(extra_claims)
        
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
            if not auth_header.startswith("Bearer "):
                return jsonify({"error": "Token ausente o formato invalido. Use: Authorization: Bearer <token>"}), 401

            token = auth_header.split(" ", 1)[1].strip()
            
            if is_token_revoked(token):
                return jsonify({"error": "Token revocado"}), 401

            try:
                payload = jwt.decode(token, current_app.config["JWT_SECRET_KEY"], algorithms=[current_app.config["JWT_ALGORITHM"]])
            except jwt.ExpiredSignatureError:
                return jsonify({"error": "El token ha expirado"}), 401
            except jwt.InvalidTokenError:
                return jsonify({"error": "Token invalido"}), 401

            if allowed_roles and payload.get("rol") not in allowed_roles:
                return jsonify({"error": f"Acceso denegado. Rol requerido: {allowed_roles}"}), 403

            g.current_user = payload
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def db_user_from_payload(payload: dict):
    user_id = payload.get("id_usuario") or payload.get("sub")
    if not user_id:
        return None
    return Usuario.query.get(int(user_id))

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def is_token_revoked(token: str) -> bool:
    return TokenRevocado.query.filter_by(token_hash=hash_token(token)).first() is not None
