"""Parámetros HTTP y conversión de resultados de agregación a JSON."""
from typing import Annotated, Any

from bson import ObjectId
from bson.decimal128 import Decimal128
from fastapi import Path, Query
from fastapi.encoders import jsonable_encoder

IdRuta = Annotated[str, Path(pattern=r"^[0-9a-fA-F]{24}$")]
Skip = Annotated[int, Query(ge=0, le=2_147_483_647)]
Limit = Annotated[int, Query(ge=1, le=200)]
Ciudad = Annotated[str, Query(min_length=1, max_length=150)]
NombreBusqueda = Annotated[str, Query(min_length=1, max_length=150)]


def a_json(datos: Any) -> Any:
    """Convierte IDs relacionados y decimales BSON de los pipelines."""
    return jsonable_encoder(datos, custom_encoder={
        ObjectId: str, Decimal128: lambda valor: float(valor.to_decimal()),
    })
