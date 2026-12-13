import requests
from flask import current_app


class UsersServiceClient:
    def __init__(self, base_url: str, bearer_token: str):
        """Inicializa el cliente HTTP autenticado del servicio de usuarios."""
        self.base_url = base_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {bearer_token}",
            "Content-Type": "application/json",
        }

    def get_doctor(self, id_doctor: int):
        """Consulta un doctor y devuelve sus datos o un error HTTP traducido."""
        resp = requests.get(
            f"{self.base_url}/admin/doctores/{id_doctor}",
            headers=self.headers,
            timeout=5,
        )
        if resp.status_code == 404:
            return None, (404, f"El doctor con id {id_doctor} no existe")
        if resp.status_code != 200:
            return None, (502, "Error al consultar el servicio de doctores")
        return resp.json(), None

    def get_centro(self, id_centro: int):
        """Consulta un centro médico y devuelve sus datos o un error HTTP traducido."""
        resp = requests.get(
            f"{self.base_url}/admin/centros/{id_centro}",
            headers=self.headers,
            timeout=5,
        )
        if resp.status_code == 404:
            return None, (404, f"El centro medico con id {id_centro} no existe")
        if resp.status_code != 200:
            return None, (502, "Error al consultar el servicio de centros medicos")
        return resp.json(), None

    def get_paciente(self, id_paciente: int):
        """Consulta un paciente y devuelve sus datos o un error HTTP traducido."""
        resp = requests.get(
            f"{self.base_url}/admin/pacientes/{id_paciente}",
            headers=self.headers,
            timeout=5,
        )
        if resp.status_code == 404:
            return None, (404, f"El paciente con id {id_paciente} no existe")
        if resp.status_code != 200:
            return None, (502, "Error al consultar el servicio de pacientes")
        return resp.json(), None

    def list_doctores(self):
        """Solicita hasta 100 doctores; devuelve una lista vacía si la respuesta no es 200."""
        resp = requests.get(
            f"{self.base_url}/admin/doctores?per_page=100",
            headers=self.headers,
            timeout=5,
        )
        return resp.json().get("items", []) if resp.status_code == 200 else []

    def list_pacientes(self):
        """Solicita hasta 100 pacientes; devuelve una lista vacía si la respuesta no es 200."""
        resp = requests.get(
            f"{self.base_url}/admin/pacientes?per_page=100",
            headers=self.headers,
            timeout=5,
        )
        return resp.json().get("items", []) if resp.status_code == 200 else []


def build_users_client(bearer_token: str) -> UsersServiceClient:
    """Crea un cliente del servicio de usuarios con la URL configurada."""
    return UsersServiceClient(current_app.config["USERS_SERVICE_URL"], bearer_token)

