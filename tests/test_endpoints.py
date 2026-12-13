from datetime import datetime, timedelta
from uuid import uuid4

import requests

BASE_USERS = "http://localhost:5001"
BASE_CITAS = "http://localhost:5002"


def test_endpoints():
    """Comprueba el flujo integrado de creación, consulta y cancelación de una cita."""
    suffix = uuid4().hex[:8]
    login_response = requests.post(
        f"{BASE_USERS}/auth/login",
        json={"username": "admin_clinica", "password": "Admin1234!"},
        timeout=5,
    )
    assert login_response.status_code == 200, login_response.text
    headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}

    center_response = requests.post(
        f"{BASE_USERS}/admin/centros",
        json={
            "nombre": f"Clinica Demo {suffix}",
            "direccion": "Calle de prueba 1",
            "telefono": "900000001",
        },
        headers=headers,
        timeout=5,
    )
    assert center_response.status_code == 201, center_response.text
    center_id = center_response.json()["centro"]["id_centro"]

    doctor_response = requests.post(
        f"{BASE_USERS}/admin/doctores",
        json={
            "nombre": "Marcos",
            "apellido": "Ruiz",
            "especialidad": "Endodoncia",
            "estado": "ACTIVO",
            "username": f"doctor_demo_{suffix}",
            "password": "DocPass123!",
        },
        headers=headers,
        timeout=5,
    )
    assert doctor_response.status_code == 201, doctor_response.text
    doctor_id = doctor_response.json()["doctor"]["id_doctor"]

    patient_response = requests.post(
        f"{BASE_USERS}/admin/pacientes",
        json={
            "nombre": "Ana",
            "apellido": "Torres",
            "telefono": "611223344",
            "estado": "ACTIVO",
            "username": f"patient_demo_{suffix}",
            "password": "PacPass123!",
        },
        headers=headers,
        timeout=5,
    )
    assert patient_response.status_code == 201, patient_response.text
    patient_id = patient_response.json()["paciente"]["id_paciente"]

    analysis_response = requests.get(
        f"{BASE_USERS}/admin/usuarios/analisis",
        headers=headers,
        timeout=5,
    )
    assert analysis_response.status_code == 200, analysis_response.text
    assert any(
        user["username"] == f"doctor_demo_{suffix}"
        for user in analysis_response.json()["usuarios"]
    )

    appointment_date = (
        datetime.now().replace(hour=11, minute=0, second=0, microsecond=0)
        + timedelta(days=1)
    )
    appointment_response = requests.post(
        f"{BASE_CITAS}/citas",
        json={
            "fecha": appointment_date.isoformat(),
            "motivo": "Empaste dental",
            "id_paciente": patient_id,
            "id_doctor": doctor_id,
            "id_centro": center_id,
        },
        headers=headers,
        timeout=5,
    )
    assert appointment_response.status_code == 201, appointment_response.text
    appointment_id = appointment_response.json()["cita"]["id_cita"]

    list_response = requests.get(
        f"{BASE_CITAS}/citas",
        params={"fecha": appointment_date.strftime("%Y-%m-%d")},
        headers=headers,
        timeout=5,
    )
    assert list_response.status_code == 200, list_response.text
    assert any(
        appointment["id_cita"] == appointment_id
        for appointment in list_response.json()["citas"]
    )

    cancel_response = requests.put(
        f"{BASE_CITAS}/citas/{appointment_id}",
        headers=headers,
        timeout=5,
    )
    assert cancel_response.status_code == 200, cancel_response.text
    assert cancel_response.json()["cita"]["estado"] == "Cancelada"


if __name__ == "__main__":
    test_endpoints()
    print("Prueba de integración completada correctamente.")
