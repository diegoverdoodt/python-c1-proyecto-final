from functools import wraps

import jwt
from flask import current_app, g, jsonify, request


def token_required(allowed_roles=None):
    """Exige un token válido y, si se indican, limita el acceso a ciertos roles."""
    def decorator(fn):
        """Envuelve la función de ruta para validar el token recibido."""
        @wraps(fn)
        def wrapper(*args, **kwargs):
            """Valida el token Bearer y carga sus datos en el contexto de Flask."""
            auth_header = request.headers.get("Authorization", "")
            parts = auth_header.split()
            if len(parts) != 2 or parts[0].lower() != "bearer":
                return jsonify({
                    "error": "Token ausente o formato invalido. Use: Authorization: Bearer <token>"
                }), 401

            raw_token = parts[1]
            try:
                payload = jwt.decode(
                    raw_token,
                    current_app.config["JWT_SECRET_KEY"],
                    algorithms=[current_app.config["JWT_ALGORITHM"]],
                )
            except jwt.ExpiredSignatureError:
                return jsonify({"error": "El token ha expirado"}), 401
            except jwt.InvalidTokenError:
                return jsonify({"error": "Token invalido"}), 401

            user_id = payload.get("id_usuario") or payload.get("sub")
            rol = payload.get("rol")
            if not user_id or not rol:
                return jsonify({"error": "Payload de token incompleto"}), 401

            if allowed_roles and rol not in allowed_roles:
                return jsonify({
                    "error": f"Acceso denegado. Rol requerido: {allowed_roles}"
                }), 403

            g.user_id = int(user_id)
            g.username = payload.get("username")
            g.rol = rol
            g.raw_token = raw_token
            g.id_paciente = payload.get("id_paciente")
            g.id_doctor = payload.get("id_doctor")
            g.nombre = payload.get("nombre")
            g.apellido = payload.get("apellido")
            return fn(*args, **kwargs)

        return wrapper

    return decorator
