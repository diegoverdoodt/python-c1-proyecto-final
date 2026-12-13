from jsonschema import Draft7Validator

LOGIN_SCHEMA = {
    "type": "object",
    "properties": {
        "username": {"type": "string", "minLength": 1},
        "password": {"type": "string", "minLength": 1},
    },
    "required": ["username", "password"],
}

USUARIO_SCHEMA = {
    "type": "object",
    "properties": {
        "username": {"type": "string", "minLength": 1},
        "password": {"type": "string", "minLength": 1},
        "rol": {"type": "string", "enum": ["admin", "secretaria"]},
        "nombre": {"type": "string", "minLength": 1},
        "apellido": {"type": "string", "minLength": 1},
    },
    "required": ["username", "password", "rol", "nombre", "apellido"],
}

DOCTOR_SCHEMA = {
    "type": "object",
    "properties": {
        "nombre": {"type": "string", "minLength": 1},
        "apellido": {"type": "string", "minLength": 1},
        "especialidad": {"type": "string", "minLength": 1},
        "estado": {"type": "string", "enum": ["ACTIVO", "INACTIVO"]},
        "username": {"type": "string", "minLength": 1},
        "password": {"type": "string", "minLength": 1},
    },
    "required": ["nombre", "apellido", "especialidad", "username", "password"],
}

PACIENTE_SCHEMA = {
    "type": "object",
    "properties": {
        "nombre": {"type": "string", "minLength": 1},
        "apellido": {"type": "string", "minLength": 1},
        "telefono": {"type": "string", "minLength": 1},
        "estado": {"type": "string", "enum": ["ACTIVO", "INACTIVO"]},
        "username": {"type": "string", "minLength": 1},
        "password": {"type": "string", "minLength": 1},
    },
    "required": ["nombre", "apellido", "telefono", "username", "password"],
}

CENTRO_SCHEMA = {
    "type": "object",
    "properties": {
        "nombre": {"type": "string", "minLength": 1},
        "direccion": {"type": "string", "minLength": 1},
        "telefono": {"type": "string", "minLength": 1},
    },
    "required": ["nombre", "direccion", "telefono"],
}


def validate_payload(data: dict, schema: dict) -> str | None:
    """Valida un objeto JSON según el esquema y devuelve el primer error."""
    if not isinstance(data, dict):
        return "El cuerpo de la peticion debe ser un objeto JSON"
    validator = Draft7Validator(schema)
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
    if errors:
        return errors[0].message
    return None
