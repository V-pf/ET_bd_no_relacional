"""Contrato de órdenes. La API usa estas referencias como cadenas hexadecimales."""
from typing import Literal

from pydantic import Field, StrictBool

from .comunes import (
    Actualizacion, AlMenosUno, Fecha, IdMongo, Modelo, NoNegativo,
    RespuestaMongo, Texto,
)

Estado = Literal["pagada", "pendiente", "cancelada"]
MetodoPago = Literal["tarjeta", "transferencia", "Webpay", "debito"]


class Item(Modelo):
    tipo_ticket: Texto
    cantidad: AlMenosUno
    precio_unitario: NoNegativo
    subtotal: NoNegativo
    es_vip: StrictBool


class OrdenCrear(Modelo):
    usuario_id: IdMongo
    evento_id: IdMongo
    fecha_compra: Fecha
    estado: Estado
    confirmado: StrictBool
    items: list[Item] = Field(min_length=1)
    monto_total: NoNegativo
    metodo_pago: MetodoPago


class OrdenActualizar(Actualizacion):
    usuario_id: IdMongo | None = None
    evento_id: IdMongo | None = None
    fecha_compra: Fecha | None = None
    estado: Estado | None = None
    confirmado: StrictBool | None = None
    items: list[Item] | None = Field(default=None, min_length=1)
    monto_total: NoNegativo | None = None
    metodo_pago: MetodoPago | None = None


class OrdenRespuesta(OrdenCrear, RespuestaMongo):
    pass
