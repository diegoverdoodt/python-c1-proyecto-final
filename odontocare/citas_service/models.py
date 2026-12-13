from extensions import db


class CitaMedica(db.Model):
    __tablename__ = "citas_medicas"

    id_cita = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.DateTime, nullable=False)
    motivo = db.Column(db.String(255), nullable=False)
    estado = db.Column(db.String(30), nullable=False, default="Programada")
    id_paciente = db.Column(db.Integer, nullable=False)
    id_doctor = db.Column(db.Integer, nullable=False)
    id_centro = db.Column(db.Integer, nullable=False)
    id_usuario_registra = db.Column(db.Integer, nullable=False)

    def to_dict(self) -> dict:
        """Devuelve los campos de la cita y representa su fecha en formato ISO."""
        return {
            "id_cita": self.id_cita,
            "fecha": self.fecha.isoformat(),
            "motivo": self.motivo,
            "estado": self.estado,
            "id_paciente": self.id_paciente,
            "id_doctor": self.id_doctor,
            "id_centro": self.id_centro,
            "id_usuario_registra": self.id_usuario_registra,
        }
