"""Comprobaciones de disponibilidad del sistema."""
from ..config.database import obtener_bd


def comprobar_conexion() -> None:
    obtener_bd().command("ping")
