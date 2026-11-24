"""Contrato de reseñas y escala de satisfacción aceptada por MongoDB."""
from typing import Annotated

from pydantic import Field, StrictBool

from .comunes import Actualizacion, Fecha, IdMongo, Modelo, Numero, RespuestaMongo, Texto

Puntuacion = Annotated[Numero, Field(ge=1, le=5)]


class ResenaCrear(Modelo):
    usuario_id: IdMongo
    evento_id: IdMongo
    puntuacion: Puntuacion
    comentario: Texto
    fecha_resena: Fecha
    verificada: StrictBool
    activo: StrictBool


class ResenaActualizar(Actualizacion):
    usuario_id: IdMongo | None = None
    evento_id: IdMongo | None = None
    puntuacion: Puntuacion | None = None
    comentario: Texto | None = None
    fecha_resena: Fecha | None = None
    verificada: StrictBool | None = None
    activo: StrictBool | None = None


class ResenaRespuesta(ResenaCrear, RespuestaMongo):
    pass
