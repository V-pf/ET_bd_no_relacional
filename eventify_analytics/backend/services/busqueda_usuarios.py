"""Campos normalizados para buscar usuarios mediante índices de prefijo."""
import re
import unicodedata


def normalizar_texto(valor: str) -> str:
    descompuesto = unicodedata.normalize("NFKD", valor)
    sin_acentos = "".join(caracter for caracter in descompuesto if not unicodedata.combining(caracter))
    return re.sub(r"\s+", " ", sin_acentos).strip().lower()


def normalizar_rut(rut: str, digito_verificador: str = "") -> str:
    return re.sub(r"[^0-9kK]", "", f"{rut}{digito_verificador}").casefold()


def campos_busqueda(usuario: dict) -> dict[str, str]:
    nombre = usuario["nombre"]
    apellido = usuario["apellido"]
    return {
        "nombre_busqueda": normalizar_texto(nombre),
        "apellido_busqueda": normalizar_texto(apellido),
        "nombre_completo_busqueda": normalizar_texto(f"{nombre} {apellido}"),
        "correo_busqueda": normalizar_texto(usuario["correo"]),
        "rut_busqueda": normalizar_rut(usuario["rut"], usuario["digito_verificador"]),
    }
