from extensions import db
from security_hash import hash_password, verify_password


class Usuario(db.Model):
    __tablename__ = "usuarios"

    id_usuario = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.String(20), nullable=False)
    nombre = db.Column(db.String(100), nullable=False, default="")
    apellido = db.Column(db.String(100), nullable=False, default="")

    paciente = db.relationship("Paciente", back_populates="usuario", uselist=False)
    doctor = db.relationship("Doctor", back_populates="usuario", uselist=False)

    def set_password(self, raw_password: str) -> None:
        """Almacena un hash seguro de la contraseña proporcionada."""
        self.password = hash_password(raw_password)

    def check_password(self, raw_password: str) -> bool:
        """Indica si la contraseña coincide con el hash almacenado."""
        return verify_password(raw_password, self.password)

    def to_dict(self) -> dict:
        """Serializa los datos públicos del usuario en un diccionario."""
        nombre_completo = " ".join(p for p in [self.nombre, self.apellido] if p).strip()
        return {
            "id_usuario": self.id_usuario,
            "username": self.username,
            "rol": self.rol,
            "nombre": self.nombre,
            "apellido": self.apellido,
            "nombre_completo": nombre_completo,
        }


class Paciente(db.Model):
    __tablename__ = "pacientes"

    id_paciente = db.Column(db.Integer, primary_key=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuarios.id_usuario"), nullable=True)
    nombre = db.Column(db.String(100), nullable=False)
    apellido = db.Column(db.String(100), nullable=False, default="")
    telefono = db.Column(db.String(30), nullable=False)
    estado = db.Column(db.String(20), nullable=False, default="ACTIVO")

    usuario = db.relationship("Usuario", back_populates="paciente")

    def to_dict(self) -> dict:
        """Serializa los datos del paciente, incluido su usuario asociado."""
        nombre_completo = " ".join(p for p in [self.nombre, self.apellido] if p).strip()
        return {
            "id_paciente": self.id_paciente,
            "id_usuario": self.id_usuario,
            "nombre": self.nombre,
            "apellido": self.apellido,
            "nombre_completo": nombre_completo,
            "telefono": self.telefono,
            "estado": self.estado,
            "username": self.usuario.username if self.usuario else None,
        }


class Doctor(db.Model):
    __tablename__ = "doctores"

    id_doctor = db.Column(db.Integer, primary_key=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuarios.id_usuario"), nullable=True)
    nombre = db.Column(db.String(100), nullable=False)
    apellido = db.Column(db.String(100), nullable=False, default="")
    especialidad = db.Column(db.String(100), nullable=False)
    estado = db.Column(db.String(20), nullable=False, default="ACTIVO")

    usuario = db.relationship("Usuario", back_populates="doctor")

    def to_dict(self) -> dict:
        """Serializa los datos del doctor, incluido su usuario asociado."""
        nombre_completo = " ".join(p for p in [self.nombre, self.apellido] if p).strip()
        return {
            "id_doctor": self.id_doctor,
            "id_usuario": self.id_usuario,
            "nombre": self.nombre,
            "apellido": self.apellido,
            "nombre_completo": nombre_completo,
            "especialidad": self.especialidad,
            "estado": self.estado,
            "username": self.usuario.username if self.usuario else None,
        }


class CentroMedico(db.Model):
    __tablename__ = "centros_medicos"

    id_centro = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    direccion = db.Column(db.String(200), nullable=False)
    telefono = db.Column(db.String(30), nullable=False, default="")

    def to_dict(self) -> dict:
        """Serializa los datos del centro médico en un diccionario."""
        return {
            "id_centro": self.id_centro,
            "nombre": self.nombre,
            "direccion": self.direccion,
            "telefono": self.telefono,
        }

class TokenRevocado(db.Model):
    __tablename__ = "tokens_revocados"

    id = db.Column(db.Integer, primary_key=True)
    token_hash = db.Column(db.String(64), nullable=False, unique=True, index=True)
    revocado_en = db.Column(db.DateTime, default=db.func.now(), nullable=False)