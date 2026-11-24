"""Tipos compartidos entre los contratos JSON y los documentos BSON."""
from datetime import datetime, timezone
from typing import Annotated, Any

from bson import ObjectId
from bson.decimal128 import Decimal128
from pydantic import (
    AfterValidator, AliasChoices, BaseModel, BeforeValidator, ConfigDict,
    Field, StrictFloat, StrictInt, StringConstraints, model_validator,
)

Texto = Annotated[str, StringConstraints(min_length=1)]
Correo = Annotated[str, StringConstraints(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]


def a_numero(valor: Any) -> Any:
    """Mongo admite Decimal128. La API de visualización lo expone como número."""
    if isinstance(valor, Decimal128):
        return float(valor.to_decimal())
    if type(valor) is int and not -(2**63) <= valor < 2**63:
        raise ValueError("El entero debe caber en un BSON long de 64 bits.")
    return valor


Numero = Annotated[StrictInt | StrictFloat, BeforeValidator(a_numero)]
NoNegativo = Annotated[Numero, Field(ge=0)]
AlMenosUno = Annotated[Numero, Field(ge=1)]
IdMongo = Annotated[
    str,
    BeforeValidator(lambda valor: str(valor) if isinstance(valor, ObjectId) else valor),
    StringConstraints(pattern=r"^[0-9a-fA-F]{24}$"),
]


def en_utc(fecha: datetime) -> datetime:
    """Mongo guarda instantes UTC. Las fechas sin zona se interpretan como UTC."""
    if fecha.tzinfo is None:
        return fecha.replace(tzinfo=timezone.utc)
    return fecha.astimezone(timezone.utc)


Fecha = Annotated[datetime, AfterValidator(en_utc)]


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Actualizacion(Modelo):
    @model_validator(mode="after")
    def sin_nulos(self):
        """Un campo omitido se conserva. Mongo exige valores en los presentes."""
        for campo in self.model_fields_set:
            if getattr(self, campo) is None:
                raise ValueError(f"'{campo}' no acepta null. Omítelo para conservarlo.")
        return self


class RespuestaMongo(BaseModel):
    # Permite leer documentos con campos BSON adicionales, sin exponerlos en JSON.
    model_config = ConfigDict(extra="ignore", allow_inf_nan=False)
    id: IdMongo = Field(validation_alias=AliasChoices("_id", "id"))
