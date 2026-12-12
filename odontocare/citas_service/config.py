import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "odontocare-citas-secret")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "odontocare-jwt-secret-key")
    JWT_ALGORITHM = "HS256"
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", 
        f"sqlite:///{os.path.join(BASE_DIR, 'data', 'citas_service.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    USERS_SERVICE_URL = os.getenv("USERS_SERVICE_URL", "http://localhost:5001")

