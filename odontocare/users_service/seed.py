from extensions import db
from models import Usuario
from name_analyzer import analizar_nombre_usuario


def ensure_initial_admin(
    username: str,
    password: str,
    nombre: str = "Administrador",
    apellido: str = "Principal",
) -> None:
    """Crea y guarda el administrador inicial únicamente si el username está libre."""
    existing = Usuario.query.filter_by(username=username).first()
    if not existing:
        analisis = analizar_nombre_usuario(nombre, apellido)
        admin = Usuario(
            username=username,
            rol="admin",
            nombre=analisis["nombre"],
            apellido=analisis["apellido"],
        )
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
