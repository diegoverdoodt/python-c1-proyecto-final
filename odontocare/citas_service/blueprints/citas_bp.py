from datetime import datetime

from auth_utils import token_required
from client_users import build_users_client
from extensions import db
from flask import Blueprint, g, jsonify, request
from models import CitaMedica
from schemas import CITA_SCHEMA, validate_payload

citas_bp = Blueprint("citas", __name__, url_prefix="/citas")


def _parse_fecha(fecha_str: str):
    """Acepta fechas ISO con o sin segundos, separadas por T o espacio."""
    if not fecha_str:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(fecha_str.strip(), fmt)
        except ValueError:
            continue
    return None


@citas_bp.route("", methods=["POST"])
@token_required(allowed_roles=["admin", "paciente"])
def agendar_cita():
    """Comprueba entidades activas y horario libre antes de registrar la cita."""
    data = request.get_json(silent=True)
    err = validate_payload(data, CITA_SCHEMA)
    if err:
        return jsonify({"error": f"Validacion fallida: {err}"}), 400

    fecha_dt = _parse_fecha(data["fecha"])
    if not fecha_dt:
        return jsonify({
            "error": "Formato de 'fecha' invalido. Use ISO (YYYY-MM-DDTHH:MM:SS) o YYYY-MM-DD HH:MM"
        }), 400

    motivo = data["motivo"].strip()
    id_paciente = int(data["id_paciente"])
    id_doctor = int(data["id_doctor"])
    id_centro = int(data["id_centro"])

    client = build_users_client(g.raw_token)

    doctor, err = client.get_doctor(id_doctor)
    if err:
        return jsonify({"error": err[1]}), err[0]

    if (doctor.get("estado") or "ACTIVO").upper() != "ACTIVO":
        return jsonify({
            "error": "No se puede agendar la cita: el doctor esta INACTIVO"
        }), 409

    _, err = client.get_centro(id_centro)
    if err:
        return jsonify({"error": err[1]}), err[0]

    paciente, err = client.get_paciente(id_paciente)
    if err:
        return jsonify({"error": err[1]}), err[0]

    if (paciente.get("estado") or "").upper() != "ACTIVO":
        return jsonify({
            "error": "No se puede agendar la cita: el paciente no esta ACTIVO"
        }), 409

    conflicto = CitaMedica.query.filter(
        CitaMedica.id_doctor == id_doctor,
        CitaMedica.fecha == fecha_dt,
        CitaMedica.estado != "Cancelada",
    ).first()
    if conflicto:
        return jsonify({
            "error": "El doctor ya tiene una cita programada en esa fecha y hora"
        }), 409

    cita = CitaMedica(
        fecha=fecha_dt,
        motivo=motivo,
        estado="Programada",
        id_paciente=id_paciente,
        id_doctor=id_doctor,
        id_centro=id_centro,
        id_usuario_registra=g.user_id,
    )
    db.session.add(cita)
    db.session.commit()

    return jsonify({
        "message": "Cita agendada correctamente",
        "cita": cita.to_dict(),
    }), 201


@citas_bp.route("", methods=["GET"])
@token_required(allowed_roles=["admin", "medico", "secretaria", "paciente"])
def listar_citas():
    """Lista las citas permitidas para el rol y aplica los filtros recibidos."""
    query = CitaMedica.query
    
    if g.rol == "medico":
        id_doctor = getattr(g, "id_doctor", None)
        if not id_doctor:
            client = build_users_client(g.raw_token)
            doctors = client.list_doctores()
            doc_match = next((d for d in doctors if d.get("id_usuario") == g.user_id), None)
            id_doctor = doc_match["id_doctor"] if doc_match else None

        if not id_doctor:
            return jsonify({"citas": [], "total": 0}), 200
        query = query.filter(CitaMedica.id_doctor == id_doctor)

    elif g.rol == "secretaria":
        fecha_param = request.args.get("fecha")
        if fecha_param:
            try:
                day = datetime.strptime(fecha_param.strip(), "%Y-%m-%d").date()
                start_dt = datetime.combine(day, datetime.min.time())
                end_dt = datetime.combine(day, datetime.max.time())
                query = query.filter(CitaMedica.fecha.between(start_dt, end_dt))
            except ValueError:
                return jsonify({"error": "Formato de 'fecha' invalido. Use YYYY-MM-DD"}), 400

    elif g.rol == "admin":
        id_doctor = request.args.get("id_doctor", type=int)
        id_centro = request.args.get("id_centro", type=int)
        id_paciente = request.args.get("id_paciente", type=int)
        estado = request.args.get("estado")
        fecha_param = request.args.get("fecha")

        if id_doctor:
            query = query.filter(CitaMedica.id_doctor == id_doctor)
        if id_centro:
            query = query.filter(CitaMedica.id_centro == id_centro)
        if id_paciente:
            query = query.filter(CitaMedica.id_paciente == id_paciente)
        if estado:
            query = query.filter(CitaMedica.estado.ilike(estado.strip()))
        if fecha_param:
            try:
                day = datetime.strptime(fecha_param.strip(), "%Y-%m-%d").date()
                start_dt = datetime.combine(day, datetime.min.time())
                end_dt = datetime.combine(day, datetime.max.time())
                query = query.filter(CitaMedica.fecha.between(start_dt, end_dt))
            except ValueError:
                return jsonify({"error": "Formato de 'fecha' invalido. Use YYYY-MM-DD"}), 400

    elif g.rol == "paciente":
        id_paciente = getattr(g, "id_paciente", None)
        if not id_paciente:
            return jsonify({"citas": [], "total": 0}), 200
        query = query.filter(CitaMedica.id_paciente == id_paciente)

    citas = query.order_by(CitaMedica.fecha).all()

    client = build_users_client(g.raw_token)
    doctores_map = {}
    pacientes_map = {}

    try:
        doctores_map = {d["id_doctor"]: f'{d.get("nombre", "Desconocido")} {d.get("apellido", "Desconocido")}'.strip() for d in client.list_doctores()}
    except Exception:
        pass

    if g.rol in ("admin", "secretaria", "medico"):
        try:
            pacientes_map = {p["id_paciente"]: f'{p.get("nombre", "Desconocido")} {p.get("apellido", "Desconocido")}'.strip() for p in client.list_pacientes()}
        except Exception:
            pass

    elif g.rol == "paciente" and getattr(g, "id_paciente", None):
        nombre_completo = f"{getattr(g, 'nombre', '')} {getattr(g, 'apellido', '')}".strip()
        pacientes_map[g.id_paciente] = getattr(g, "nombre_completo", None) or getattr(g, "username", "Desconocido")

    resultado = []
    for cita in citas:
        cita_dict = cita.to_dict()
        cita_dict["nombre_doctor"] = doctores_map.get(cita.id_doctor, "Desconocido")
        cita_dict["nombre_paciente"] = pacientes_map.get(cita.id_paciente, "Desconocido")
        resultado.append(cita_dict)

    return jsonify({
        "citas": resultado,
        "total": len(citas),
    }), 200


@citas_bp.route("/<int:id_cita>", methods=["PUT"])
@token_required(allowed_roles=["admin", "secretaria"])
def cancelar_cita(id_cita):
    """Marca como cancelada una cita existente que aún no se haya cancelado."""
    cita = CitaMedica.query.get(id_cita)
    if not cita:
        return jsonify({"error": "Cita no encontrada"}), 404

    if cita.estado.lower() == "cancelada":
        return jsonify({"error": "La cita ya se encuentra cancelada"}), 409

    cita.estado = "Cancelada"
    db.session.commit()

    return jsonify({
        "message": "Cita cancelada correctamente",
        "cita": cita.to_dict(),
    }), 200
