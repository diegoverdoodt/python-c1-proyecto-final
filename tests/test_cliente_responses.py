import requests
import responses


@responses.activate
def test_flujo_login_y_creacion_cita_mock():
    """Comprueba el flujo de login y creación de una cita con respuestas simuladas."""
    responses.add(
        responses.POST,
        "http://localhost:5001/auth/login",
        json={"access_token": "fake-jwt-token"},
        status=200,
    )
    responses.add(
        responses.POST,
        "http://localhost:5002/citas",
        json={
            "message": "Cita agendada correctamente",
            "cita": {
                "id_cita": 1,
                "fecha": "2026-12-15T10:30:00",
                "motivo": "Revision inicial y diagnostico",
                "estado": "Programada",
                "id_paciente": 1,
                "id_doctor": 1,
                "id_centro": 1,
                "id_usuario_registra": 1,
            },
        },
        status=201,
    )

    r_login = requests.post(
        "http://localhost:5001/auth/login",
        json={"username": "admin_clinica", "password": "Admin1234!"},
    )
    assert r_login.status_code == 200
    headers = {"Authorization": f"Bearer {r_login.json()['access_token']}"}

    r_cita = requests.post(
        "http://localhost:5002/citas",
        json={
            "fecha": "2026-12-15T10:30:00",
            "motivo": "Revision inicial y diagnostico",
            "id_paciente": 1,
            "id_doctor": 1,
            "id_centro": 1,
        },
        headers=headers,
    )
    assert r_cita.status_code == 201
    assert r_cita.json()["cita"]["estado"] == "Programada"
