import hashlib
import hmac
import os


def hash_password(raw_password: str, iterations: int = 120_000) -> str:
    """Deriva un hash PBKDF2-SHA256 con sal aleatoria e incluye sus parámetros."""
    salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        raw_password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()
    return f"pbkdf2_sha256${iterations}${salt}${dk}"


def verify_password(raw_password: str, stored_hash: str) -> bool:
    """Compara la contraseña con el hash guardado; devuelve False si el formato falla."""
    try:
        algo, iter_str, salt, expected_hex = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            raw_password.encode("utf-8"),
            salt.encode("utf-8"),
            iterations,
        ).hex()
        return hmac.compare_digest(dk, expected_hex)
    except (ValueError, TypeError):
        return False