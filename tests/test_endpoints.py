import requests

BASE_USERS = "http://localhost:5001"
BASE_CITAS = "http://localhost:5002"


def run_demo_tests():
    """Ejecuta una demostración manual del flujo principal de la API."""
    # 1. Login -> POST http://localhost:5001/auth/login
    login_body = {"username": "admin_clinica", "password": "Admin1234!"}
    r_login = requests.post(f"{BASE_USERS}/auth/login", json=login_body)
    print("POST /auth/login | body:", login_body, "| status:", r_login.status_code)
    token = r_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Crear centro -> POST http://localhost:5001/admin/centros
    centro_body = {
        "nombre": "Clinica Sur",
        "direccion": "Calle Mayor 45",
        "telefono": "915550101",
    }
    r_centro = requests.post(f"{BASE_USERS}/admin/centros", json=centro_body, headers=headers)
    print("POST /admin/centros | body:", centro_body, "| status:", r_centro.status_code)
    id_centro = r_centro.json()["centro"]["id_centro"]

    # 3. Crear doctor -> POST http://localhost:5001/admin/doctores
    doctor_body = {
        "nombre": "Marcos",
        "apellido": "Ruiz",
        "especialidad": "Endodoncia",
        "estado": "ACTIVO",
        "username": "dr_ruiz",
        "password": "DocPass123!",
    }
    r_doc = requests.post(f"{BASE_USERS}/admin/doctores", json=doctor_body, headers=headers)
    print("POST /admin/doctores | body:", doctor_body, "| status:", r_doc.status_code)
    id_doctor = r_doc.json()["doctor"]["id_doctor"]

    # 4. Crear paciente -> POST http://localhost:5001/admin/pacientes
    pac_body = {
        "nombre": "Ana",
        "apellido": "Torres",
        "telefono": "611223344",
        "estado": "ACTIVO",
        "username": "pac_torres",
        "password": "PacPass123!",
    }
    r_pac = requests.post(f"{BASE_USERS}/admin/pacientes", json=pac_body, headers=headers)
    print("POST /admin/pacientes | body:", pac_body, "| status:", r_pac.status_code)
    id_paciente = r_pac.json()["paciente"]["id_paciente"]

    # 5. Consultar analisis de usuarios -> GET http://localhost:5001/admin/usuarios/analisis
    r_analisis = requests.get(f"{BASE_USERS}/admin/usuarios/analisis", headers=headers)
    print("GET /admin/usuarios/analisis | status:", r_analisis.status_code, "| data:", r_analisis.json())

    # 6. Agendar cita -> POST http://localhost:5002/citas
    cita_body = {
        "fecha": "2026-12-16T11:00:00",
        "motivo": "Empaste dental",
        "id_paciente": id_paciente,
        "id_doctor": id_doctor,
        "id_centro": id_centro,
    }
    r_cita = requests.post(f"{BASE_CITAS}/citas", json=cita_body, headers=headers)
    print("POST /citas | body:", cita_body, "| status:", r_cita.status_code)
    id_cita = r_cita.json()["cita"]["id_cita"]

    # 7. Listar citas filtradas -> GET http://localhost:5002/citas?fecha=2026-12-16
    r_list = requests.get(f"{BASE_CITAS}/citas", params={"fecha": "2026-12-16"}, headers=headers)
    print("GET /citas?fecha=2026-12-16 | status:", r_list.status_code, "| data:", r_list.json())

    # 8. Cancelar cita -> PUT http://localhost:5002/citas/<id>
    r_cancel = requests.put(f"{BASE_CITAS}/citas/{id_cita}", headers=headers)
    print(f"PUT /citas/{id_cita} | status:", r_cancel.status_code, "| data:", r_cancel.json())


if __name__ == "__main__":
    run_demo_tests()
