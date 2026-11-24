"""Contrato de la colección usuarios."""
from datetime import datetime
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import StrictBool, StringConstraints, field_validator

from .comunes import Actualizacion, Correo, Fecha, Modelo, RespuestaMongo, Texto

Rut = Annotated[str, StringConstraints(pattern=r"^[0-9]{7,8}$")]
Digito = Annotated[str, StringConstraints(pattern=r"^[0-9K]$")]
Rol = Literal["cliente", "administrador"]
CHILE = ZoneInfo("America/Santiago")


def fecha_nacimiento_minima(hoy):
    try:
        return hoy.replace(year=hoy.year - 125)
    except ValueError:
        return hoy.replace(year=hoy.year - 125, day=28)


class UsuarioCrear(Modelo):
    nombre: Texto
    apellido: Texto
    rut: Rut
    digito_verificador: Digito
    correo: Correo
    rol: Rol
    fecha_nacimiento: Fecha
    activo: StrictBool
    fecha_registro: Fecha

    @field_validator("fecha_nacimiento")
    @classmethod
    def validar_fecha_nacimiento(cls, valor):
        hoy = datetime.now(CHILE).date()
        if valor.date() < fecha_nacimiento_minima(hoy):
            raise ValueError("La fecha de nacimiento no puede superar los 125 años de antigüedad.")
        if valor.date() > hoy:
            raise ValueError("La fecha de nacimiento no puede estar en el futuro.")
        return valor


class UsuarioActualizar(Actualizacion):
    nombre: Texto | None = None
    apellido: Texto | None = None
    rut: Rut | None = None
    digito_verificador: Digito | None = None
    correo: Correo | None = None
    rol: Rol | None = None
    fecha_nacimiento: Fecha | None = None
    activo: StrictBool | None = None
    fecha_registro: Fecha | None = None

    @field_validator("fecha_nacimiento")
    @classmethod
    def validar_fecha_nacimiento(cls, valor):
        if valor is None:
            return valor
        hoy = datetime.now(CHILE).date()
        if valor.date() < fecha_nacimiento_minima(hoy):
            raise ValueError("La fecha de nacimiento no puede superar los 125 años de antigüedad.")
        if valor.date() > hoy:
            raise ValueError("La fecha de nacimiento no puede estar en el futuro.")
        return valor


class UsuarioRespuesta(UsuarioCrear, RespuestaMongo):
    pass
