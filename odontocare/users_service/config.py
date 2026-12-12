import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "odontocare-secret-key-change-in-prod")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "odontocare-jwt-secret-key")
    JWT_ALGORITHM = "HS256"
    JWT_EXP_HOURS = int(os.getenv("JWT_EXP_HOURS", "8"))
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", 
        f"sqlite:///{os.path.join(BASE_DIR, 'data', 'users_service.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    INITIAL_ADMIN_USER = os.getenv("INITIAL_ADMIN_USER", "admin_clinica")
    INITIAL_ADMIN_PASS = os.getenv("INITIAL_ADMIN_PASS", "Admin1234!")
    INITIAL_ADMIN_NOMBRE = os.getenv("INITIAL_ADMIN_NOMBRE", "Administrador")
    INITIAL_ADMIN_APELLIDO = os.getenv("INITIAL_ADMIN_APELLIDO", "Principal")
