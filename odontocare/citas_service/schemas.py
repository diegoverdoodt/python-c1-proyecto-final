from jsonschema import Draft7Validator

CITA_SCHEMA = {
    "type": "object",
    "properties": {
        "fecha": {"type": "string", "minLength": 1},
        "motivo": {"type": "string", "minLength": 1},
        "id_paciente": {"type": "integer", "minimum": 1},
        "id_doctor": {"type": "integer", "minimum": 1},
        "id_centro": {"type": "integer", "minimum": 1},
    },
    "required": ["fecha", "motivo", "id_paciente", "id_doctor", "id_centro"],
}


def validate_payload(data: dict, schema: dict) -> str | None:
    """Rechaza cuerpos que no sean objetos JSON y devuelve el primer error del esquema."""
    if not isinstance(data, dict):
        return "El cuerpo de la peticion debe ser un objeto JSON"
    validator = Draft7Validator(schema)
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
    if errors:
        return errors[0].message
    return None
