from auth_utils import token_required
from extensions import db
from flask import Blueprint, g, jsonify, request
from models import CentroMedico, Doctor, Paciente, Usuario
from name_analyzer import analizar_nombre_usuario
from schemas import (
    CENTRO_SCHEMA,
    DOCTOR_SCHEMA,
    PACIENTE_SCHEMA,
    USUARIO_SCHEMA,
    validate_payload,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _paginate_query(query, serialize_fn):
    """Valida la página solicitada y devuelve resultados serializados y metadatos."""
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)
    if page < 1 or per_page < 1 or per_page > 100:
        return jsonify({"error": "Parametros de paginacion invalidos"}), 400

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        "items": [serialize_fn(item) for item in pagination.items],
        "page": pagination.page,
        "per_page": pagination.per_page,
        "total": pagination.total,
        "pages": pagination.pages,
    }), 200


@admin_bp.route("/usuario", methods=["POST"])
@token_required(allowed_roles=["admin"])
def crear_usuario():
    """Valida y crea un usuario administrativo o de secretaría."""
    data = request.get_json(silent=True)
    err = validate_payload(data, USUARIO_SCHEMA)
    if err:
        return jsonify({"error": f"Validacion fallida: {err}"}), 400

    username = data["username"].strip()
    password = data["password"]
    rol = data["rol"].strip().lower()
    analisis = analizar_nombre_usuario(data.get("nombre"), data.get("apellido"))

    if not analisis["tiene_nombre"] or not analisis["tiene_apellido"]:
        return jsonify({"error": "Se requieren 'nombre' y 'apellido' validos"}), 400

    if Usuario.query.filter_by(username=username).first():
        return jsonify({"error": f"El usuario '{username}' ya existe"}), 409

    user = Usuario(
        username=username,
        rol=rol,
        nombre=analisis["nombre"],
        apellido=analisis["apellido"],
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({
        "message": "Usuario creado correctamente",
        "usuario": user.to_dict(),
        "analisis_nombre": analisis,
    }), 201


@admin_bp.route("/usuarios/analisis", methods=["GET"])
@token_required(allowed_roles=["admin"])
def analizar_usuarios():
    """Devuelve el análisis normalizado de los nombres de todos los usuarios."""
    usuarios = Usuario.query.order_by(Usuario.id_usuario).all()
    resultado = []
    for u in usuarios:
        analisis = analizar_nombre_usuario(u.nombre, u.apellido)
        resultado.append({
            "id_usuario": u.id_usuario,
            "username": u.username,
            "rol": u.rol,
            "nombre": analisis["nombre"],
            "apellido": analisis["apellido"],
            "nombre_completo": analisis["nombre_completo"],
            "iniciales": analisis["iniciales"],
        })
    return jsonify({"usuarios": resultado, "total": len(resultado)}), 200


@admin_bp.route("/doctores", methods=["POST"])
@token_required(allowed_roles=["admin"])
def crear_doctor():
    """Crea una cuenta de usuario médico y su ficha de doctor asociada."""
    data = request.get_json(silent=True)
    err = validate_payload(data, DOCTOR_SCHEMA)
    if err:
        return jsonify({"error": f"Validacion fallida: {err}"}), 400

    especialidad = data["especialidad"].strip()
    estado = (data.get("estado") or "ACTIVO").strip().upper()
    username = data["username"].strip()
    password = data["password"]
    analisis = analizar_nombre_usuario(data.get("nombre"), data.get("apellido"))

    if not analisis["tiene_nombre"] or not analisis["tiene_apellido"]:
        return jsonify({"error": "Se requieren 'nombre' y 'apellido' validos"}), 400

    if Usuario.query.filter_by(username=username).first():
        return jsonify({"error": f"El username '{username}' ya esta en uso"}), 409

    user = Usuario(
        username=username,
        rol="medico",
        nombre=analisis["nombre"],
        apellido=analisis["apellido"],
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    doctor = Doctor(
        id_usuario=user.id_usuario,
        nombre=analisis["nombre"],
        apellido=analisis["apellido"],
        especialidad=especialidad,
        estado=estado,
    )
    db.session.add(doctor)
    db.session.commit()

    return jsonify({
        "message": "Doctor y usuario medico registrados correctamente",
        "doctor": doctor.to_dict(),
        "analisis_nombre": analisis,
    }), 201


@admin_bp.route("/doctores", methods=["GET"])
@token_required(allowed_roles=["admin", "secretaria", "medico", "paciente"])
def listar_doctores():
    """Lista doctores con filtros opcionales de especialidad y estado."""
    query = Doctor.query
    especialidad = request.args.get("especialidad")
    estado = request.args.get("estado")
    if especialidad:
        query = query.filter(Doctor.especialidad.ilike(f"%{especialidad}%"))
    if estado:
        query = query.filter(Doctor.estado == estado.strip().upper())
    return _paginate_query(query.order_by(Doctor.id_doctor), lambda d: d.to_dict())


@admin_bp.route("/doctores/<int:id_doctor>", methods=["GET"])
@token_required(allowed_roles=["admin", "secretaria", "medico", "paciente"])
def obtener_doctor(id_doctor):
    """Devuelve los datos de un doctor o un error si no existe."""
    doctor = Doctor.query.get(id_doctor)
    if not doctor:
        return jsonify({"error": "Doctor no encontrado"}), 404
    return jsonify(doctor.to_dict()), 200


@admin_bp.route("/pacientes", methods=["POST"])
@token_required(allowed_roles=["admin"])
def crear_paciente():
    """Crea una cuenta de usuario paciente y su ficha asociada."""
    data = request.get_json(silent=True)
    err = validate_payload(data, PACIENTE_SCHEMA)
    if err:
        return jsonify({"error": f"Validacion fallida: {err}"}), 400

    telefono = data["telefono"].strip()
    estado = (data.get("estado") or "ACTIVO").strip().upper()
    username = data["username"].strip()
    password = data["password"]
    analisis = analizar_nombre_usuario(data.get("nombre"), data.get("apellido"))

    if not analisis["tiene_nombre"] or not analisis["tiene_apellido"]:
        return jsonify({"error": "Se requieren 'nombre' y 'apellido' validos"}), 400

    if Usuario.query.filter_by(username=username).first():
        return jsonify({"error": f"El username '{username}' ya esta en uso"}), 409

    user = Usuario(
        username=username,
        rol="paciente",
        nombre=analisis["nombre"],
        apellido=analisis["apellido"],
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    paciente = Paciente(
        id_usuario=user.id_usuario,
        nombre=analisis["nombre"],
        apellido=analisis["apellido"],
        telefono=telefono,
        estado=estado,
    )
    db.session.add(paciente)
    db.session.commit()

    return jsonify({
        "message": "Paciente y usuario registrados correctamente",
        "paciente": paciente.to_dict(),
        "analisis_nombre": analisis,
    }), 201


@admin_bp.route("/pacientes", methods=["GET"])
@token_required(allowed_roles=["admin", "secretaria", "medico"])
def listar_pacientes():
    """Lista pacientes y permite filtrar los resultados por estado."""
    query = Paciente.query
    estado = request.args.get("estado")
    if estado:
        query = query.filter(Paciente.estado == estado.upper())
    return _paginate_query(query.order_by(Paciente.id_paciente), lambda p: p.to_dict())


@admin_bp.route("/pacientes/<int:id_paciente>", methods=["GET"])
@token_required(allowed_roles=["admin", "secretaria", "medico", "paciente"])
def obtener_paciente(id_paciente):
    """Devuelve el perfil solicitado y limita a cada paciente al suyo propio."""
    if (
        g.current_user.get("rol") == "paciente"
        and g.current_user.get("id_paciente") != id_paciente
    ):
        return jsonify({"error": "Solo puede consultar su propio perfil"}), 403

    paciente = Paciente.query.get(id_paciente)
    if not paciente:
        return jsonify({"error": "Paciente no encontrado"}), 404
    return jsonify(paciente.to_dict()), 200


@admin_bp.route("/centros", methods=["POST"])
@token_required(allowed_roles=["admin"])
def crear_centro():
    """Valida y registra un nuevo centro médico."""
    data = request.get_json(silent=True)
    err = validate_payload(data, CENTRO_SCHEMA)
    if err:
        return jsonify({"error": f"Validacion fallida: {err}"}), 400

    nombre = data["nombre"].strip()
    direccion = data["direccion"].strip()
    telefono = data["telefono"].strip()

    centro = CentroMedico(nombre=nombre, direccion=direccion, telefono=telefono)
    db.session.add(centro)
    db.session.commit()

    return jsonify({
        "message": "Centro medico creado correctamente",
        "centro": centro.to_dict(),
    }), 201


@admin_bp.route("/centros", methods=["GET"])
@token_required(allowed_roles=["admin", "secretaria", "medico", "paciente"])
def listar_centros():
    """Lista los centros médicos aplicando la paginación solicitada."""
    return _paginate_query(
        CentroMedico.query.order_by(CentroMedico.id_centro), lambda c: c.to_dict()
    )


@admin_bp.route("/centros/<int:id_centro>", methods=["GET"])
@token_required(allowed_roles=["admin", "secretaria", "medico", "paciente"])
def obtener_centro(id_centro):
    """Devuelve los datos de un centro médico o un error si no existe."""
    centro = CentroMedico.query.get(id_centro)
    if not centro:
        return jsonify({"error": "Centro medico no encontrado"}), 404
    return jsonify(centro.to_dict()), 200
