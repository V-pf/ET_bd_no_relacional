"""Rutas REST de gestión de eventos."""
import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, status

from ..models.eventos import Categoria, EventoActualizar, EventoCrear, EventoRespuesta, clave_ubicacion
from ..services import crud
from ..services.reglas import validar_evento
from ..services.ubicaciones import listar_ubicaciones, validar_ubicacion_catalogo
from .comunes import Ciudad, IdRuta, Limit, NombreBusqueda, Skip

router = APIRouter(prefix="/eventos", tags=["Eventos"])
COLECCION = "eventos"


def filtros_listado(
    activo: bool | None,
    ciudad: Ciudad | None,
    categoria: Categoria | None,
    nombre: NombreBusqueda | None,
    fecha: date | None = None,
) -> dict:
    filtros = {
        "activo": activo,
        "ubicacion.ciudad_key": clave_ubicacion(ciudad) if ciudad else None,
        "categoria": categoria,
        "nombre": {"$regex": re.escape(nombre), "$options": "i"} if nombre else None,
    }
    if fecha:
        inicio = datetime.combine(fecha, time.min, tzinfo=ZoneInfo("America/Santiago"))
        filtros["fecha_evento"] = {"$gte": inicio, "$lt": inicio + timedelta(days=1)}
    return filtros


@router.get("", response_model=list[EventoRespuesta])
def listar(
    skip: Skip = 0,
    limit: Limit = 50,
    activo: bool | None = None,
    ciudad: Ciudad | None = None,
    categoria: Categoria | None = None,
    nombre: NombreBusqueda | None = None,
    fecha: date | None = None,
):
    return crud.listar(COLECCION, filtros_listado(activo, ciudad, categoria, nombre, fecha), skip, limit)


@router.get("/conteo")
def contar(
    activo: bool | None = None,
    ciudad: Ciudad | None = None,
    categoria: Categoria | None = None,
    nombre: NombreBusqueda | None = None,
    fecha: date | None = None,
) -> dict:
    return {"total": crud.contar(COLECCION, filtros_listado(activo, ciudad, categoria, nombre, fecha))}


@router.get("/catalogo-ubicaciones")
def catalogo_ubicaciones() -> list[dict]:
    return listar_ubicaciones()


@router.get("/{id}", response_model=EventoRespuesta)
def obtener(id: IdRuta):
    return crud.obtener(COLECCION, id)


@router.post("", response_model=EventoRespuesta, status_code=status.HTTP_201_CREATED)
def crear(evento: EventoCrear):
    validar_ubicacion_catalogo(evento.ubicacion)
    campos = evento.model_dump()
    campos["ubicacion"].update({
        "ciudad_key": clave_ubicacion(evento.ubicacion.ciudad),
        "region_key": clave_ubicacion(evento.ubicacion.region),
    })
    return crud.crear(COLECCION, campos, validar_evento)


@router.put("/{id}", response_model=EventoRespuesta)
def actualizar(id: IdRuta, evento: EventoActualizar):
    if evento.ubicacion is not None:
        validar_ubicacion_catalogo(evento.ubicacion)
    cambios = evento.model_dump(exclude_unset=True)
    if evento.ubicacion is not None:
        cambios["ubicacion"].update({
            "ciudad_key": clave_ubicacion(evento.ubicacion.ciudad),
            "region_key": clave_ubicacion(evento.ubicacion.region),
        })
    return crud.actualizar(COLECCION, id, cambios, validar_evento)


@router.delete("/{id}", response_model=EventoRespuesta)
def dar_de_baja(id: IdRuta):
    return crud.dar_de_baja(COLECCION, id)
