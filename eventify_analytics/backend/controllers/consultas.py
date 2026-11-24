"""Valida los filtros HTTP de las consultas analíticas."""
from typing import Annotated

from fastapi import APIRouter, Query

from ..models.comunes import Correo
from ..services import consultas
from .comunes import Ciudad, IdRuta, Limit, Skip, a_json

router = APIRouter(prefix="/consultas", tags=["Consultas"])


@router.get("/compras-usuario")
def compras_usuario(correo: Correo, ciudad: Ciudad, skip: Skip = 0, limit: Limit = 50) -> dict:
    return a_json(consultas.compras_usuario(correo, ciudad, skip, limit))


@router.get("/usuarios/{usuario_id}/ciudades-con-compras")
def ciudades_usuario(usuario_id: IdRuta) -> list[str]:
    return consultas.ciudades_usuario(usuario_id)


@router.get("/usuarios/{usuario_id}/compras-por-ciudad")
def compras_usuario_por_id(
    usuario_id: IdRuta,
    ciudad: Ciudad,
    skip: Skip = 0,
    limit: Limit = 50,
) -> dict:
    return a_json(consultas.compras_usuario_por_id(usuario_id, ciudad, skip, limit))


@router.get("/gasto-por-ciudad")
def gasto_por_ciudad() -> list[dict]:
    return a_json(consultas.gasto_por_ciudad())


@router.get("/ventas-por-evento")
def ventas_por_evento(umbral: Annotated[float, Query(ge=0, le=100)] = 10) -> list[dict]:
    return a_json(consultas.ventas_por_evento(umbral))


@router.get("/eventos-tickets-baratos")
def eventos_tickets_baratos(
    ciudad: Ciudad,
    precio_max: Annotated[float, Query(ge=0, allow_inf_nan=False)] = 50000,
) -> list[dict]:
    return a_json(consultas.eventos_tickets_baratos(ciudad, precio_max))


@router.get("/ciudades")
def ciudades() -> list[str]:
    return consultas.ciudades()


@router.get("/alertas-baja-venta")
def alertas_baja_venta() -> list[dict]:
    return a_json(consultas.alertas_baja_venta())
