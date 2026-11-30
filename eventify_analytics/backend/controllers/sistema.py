"""Ruta de salud de la API."""
from fastapi import APIRouter

from ..services.sistema import comprobar_conexion

router = APIRouter(tags=["Sistema"])


@router.get("/health")
def salud() -> dict:
    comprobar_conexion()
    return {"estado": "ok", "mongodb": "conectado"}
