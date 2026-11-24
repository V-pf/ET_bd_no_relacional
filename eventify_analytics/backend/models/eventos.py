"""Contrato de eventos, incluida la ubicación y los tickets embebidos."""
import re
import unicodedata
from typing import Annotated, Literal

from bson.decimal128 import Decimal128
from pydantic import BeforeValidator, Field, StrictBool, StrictInt, field_validator, model_validator

from .comunes import (
    Actualizacion, AlMenosUno, Fecha, Modelo, NoNegativo, Numero,
    RespuestaMongo, Texto,
)

Categoria = Literal["concierto", "festival", "teatro", "conferencia"]


def clave_ubicacion(valor: str) -> str:
    """Clave para comparar ciudades y regiones sin formato ni acentos."""
    descompuesto = unicodedata.normalize("NFKD", valor)
    sin_acentos = "".join(caracter for caracter in descompuesto if not unicodedata.combining(caracter))
    return "".join(re.findall(r"[a-zA-Z0-9]+", sin_acentos)).casefold()


def formato_ubicacion_nueva(valor: str) -> str:
    """Almacena los nombres nuevos sin espacios, guiones, puntos ni símbolos."""
    descompuesto = unicodedata.normalize("NFKD", valor)
    sin_acentos = "".join(caracter for caracter in descompuesto if not unicodedata.combining(caracter))
    palabras = re.findall(r"[a-zA-Z0-9]+", sin_acentos)
    return "".join(palabra.capitalize() for palabra in palabras)


def capacidad_entera(valor):
    """Normaliza capacidades BSON float/Decimal128 que representan enteros."""
    if isinstance(valor, Decimal128):
        decimal = valor.to_decimal()
        if not decimal.is_finite() or decimal != decimal.to_integral_value():
            raise ValueError("La capacidad debe ser un número entero positivo.")
        return int(decimal)
    if isinstance(valor, float):
        if not valor.is_integer():
            raise ValueError("La capacidad debe ser un número entero positivo.")
        return int(valor)
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError("La capacidad debe ser un número entero positivo.")
    return valor


class Coordenadas(Modelo):
    lat: Numero
    lon: Numero

    @field_validator("lat")
    @classmethod
    def validar_latitud(cls, valor: int | float) -> int | float:
        if not -90 <= valor <= 90:
            raise ValueError("La latitud debe estar entre -90 y 90.")
        return valor

    @field_validator("lon")
    @classmethod
    def validar_longitud(cls, valor: int | float) -> int | float:
        if not -180 <= valor <= 180:
            raise ValueError("La longitud debe estar entre -180 y 180.")
        return valor


Capacidad = Annotated[StrictInt, BeforeValidator(capacidad_entera), Field(ge=1, le=2**63 - 1)]


class Ubicacion(Modelo):
    calle: Texto
    ciudad: Texto
    region: Texto
    ciudad_key: str | None = Field(default=None, exclude=True)
    region_key: str | None = Field(default=None, exclude=True)
    capacidad: Capacidad
    coordenadas: Coordenadas | None = None
    ciudad_nueva: StrictBool = Field(default=False, exclude=True)
    region_nueva: StrictBool = Field(default=False, exclude=True)

    @field_validator("ciudad", mode="before")
    @classmethod
    def normalizar_ciudad(cls, valor: str) -> str:
        if isinstance(valor, str):
            return " ".join(valor.split()).title()
        return valor

    @model_validator(mode="after")
    def normalizar_nombres_nuevos(self):
        if self.ciudad_nueva:
            self.ciudad = formato_ubicacion_nueva(self.ciudad)
            if not self.ciudad:
                raise ValueError("Ingresa un nombre de ciudad con letras o números.")
        if self.region_nueva:
            self.region = formato_ubicacion_nueva(self.region)
            if not self.region:
                raise ValueError("Ingresa un nombre de región con letras o números.")
        return self


def stock_numerico(valor):
    if isinstance(valor, Decimal128):
        decimal = valor.to_decimal()
        if not decimal.is_finite() or decimal != decimal.to_integral_value() or not 0 <= decimal < 2**63:
            raise ValueError("El stock debe ser un entero no negativo de 64 bits.")
        return int(decimal)
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError("El stock debe ser un número entero.")
    return valor


Stock = Annotated[int, BeforeValidator(stock_numerico), Field(ge=0, le=2**63 - 1)]


class Ticket(Modelo):
    tipo: Texto
    precio: NoNegativo
    stock_inicial: Stock
    stock_disponible: Stock
    es_vip: StrictBool

    @field_validator("tipo")
    @classmethod
    def tipo_no_vacio(cls, valor: str) -> str:
        tipo = valor.strip()
        if not tipo:
            raise ValueError("El tipo de ticket no puede estar vacío.")
        return tipo


class EventoCrear(Modelo):
    nombre: Texto
    descripcion: Texto
    categoria: Categoria
    fecha_evento: Fecha
    fecha_fin_venta: Fecha
    ubicacion: Ubicacion
    tickets_disponibles: list[Ticket] = Field(min_length=1)
    activo: StrictBool
    organizador: Texto


class EventoActualizar(Actualizacion):
    nombre: Texto | None = None
    descripcion: Texto | None = None
    categoria: Categoria | None = None
    fecha_evento: Fecha | None = None
    fecha_fin_venta: Fecha | None = None
    ubicacion: Ubicacion | None = None
    tickets_disponibles: list[Ticket] | None = Field(default=None, min_length=1)
    activo: StrictBool | None = None
    organizador: Texto | None = None


class EventoRespuesta(EventoCrear, RespuestaMongo):
    pass
