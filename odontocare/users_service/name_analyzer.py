import re

PARTICULAS = {"de", "del", "la", "las", "los", "y", "van", "von", "da", "das", "dos"}


def normalizar_texto(texto: str) -> str:
    """Reduce espacios repetidos y capitaliza palabras, salvo partículas internas."""
    limpio = re.sub(r"\s+", " ", (texto or "").strip())
    if not limpio:
        return ""
    palabras = limpio.lower().split(" ")
    resultado = []
    for idx, palabra in enumerate(palabras):
        if idx > 0 and palabra in PARTICULAS:
            resultado.append(palabra)
        else:
            resultado.append(palabra.capitalize())
    return " ".join(resultado)


def analizar_nombre_usuario(nombre_raw: str | None, apellido_raw: str | None = None) -> dict:
    """Normaliza nombre y apellido; si falta el apellido, intenta separarlo del nombre."""
    nombre_limpio = normalizar_texto(nombre_raw or "")
    apellido_limpio = normalizar_texto(apellido_raw or "")

    if apellido_raw is not None and apellido_limpio:
        nombre_final = nombre_limpio
        apellido_final = apellido_limpio
    else:
        partes = nombre_limpio.split(" ") if nombre_limpio else []
        if len(partes) >= 3:
            nombre_final = " ".join(partes[:-2])
            apellido_final = " ".join(partes[-2:])
        elif len(partes) == 2:
            nombre_final = partes[0]
            apellido_final = partes[1]
        else:
            nombre_final = partes[0] if partes else ""
            apellido_final = ""

    nombre_completo = " ".join(p for p in [nombre_final, apellido_final] if p)
    iniciales = "".join(p[0] for p in nombre_completo.split(" ") if p).upper()

    return {
        "nombre": nombre_final,
        "apellido": apellido_final,
        "nombre_completo": nombre_completo,
        "iniciales": iniciales,
        "tiene_nombre": bool(nombre_final),
        "tiene_apellido": bool(apellido_final),
    }
