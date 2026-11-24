"""Publica los tres indicadores juntos para cargar las tarjetas del dashboard."""
from fastapi import APIRouter

from ..services import kpis
from .comunes import a_json

router = APIRouter(tags=["KPIs"])


@router.get("/kpis")
def obtener() -> dict:
    return a_json(kpis.obtener_kpis())
