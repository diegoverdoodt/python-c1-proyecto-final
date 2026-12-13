import datetime as dt
import sys
from pathlib import Path

import jwt
import pytest
import responses

# Rutas a los microservicios
ROOT = Path(__file__).resolve().parents[1]
USERS_DIR = str(ROOT / "odontocare" / "users_service")
CITAS_DIR = str(ROOT / "odontocare" / "citas_service")

MODULES_TO_CLEAN = [
    "app",
    "config",
    "extensions",
    "models",
    "auth_utils",
    "schemas",
    "blueprints",
    "client_users",
    "schemas"
]

def _clean_modules(active_dir: str, other_dir: str) -> None:
    """Elimina módulos cargados desde ambos servicios y prioriza active_dir en sys.path."""
    service_dirs = (
        str(Path(active_dir).resolve()),
        str(Path(other_dir).resolve()),
    )

    for path_str in (active_dir, other_dir):
        while path_str in sys.path:
            sys.path.remove(path_str)
    sys.path.insert(0, active_dir)

    for mod_name, mod in list(sys.modules.items()):
        if mod_name in MODULES_TO_CLEAN or any(
            mod_name.startswith(f"{base}.") for base in MODULES_TO_CLEAN
        ):
            sys.modules.pop(mod_name, None)
            continue

        mod_file = getattr(mod, "__file__", None)
        if mod_file:
            resolved_file = str(Path(mod_file).resolve())
            if any(resolved_file.startswith(sdir) for sdir in service_dirs):
                sys.modules.pop(mod_name, None)

def _load_users_app():
    """Importa y crea la app de users_service con SQLite en memoria."""
    _clean_modules(USERS_DIR, CITAS_DIR)
                   
    if USERS_DIR not in sys.path:
        sys.path.insert(0, USERS_DIR)

    # Limpiamos módulos compartidos por nombre si estuvieran cargados de otro servicio
    for mod in ("app", "config", "extensions", "models", "auth_utils", "schemas", "blueprints"):
        sys.modules.pop(mod, None)

    from app import create_app
    from config import Config
    from extensions import db

    class UsersTestConfig(Config):
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        JWT_SECRET_KEY = "test-jwt-secret"
        INITIAL_ADMIN_USER = "admin_clinica"
        INITIAL_ADMIN_PASS = "Admin1234!"
        INITIAL_ADMIN_NOMBRE = "Administrador"
        INITIAL_ADMIN_APELLIDO = "Principal"

    app = create_app(UsersTestConfig)
    return app, db


def _load_citas_app():
    """Importa y crea la app de citas_service con SQLite en memoria."""
    _clean_modules(CITAS_DIR, USERS_DIR)
    
    if CITAS_DIR not in sys.path:
        sys.path.insert(0, CITAS_DIR)

    for mod in ("app", "config", "extensions", "models", "auth_utils", "schemas", "blueprints", "client_users"):
        sys.modules.pop(mod, None)

    from app import create_app
    from config import Config
    from extensions import db

    class CitasTestConfig(Config):
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        JWT_SECRET_KEY = "test-jwt-secret"
        USERS_SERVICE_URL = "http://users_service:5001"

    app = create_app(CitasTestConfig)
    return app, db


def _make_jwt(id_usuario: int, username: str, rol: str, expired: bool = False) -> str:
    """Genera un JWT de prueba válido o expirado para el rol indicado."""
    now = dt.datetime.now(dt.UTC)
    exp = now - dt.timedelta(minutes=5) if expired else now + dt.timedelta(hours=2)
    payload = {
        "sub": str(id_usuario),
        "id_usuario": id_usuario,
        "username": username,
        "rol": rol,
        "iat": now,
        "exp": exp,
    }
    return jwt.encode(payload, "test-jwt-secret", algorithm="HS256")


# ==============================================================================
# 1. PRUEBAS UNITARIAS (Lógica pura: hash de contraseñas y análisis de nombres)
# ==============================================================================

def test_hash_y_verificacion_password():
    """Comprueba la generación de hashes y la verificación de contraseñas."""
    if USERS_DIR not in sys.path:
        sys.path.insert(0, USERS_DIR)
    from security_hash import hash_password, verify_password

    hashed = hash_password("MiClaveSegura123!")
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password("MiClaveSegura123!", hashed) is True
    assert verify_password("OtraClave", hashed) is False
    assert verify_password("MiClaveSegura123!", "formato_invalido") is False


def test_analizador_nombres_y_particulas():
    """Comprueba la normalización de nombres y el tratamiento de partículas."""
    if USERS_DIR not in sys.path:
        sys.path.insert(0, USERS_DIR)
    from name_analyzer import analizar_nombre_usuario

    res = analizar_nombre_usuario("  maria de la cruz ", " del valle ")
    assert res["nombre"] == "Maria de la Cruz"
    assert res["apellido"] == "Del Valle"
    assert res["nombre_completo"] == "Maria de la Cruz Del Valle"
    assert res["iniciales"] == "MDLCDV"
    assert res["tiene_nombre"] is True
    assert res["tiene_apellido"] is True

    res_junto = analizar_nombre_usuario("carlos lopez perez")
    assert res_junto["nombre"] == "Carlos"
    assert res_junto["apellido"] == "Lopez Perez"


# ==============================================================================
# 2. PRUEBAS DE API EN MEMORIA — users_service (flask.testing)
# ==============================================================================

@pytest.fixture()
def users_client():
    """Prepara un cliente de pruebas aislado para el servicio de usuarios."""
    app, db = _load_users_app()
    with app.test_client() as client:
        yield client
    with app.app_context():
        db.session.remove()
        db.drop_all()


def _login_admin(users_client) -> dict:
    """Inicia sesión con el administrador de prueba y devuelve sus cabeceras."""
    resp = users_client.post(
        "/auth/login",
        json={"username": "admin_clinica", "password": "Admin1234!"},
    )
    assert resp.status_code == 200
    token = resp.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_users_health(users_client):
    """Comprueba que el endpoint de salud identifica el servicio de usuarios."""
    r = users_client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["service"] == "users_service"


def test_login_exitoso_y_fallido(users_client):
    """Verifica el login correcto, las credenciales inválidas y el esquema."""
    r_ok = users_client.post("/auth/login", json={"username": "admin_clinica", "password": "Admin1234!"})
    assert r_ok.status_code == 200
    assert "access_token" in r_ok.get_json()

    r_bad = users_client.post("/auth/login", json={"username": "admin_clinica", "password": "wrong"})
    assert r_bad.status_code == 401

    r_schema = users_client.post("/auth/login", json={"username": "admin_clinica"})
    assert r_schema.status_code == 400


def test_sin_token_y_token_expirado_en_users(users_client):
    """Comprueba que el servicio rechaza peticiones sin token o con token expirado."""
    assert users_client.get("/admin/doctores").status_code == 401

    expired = _make_jwt(1, "admin_clinica", "admin", expired=True)
    r_exp = users_client.get("/admin/doctores", headers={"Authorization": f"Bearer {expired}"})
    assert r_exp.status_code == 401


def test_crud_y_validaciones_users_service(users_client):
    """Prueba creación, filtros, validaciones y permisos del servicio de usuarios."""
    headers = _login_admin(users_client)

    # Crear secretaria
    r_sec = users_client.post(
        "/admin/usuario",
        headers=headers,
        json={
            "username": "sec_ana",
            "password": "SecPass123!",
            "rol": "secretaria",
            "nombre": "ana",
            "apellido": "martinez",
        },
    )
    assert r_sec.status_code == 201
    assert r_sec.get_json()["usuario"]["nombre"] == "Ana"

    # Usuario duplicado -> 409
    r_dup = users_client.post(
        "/admin/usuario",
        headers=headers,
        json={
            "username": "sec_ana",
            "password": "SecPass123!",
            "rol": "secretaria",
            "nombre": "ana",
            "apellido": "martinez",
        },
    )
    assert r_dup.status_code == 409

    # Crear centro con teléfono -> 201; sin teléfono -> 400
    r_centro_bad = users_client.post(
        "/admin/centros",
        headers=headers,
        json={"nombre": "Clinica Sin Tel", "direccion": "Calle 1"},
    )
    assert r_centro_bad.status_code == 400

    r_centro = users_client.post(
        "/admin/centros",
        headers=headers,
        json={"nombre": "Clinica Norte", "direccion": "Av. Diagonal 123", "telefono": "932001122"},
    )
    assert r_centro.status_code == 201
    assert r_centro.get_json()["centro"]["telefono"] == "932001122"

    # Crear doctor ACTIVO e INACTIVO
    r_doc1 = users_client.post(
        "/admin/doctores",
        headers=headers,
        json={
            "nombre": "laura",
            "apellido": "garcia",
            "especialidad": "Ortodoncia",
            "estado": "ACTIVO",
            "username": "dr_garcia",
            "password": "DocPass123!",
        },
    )
    assert r_doc1.status_code == 201

    r_doc2 = users_client.post(
        "/admin/doctores",
        headers=headers,
        json={
            "nombre": "marcos",
            "apellido": "ruiz",
            "especialidad": "Endodoncia",
            "estado": "INACTIVO",
            "username": "dr_ruiz",
            "password": "DocPass123!",
        },
    )
    assert r_doc2.status_code == 201

    # Filtrar doctores por estado y paginación
    r_list = users_client.get("/admin/doctores?estado=ACTIVO&page=1&per_page=5", headers=headers)
    assert r_list.status_code == 200
    items = r_list.get_json()["items"]
    assert len(items) == 1
    assert items[0]["username"] == "dr_garcia"

    # Paginación inválida -> 400
    assert users_client.get("/admin/doctores?page=0&per_page=5", headers=headers).status_code == 400

    # Crear paciente y verificar RBAC (paciente no puede crear centros -> 403)
    r_pac = users_client.post(
        "/admin/pacientes",
        headers=headers,
        json={
            "nombre": "carlos",
            "apellido": "lopez",
            "telefono": "600112233",
            "estado": "ACTIVO",
            "username": "pac_lopez",
            "password": "PacPass123!",
        },
    )
    assert r_pac.status_code == 201

    r_pac_login = users_client.post("/auth/login", json={"username": "pac_lopez", "password": "PacPass123!"})
    pac_headers = {"Authorization": f"Bearer {r_pac_login.get_json()['access_token']}"}
    r_forbidden = users_client.post(
        "/admin/centros",
        headers=pac_headers,
        json={"nombre": "Ilegal", "direccion": "Calle 0", "telefono": "900000000"},
    )
    assert r_forbidden.status_code == 403

    # Análisis de usuarios
    r_analisis = users_client.get("/admin/usuarios/analisis", headers=headers)
    assert r_analisis.status_code == 200
    assert r_analisis.get_json()["total"] == 5

    # Recurso inexistente -> 404
    assert users_client.get("/admin/doctores/9999", headers=headers).status_code == 404


# ==============================================================================
# 3. PRUEBAS DE API EN MEMORIA + MOCKS HTTP — citas_service (flask.testing + responses)
# ==============================================================================

@pytest.fixture()
def citas_client():
    """Prepara un cliente de pruebas aislado para el servicio de citas."""
    app, db = _load_citas_app()
    with app.test_client() as client:
        yield client
    with app.app_context():
        db.session.remove()
        db.drop_all()


def test_citas_health(citas_client):
    """Comprueba que el endpoint de salud identifica el servicio de citas."""
    r = citas_client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["service"] == "citas_service"


@responses.activate
def test_agendar_cita_doble_reserva_y_cancelacion(citas_client):
    """Prueba la reserva, el conflicto de horario y la cancelación de citas."""
    token_admin = _make_jwt(1, "admin_clinica", "admin")
    token_sec = _make_jwt(2, "sec_ana", "secretaria")
    token_doc = _make_jwt(3, "dr_garcia", "medico")

    headers_admin = {"Authorization": f"Bearer {token_admin}"}
    headers_sec = {"Authorization": f"Bearer {token_sec}"}
    headers_doc = {"Authorization": f"Bearer {token_doc}"}

    # Mocks de comunicación REST hacia users_service
    responses.add(
        responses.GET,
        "http://users_service:5001/admin/doctores/1",
        json={"id_doctor": 1, "id_usuario": 3, "nombre": "Laura", "apellido": "Garcia", "estado": "ACTIVO"},
        status=200,
    )
    responses.add(
        responses.GET,
        "http://users_service:5001/admin/centros/1",
        json={"id_centro": 1, "nombre": "Clinica Norte", "telefono": "932001122"},
        status=200,
    )
    responses.add(
        responses.GET,
        "http://users_service:5001/admin/pacientes/1",
        json={"id_paciente": 1, "id_usuario": 4, "nombre": "Carlos", "apellido": "Lopez", "estado": "ACTIVO"},
        status=200,
    )

    payload = {
        "fecha": "2026-12-20T10:30:00",
        "motivo": "Revision general",
        "id_paciente": 1,
        "id_doctor": 1,
        "id_centro": 1,
    }

    # 1. Agendar cita -> 201
    r1 = citas_client.post("/citas", headers=headers_admin, json=payload)
    assert r1.status_code == 201
    id_cita = r1.get_json()["cita"]["id_cita"]

    # 2. Doble reserva mismo doctor y hora -> 409
    r2 = citas_client.post("/citas", headers=headers_admin, json=payload)
    assert r2.status_code == 409

    # 3. Medico no puede cancelar cita -> 403
    r_forb = citas_client.put(f"/citas/{id_cita}", headers=headers_doc)
    assert r_forb.status_code == 403

    # 4. Secretaria cancela cita -> 200
    r_cancel = citas_client.put(f"/citas/{id_cita}", headers=headers_sec)
    assert r_cancel.status_code == 200
    assert r_cancel.get_json()["cita"]["estado"] == "Cancelada"

    # 5. Doble cancelación -> 409
    r_cancel_dup = citas_client.put(f"/citas/{id_cita}", headers=headers_admin)
    assert r_cancel_dup.status_code == 409

    # 6. Tras cancelar, el horario queda libre -> 201
    r_rebook = citas_client.post("/citas", headers=headers_admin, json=payload)
    assert r_rebook.status_code == 201


@responses.activate
def test_rechaza_doctor_inactivo_y_paciente_inactivo(citas_client):
    """Comprueba que no se agenda una cita con un doctor o paciente inactivo."""
    headers_admin = {"Authorization": f"Bearer {_make_jwt(1, 'admin_clinica', 'admin')}"}

    # Doctor INACTIVO
    responses.add(
        responses.GET,
        "http://users_service:5001/admin/doctores/2",
        json={"id_doctor": 2, "nombre": "Marcos", "apellido": "Ruiz", "estado": "INACTIVO"},
        status=200,
    )
    r_doc_off = citas_client.post(
        "/citas",
        headers=headers_admin,
        json={
            "fecha": "2026-12-22T09:00:00",
            "motivo": "Prueba doctor inactivo",
            "id_paciente": 1,
            "id_doctor": 2,
            "id_centro": 1,
        },
    )
    assert r_doc_off.status_code == 409
    assert "INACTIVO" in r_doc_off.get_json()["error"]

    # Doctor ACTIVO + Centro OK + Paciente INACTIVO
    responses.add(
        responses.GET,
        "http://users_service:5001/admin/doctores/1",
        json={"id_doctor": 1, "nombre": "Laura", "apellido": "Garcia", "estado": "ACTIVO"},
        status=200,
    )
    responses.add(
        responses.GET,
        "http://users_service:5001/admin/centros/1",
        json={"id_centro": 1, "nombre": "Clinica Norte", "telefono": "932001122"},
        status=200,
    )
    responses.add(
        responses.GET,
        "http://users_service:5001/admin/pacientes/2",
        json={"id_paciente": 2, "nombre": "Pedro", "apellido": "Gomez", "estado": "INACTIVO"},
        status=200,
    )
    r_pac_off = citas_client.post(
        "/citas",
        headers=headers_admin,
        json={
            "fecha": "2026-12-22T11:00:00",
            "motivo": "Prueba paciente inactivo",
            "id_paciente": 2,
            "id_doctor": 1,
            "id_centro": 1,
        },
    )
    assert r_pac_off.status_code == 409


@responses.activate
def test_validacion_jsonschema_y_fecha_en_citas(citas_client):
    """Comprueba el rechazo de citas con datos obligatorios o fechas inválidas."""
    headers_admin = {"Authorization": f"Bearer {_make_jwt(1, 'admin_clinica', 'admin')}"}

    # Falta motivo -> 400
    r_schema = citas_client.post(
        "/citas",
        headers=headers_admin,
        json={"fecha": "2026-12-22T11:00:00", "id_paciente": 1, "id_doctor": 1, "id_centro": 1},
    )
    assert r_schema.status_code == 400

    # Fecha con formato inválido -> 400
    r_fecha = citas_client.post(
        "/citas",
        headers=headers_admin,
        json={
            "fecha": "22/12/2026",
            "motivo": "Revision",
            "id_paciente": 1,
            "id_doctor": 1,
            "id_centro": 1,
        },
    )
    assert r_fecha.status_code == 400