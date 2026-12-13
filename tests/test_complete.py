import time

import pytest
import requests

USERS_URL = "http://localhost:5001"
CITAS_URL = "http://localhost:5002"


def _login(username: str, password: str) -> dict:
    """Inicia sesión en el servicio de usuarios y devuelve cabeceras Bearer."""
    resp = requests.post(
        f"{USERS_URL}/auth/login",
        json={"username": username, "password": password},
        timeout=5,
    )
    assert resp.status_code == 200, f"Fallo login para {username}: {resp.text}"
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


@pytest.fixture(scope="module")
def admin_headers():
    """Proporciona las cabeceras autenticadas del administrador de pruebas."""
    return _login("admin_clinica", "Admin1234!")


@pytest.fixture(scope="module")
def entorno_prueba(admin_headers):
    """Crea entidades aisladas con sufijo unico para poder ejecutar pytest repetidas veces."""
    suf = str(int(time.time()))[-6:]

    # Secretaria
    r_sec = requests.post(
        f"{USERS_URL}/admin/usuario",
        headers=admin_headers,
        json={
            "username": f"sec_test_{suf}",
            "password": "SecPass123!",
            "rol": "secretaria",
            "nombre": "maria de la cruz",
            "apellido": "del valle",
        },
        timeout=5,
    )
    assert r_sec.status_code == 201

    # Centro medico con telefono
    r_centro = requests.post(
        f"{USERS_URL}/admin/centros",
        headers=admin_headers,
        json={
            "nombre": f"Clinica Test {suf}",
            "direccion": "Calle Prueba 100",
            "telefono": "910998877",
        },
        timeout=5,
    )
    assert r_centro.status_code == 201

    # Doctor ACTIVO
    r_doc_ok = requests.post(
        f"{USERS_URL}/admin/doctores",
        headers=admin_headers,
        json={
            "nombre": "elena",
            "apellido": "navas",
            "especialidad": "Ortodoncia",
            "estado": "ACTIVO",
            "username": f"doc_ok_{suf}",
            "password": "DocPass123!",
        },
        timeout=5,
    )
    assert r_doc_ok.status_code == 201

    # Doctor INACTIVO
    r_doc_off = requests.post(
        f"{USERS_URL}/admin/doctores",
        headers=admin_headers,
        json={
            "nombre": "roberto",
            "apellido": "vega",
            "especialidad": "Endodoncia",
            "estado": "INACTIVO",
            "username": f"doc_off_{suf}",
            "password": "DocPass123!",
        },
        timeout=5,
    )
    assert r_doc_off.status_code == 201

    # Paciente ACTIVO
    r_pac_ok = requests.post(
        f"{USERS_URL}/admin/pacientes",
        headers=admin_headers,
        json={
            "nombre": "miguel",
            "apellido": "solis",
            "telefono": "699111222",
            "estado": "ACTIVO",
            "username": f"pac_ok_{suf}",
            "password": "PacPass123!",
        },
        timeout=5,
    )
    assert r_pac_ok.status_code == 201

    # Paciente INACTIVO
    r_pac_off = requests.post(
        f"{USERS_URL}/admin/pacientes",
        headers=admin_headers,
        json={
            "nombre": "nuria",
            "apellido": "campos",
            "telefono": "699333444",
            "estado": "INACTIVO",
            "username": f"pac_off_{suf}",
            "password": "PacPass123!",
        },
        timeout=5,
    )
    assert r_pac_off.status_code == 201

    return {
        "suf": suf,
        "sec_headers": _login(f"sec_test_{suf}", "SecPass123!"),
        "doc_headers": _login(f"doc_ok_{suf}", "DocPass123!"),
        "pac_headers": _login(f"pac_ok_{suf}", "PacPass123!"),
        "centro": r_centro.json()["centro"],
        "doc_ok": r_doc_ok.json()["doctor"],
        "doc_off": r_doc_off.json()["doctor"],
        "pac_ok": r_pac_ok.json()["paciente"],
        "pac_off": r_pac_off.json()["paciente"],
        "sec_data": r_sec.json(),
    }


def test_healthchecks():
    """Comprueba que ambos microservicios responden en sus endpoints de salud."""
    assert requests.get(f"{USERS_URL}/health", timeout=5).status_code == 200
    assert requests.get(f"{CITAS_URL}/health", timeout=5).status_code == 200


def test_seguridad_sin_token_y_token_invalido():
    """Comprueba que las APIs rechazan solicitudes sin token o con token inválido."""
    r_no_token = requests.get(f"{USERS_URL}/admin/doctores", timeout=5)
    assert r_no_token.status_code == 401

    r_bad_token = requests.get(
        f"{CITAS_URL}/citas",
        headers={"Authorization": "Bearer token.invalido.123"},
        timeout=5,
    )
    assert r_bad_token.status_code == 401


def test_normalizacion_nombre_y_apellido(entorno_prueba, admin_headers):
    """Verifica la normalización de nombres en creación y consulta de usuarios."""
    sec_user = entorno_prueba["sec_data"]["usuario"]
    assert sec_user["nombre"] == "Maria de la Cruz"
    assert sec_user["apellido"] == "Del Valle"

    r_analisis = requests.get(
        f"{USERS_URL}/admin/usuarios/analisis",
        headers=admin_headers,
        timeout=5,
    )
    assert r_analisis.status_code == 200
    usuarios = r_analisis.json()["usuarios"]
    match = next((u for u in usuarios if u["username"] == sec_user["username"]), None)
    assert match is not None
    assert match["nombre"] == "Maria de la Cruz"
    assert match["apellido"] == "Del Valle"


def test_validacion_jsonschema_centro_sin_telefono(admin_headers):
    """Comprueba que no se crea un centro sin el teléfono obligatorio."""
    resp = requests.post(
        f"{USERS_URL}/admin/centros",
        headers=admin_headers,
        json={"nombre": "Clinica Incompleta", "direccion": "Calle Sin Tel 1"},
        timeout=5,
    )
    assert resp.status_code == 400


def test_control_de_roles_acceso_denegado(entorno_prueba):
    """Comprueba que un paciente no puede realizar operaciones administrativas."""
    own_profile = requests.get(
        f"{USERS_URL}/admin/pacientes/{entorno_prueba['pac_ok']['id_paciente']}",
        headers=entorno_prueba["pac_headers"],
        timeout=5,
    )
    assert own_profile.status_code == 200

    other_profile = requests.get(
        f"{USERS_URL}/admin/pacientes/{entorno_prueba['pac_off']['id_paciente']}",
        headers=entorno_prueba["pac_headers"],
        timeout=5,
    )
    assert other_profile.status_code == 403

    # Paciente no puede crear centros ni doctores
    r_pac = requests.post(
        f"{USERS_URL}/admin/centros",
        headers=entorno_prueba["pac_headers"],
        json={"nombre": "Clinica Ilegal", "direccion": "Calle 0", "telefono": "900000000"},
        timeout=5,
    )
    assert r_pac.status_code == 403


def test_paginacion_y_filtros_doctores_y_pacientes(admin_headers):
    """Verifica los filtros por estado y la paginación de doctores y pacientes."""
    r_docs = requests.get(
        f"{USERS_URL}/admin/doctores",
        params={"estado": "ACTIVO", "page": 1, "per_page": 5},
        headers=admin_headers,
        timeout=5,
    )
    assert r_docs.status_code == 200
    body = r_docs.json()
    assert len(body["items"]) <= 5
    assert all(d["estado"] == "ACTIVO" for d in body["items"])

    r_pacs = requests.get(
        f"{USERS_URL}/admin/pacientes",
        params={"estado": "INACTIVO", "per_page": 50},
        headers=admin_headers,
        timeout=5,
    )
    assert r_pacs.status_code == 200
    assert all(p["estado"] == "INACTIVO" for p in r_pacs.json()["items"])


def test_rechaza_cita_con_doctor_o_paciente_inactivo(entorno_prueba, admin_headers):
    """Verifica el rechazo de reservas con un doctor o paciente inactivo."""
    # Doctor inactivo -> 409
    r_doc_off = requests.post(
        f"{CITAS_URL}/citas",
        headers=admin_headers,
        json={
            "fecha": "2027-01-10T10:00:00",
            "motivo": "Prueba doctor inactivo",
            "id_paciente": entorno_prueba["pac_ok"]["id_paciente"],
            "id_doctor": entorno_prueba["doc_off"]["id_doctor"],
            "id_centro": entorno_prueba["centro"]["id_centro"],
        },
        timeout=5,
    )
    assert r_doc_off.status_code == 409

    # Paciente inactivo -> 409
    r_pac_off = requests.post(
        f"{CITAS_URL}/citas",
        headers=admin_headers,
        json={
            "fecha": "2027-01-10T11:00:00",
            "motivo": "Prueba paciente inactivo",
            "id_paciente": entorno_prueba["pac_off"]["id_paciente"],
            "id_doctor": entorno_prueba["doc_ok"]["id_doctor"],
            "id_centro": entorno_prueba["centro"]["id_centro"],
        },
        timeout=5,
    )
    assert r_pac_off.status_code == 409


def test_ciclo_completo_cita_doble_reserva_roles_y_cancelacion(entorno_prueba, admin_headers):
    """Prueba el ciclo de una cita, sus permisos, conflictos y cancelación."""
    fecha_slot = "2027-02-15T10:30:00"
    payload = {
        "fecha": fecha_slot,
        "motivo": "Revision completa de prueba",
        "id_paciente": entorno_prueba["pac_ok"]["id_paciente"],
        "id_doctor": entorno_prueba["doc_ok"]["id_doctor"],
        "id_centro": entorno_prueba["centro"]["id_centro"],
    }

    # 1. Paciente agenda su propia cita -> 201
    r_create = requests.post(
        f"{CITAS_URL}/citas",
        headers=entorno_prueba["pac_headers"],
        json=payload,
        timeout=5,
    )
    assert r_create.status_code == 201
    id_cita = r_create.json()["cita"]["id_cita"]

    # 2. Doble reserva mismo doctor y hora -> 409
    r_dup = requests.post(
        f"{CITAS_URL}/citas",
        headers=admin_headers,
        json=payload,
        timeout=5,
    )
    assert r_dup.status_code == 409

    # 3. Medico solo ve sus propias citas
    r_doc_list = requests.get(
        f"{CITAS_URL}/citas",
        headers=entorno_prueba["doc_headers"],
        timeout=5,
    )
    assert r_doc_list.status_code == 200
    citas_doc = r_doc_list.json()["citas"]
    assert len(citas_doc) >= 1
    assert all(c["id_doctor"] == entorno_prueba["doc_ok"]["id_doctor"] for c in citas_doc)

    # 4. Secretaria filtra por fecha (y falla con fecha mal formada -> 400)
    r_sec_ok = requests.get(
        f"{CITAS_URL}/citas",
        params={"fecha": "2027-02-15"},
        headers=entorno_prueba["sec_headers"],
        timeout=5,
    )
    assert r_sec_ok.status_code == 200
    assert any(c["id_cita"] == id_cita for c in r_sec_ok.json()["citas"])

    r_sec_bad = requests.get(
        f"{CITAS_URL}/citas",
        params={"fecha": "15/02/2027"},
        headers=entorno_prueba["sec_headers"],
        timeout=5,
    )
    assert r_sec_bad.status_code == 400

    # 5. Medico NO puede cancelar cita -> 403
    r_doc_cancel = requests.put(
        f"{CITAS_URL}/citas/{id_cita}",
        headers=entorno_prueba["doc_headers"],
        timeout=5,
    )
    assert r_doc_cancel.status_code == 403

    # 6. Secretaria cancela la cita -> 200
    r_cancel = requests.put(
        f"{CITAS_URL}/citas/{id_cita}",
        headers=entorno_prueba["sec_headers"],
        timeout=5,
    )
    assert r_cancel.status_code == 200
    assert r_cancel.json()["cita"]["estado"] == "Cancelada"

    # 7. Doble cancelacion -> 409
    r_cancel_dup = requests.put(
        f"{CITAS_URL}/citas/{id_cita}",
        headers=admin_headers,
        timeout=5,
    )
    assert r_cancel_dup.status_code == 409

    # 8. Tras cancelar, el mismo horario vuelve a quedar disponible -> 201
    r_rebook = requests.post(
        f"{CITAS_URL}/citas",
        headers=admin_headers,
        json=payload,
        timeout=5,
    )
    assert r_rebook.status_code == 201
