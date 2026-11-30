"""Persistencia compartida de usuarios y eventos."""
from collections.abc import Callable

from bson import ObjectId
from pymongo import ReturnDocument

from ..config.database import obtener_bd
from .errores import Conflicto, NoEncontrado


def listar(nombre: str, filtros: dict, skip: int, limit: int) -> list[dict]:
    """Ordena por un identificador único para hacer estable la paginación."""
    consulta = _consulta(filtros)
    return list(obtener_bd()[nombre].find(consulta).sort("_id", 1).skip(skip).limit(limit))


def contar(nombre: str, filtros: dict) -> int:
    """Cuenta los registros con los mismos filtros que usa el listado."""
    return obtener_bd()[nombre].count_documents(_consulta(filtros))


def _consulta(filtros: dict) -> dict:
    return {campo: valor for campo, valor in filtros.items() if valor is not None}


def obtener(nombre: str, id: str) -> dict:
    documento = obtener_bd()[nombre].find_one({"_id": ObjectId(id)})
    if documento is None:
        raise NoEncontrado("El registro solicitado no existe.")
    return documento


def crear(nombre: str, campos: dict, validar: Callable[[dict], None]) -> dict:
    validar(campos)
    obtener_bd()[nombre].insert_one(campos)
    return campos


def actualizar(
    nombre: str,
    id: str,
    cambios: dict,
    validar: Callable[[dict], None],
    preparar: Callable[[dict, dict], dict] | None = None,
) -> dict:
    """Valida el estado combinado y evita guardar sobre una edición concurrente."""
    anterior = obtener(nombre, id)
    if not cambios:
        return anterior
    if preparar:
        cambios = preparar(anterior, cambios)
    validar({**anterior, **cambios})
    filtro = {campo: {"$eq": valor} for campo, valor in anterior.items()}
    actualizado = obtener_bd()[nombre].find_one_and_update(
        filtro, {"$set": cambios}, return_document=ReturnDocument.AFTER,
    )
    if actualizado is None:
        raise Conflicto("El registro cambió durante la edición. Recarga y vuelve a intentarlo.")
    return actualizado


def dar_de_baja(nombre: str, id: str) -> dict:
    """Conserva el ObjectId al que siguen apuntando órdenes y reseñas."""
    documento = obtener_bd()[nombre].find_one_and_update(
        {"_id": ObjectId(id)}, {"$set": {"activo": False}},
        return_document=ReturnDocument.AFTER,
    )
    if documento is None:
        raise NoEncontrado("El registro solicitado no existe.")
    return documento
