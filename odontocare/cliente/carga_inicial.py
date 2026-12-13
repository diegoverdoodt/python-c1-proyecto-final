import json
import os
import sys
from datetime import datetime, timedelta

import pandas as pd
import requests

USERS_URL = os.getenv("USERS_SERVICE_URL", "http://localhost:5001")
CITAS_URL = os.getenv("CITAS_SERVICE_URL", "http://localhost:5002")
CSV_PATH = os.getenv(
    "CSV_PATH",
    os.path.join(os.path.dirname(__file__), "..", "..", "data", "datos.csv"),
)

MOTIVOS_CITA = [
    "Revision inicial y diagnostico",
    "Limpieza dental profesional",
    "Control de ortodoncia",
    "Empaste dental",
    "Valoracion de implante",
    "Endodoncia de control",
    "Blanqueamiento dental",
    "Revision periodontal",
    "Extraccion simple",
    "Ajuste de ferula de descarga",
    "Revision pediatrica dental",
    "Sellado de fisuras",
    "Radiografia panoramica y diagnostico",
    "Reemplazo de corona provisional",
    "Control postoperatorio",
]


def _fetch_active_ids(headers: dict):
    """Obtiene IDs de doctores activos, pacientes activos y centros ya registrados."""
    docs_resp = requests.get(
        f"{USERS_URL}/admin/doctores",
        params={"estado": "ACTIVO", "per_page": 100},
        headers=headers,
        timeout=10,
    )
    pacs_resp = requests.get(
        f"{USERS_URL}/admin/pacientes",
        params={"estado": "ACTIVO", "per_page": 100},
        headers=headers,
        timeout=10,
    )
    centros_resp = requests.get(
        f"{USERS_URL}/admin/centros",
        params={"per_page": 100},
        headers=headers,
        timeout=10,
    )

    active_doctor_ids = [
        d["id_doctor"] for d in docs_resp.json().get("items", [])
    ] if docs_resp.status_code == 200 else []
    active_paciente_ids = [
        p["id_paciente"] for p in pacs_resp.json().get("items", [])
    ] if pacs_resp.status_code == 200 else []
    centro_ids = [
        c["id_centro"] for c in centros_resp.json().get("items", [])
    ] if centros_resp.status_code == 200 else []

    return active_doctor_ids, active_paciente_ids, centro_ids


def main():
    """Lee el CSV, crea sus usuarios y entidades, y agenda las citas de ejemplo."""
    df = pd.read_csv(CSV_PATH, dtype=str).fillna("")
    rows = df.to_dict(orient="records")

    admin_row = next(
        (
            r
            for r in rows
            if r.get("tipo", "").strip().lower() == "usuario"
            and r.get("rol", "").strip().lower() == "admin"
        ),
        None,
    )
    if not admin_row:
        print("No se encontro ningun usuario admin en datos.csv", file=sys.stderr)
        sys.exit(1)

    login_resp = requests.post(
        f"{USERS_URL}/auth/login",
        json={
            "username": admin_row["username"].strip(),
            "password": admin_row["password"].strip(),
        },
        timeout=10,
    )
    if login_resp.status_code != 200:
        print(
            "Error en login inicial:",
            login_resp.status_code,
            login_resp.text,
            file=sys.stderr,
        )
        sys.exit(1)

    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    active_doctor_ids = []
    active_paciente_ids = []
    centro_ids = []

    for row in rows:
        tipo = (row.get("tipo") or "").strip().lower()
        if tipo == "usuario":
            if (
                (row.get("rol") or "").strip().lower() == "admin"
                and row["username"].strip() == admin_row["username"].strip()
            ):
                continue
            payload = {
                "username": row["username"].strip(),
                "password": row["password"].strip(),
                "rol": row["rol"].strip().lower(),
                "nombre": row["nombre"].strip(),
                "apellido": row["apellido"].strip(),
            }
            resp = requests.post(
                f"{USERS_URL}/admin/usuario",
                json=payload,
                headers=headers,
                timeout=10,
            )
            print(
                f"[usuario] {payload['nombre']} {payload['apellido']} ({payload['rol']}) -> {resp.status_code}"
            )

        elif tipo == "doctor":
            estado = (row.get("estado") or "ACTIVO").strip().upper()
            payload = {
                "nombre": row["nombre"].strip(),
                "apellido": row["apellido"].strip(),
                "especialidad": row["especialidad"].strip(),
                "estado": estado,
                "username": row["username"].strip(),
                "password": row["password"].strip(),
            }
            resp = requests.post(
                f"{USERS_URL}/admin/doctores",
                json=payload,
                headers=headers,
                timeout=10,
            )
            print(
                f"[doctor] {payload['nombre']} {payload['apellido']} ({estado}) -> {resp.status_code}"
            )
            if resp.status_code == 201 and estado == "ACTIVO":
                active_doctor_ids.append(resp.json()["doctor"]["id_doctor"])

        elif tipo == "paciente":
            estado = (row.get("estado") or "ACTIVO").strip().upper()
            payload = {
                "nombre": row["nombre"].strip(),
                "apellido": row["apellido"].strip(),
                "telefono": row["telefono"].strip(),
                "estado": estado,
                "username": row["username"].strip(),
                "password": row["password"].strip(),
            }
            resp = requests.post(
                f"{USERS_URL}/admin/pacientes",
                json=payload,
                headers=headers,
                timeout=10,
            )
            print(
                f"[paciente] {payload['nombre']} {payload['apellido']} ({estado}) -> {resp.status_code}"
            )
            if resp.status_code == 201 and estado == "ACTIVO":
                active_paciente_ids.append(resp.json()["paciente"]["id_paciente"])

        elif tipo == "centro":
            payload = {
                "nombre": row["nombre"].strip(),
                "direccion": row["direccion"].strip(),
                "telefono": row["telefono"].strip(),
            }
            resp = requests.post(
                f"{USERS_URL}/admin/centros",
                json=payload,
                headers=headers,
                timeout=10,
            )
            print(
                f"[centro] {payload['nombre']} ({payload['telefono']}) -> {resp.status_code}"
            )
            if resp.status_code == 201:
                centro_ids.append(resp.json()["centro"]["id_centro"])

    # Si algunos registros ya existian (409), recuperamos los IDs activos desde la API
    if not (active_doctor_ids and active_paciente_ids and centro_ids):
        active_doctor_ids, active_paciente_ids, centro_ids = _fetch_active_ids(headers)

    if not (active_doctor_ids and active_paciente_ids and centro_ids):
        print(
            "Faltan IDs activos de doctor, paciente o centro para agendar citas.",
            file=sys.stderr,
        )
        sys.exit(1)

    # Crear 15 citas distribuidas en varios dias, horas, doctores activos, pacientes activos y clinicas
    fecha_base = datetime(2026, 12, 15, 9, 0, 0)
    citas_creadas = []

    for i, motivo in enumerate(MOTIVOS_CITA):
        dia_offset = i // 3  # 3 citas por dia durante 5 dias
        hora_offset = (i % 3) * 2  # 09:00, 11:00, 13:00
        fecha_cita = fecha_base + timedelta(days=dia_offset, hours=hora_offset)

        cita_payload = {
            "fecha": fecha_cita.isoformat(),
            "motivo": motivo,
            "id_paciente": active_paciente_ids[i % len(active_paciente_ids)],
            "id_doctor": active_doctor_ids[i % len(active_doctor_ids)],
            "id_centro": centro_ids[i % len(centro_ids)],
        }
        cita_resp = requests.post(
            f"{CITAS_URL}/citas",
            json=cita_payload,
            headers=headers,
            timeout=10,
        )
        print(f"[cita {i + 1:02d}] {cita_payload['fecha']} -> {cita_resp.status_code}")
        if cita_resp.status_code == 201:
            citas_creadas.append(cita_resp.json()["cita"])

    print(f"\nTotal de citas creadas en esta ejecucion: {len(citas_creadas)}")
    print(json.dumps({"citas_creadas": citas_creadas, "total": len(citas_creadas)}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
