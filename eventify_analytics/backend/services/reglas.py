"""Reglas que dependen de más de un campo, también en un PUT parcial."""
from itertools import cycle

from bson.decimal128 import Decimal128
from bson import ObjectId

from ..config.database import obtener_bd
from ..models.comunes import en_utc
from .busqueda_usuarios import normalizar_rut
from .errores import DatosInvalidos


def calcular_digito_verificador(rut: str) -> str:
    """Aplica los factores 2 a 7 de derecha a izquierda según el script."""
    total = sum(int(digito) * factor for digito, factor in zip(reversed(rut), cycle(range(2, 8))))
    resto = 11 - total % 11
    return {11: "0", 10: "K"}.get(resto, str(resto))


def validar_usuario(usuario: dict, id_excluir: str | None = None) -> None:
    if usuario["digito_verificador"] != calcular_digito_verificador(usuario["rut"]):
        raise DatosInvalidos("El dígito verificador no corresponde al RUT ingresado.")
    filtro = {"rut_busqueda": normalizar_rut(usuario["rut"], usuario["digito_verificador"])}
    if id_excluir:
        filtro["_id"] = {"$ne": ObjectId(id_excluir)}
    if obtener_bd().usuarios.find_one(filtro, {"_id": 1}) is not None:
        raise DatosInvalidos("Ya existe un usuario con ese RUT.")


def validar_evento(evento: dict) -> None:
    if en_utc(evento["fecha_fin_venta"]) > en_utc(evento["fecha_evento"]):
        raise DatosInvalidos("El fin de venta debe ser anterior o igual a la fecha del evento.")
    for ticket in evento["tickets_disponibles"]:
        disponible = ticket["stock_disponible"]
        inicial = ticket["stock_inicial"]
        disponible = disponible.to_decimal() if isinstance(disponible, Decimal128) else disponible
        inicial = inicial.to_decimal() if isinstance(inicial, Decimal128) else inicial
        if disponible > inicial:
            raise DatosInvalidos(f"El stock disponible de '{ticket['tipo']}' supera su stock inicial.")
