"""Catálogo de ciudades y regiones para la administración de eventos."""
from ..config.database import obtener_bd
from ..models.eventos import Ubicacion, clave_ubicacion
from .errores import DatosInvalidos


def _etiqueta_normalizada(valor: str) -> str:
    return clave_ubicacion(valor)


def listar_ubicaciones() -> list[dict]:
    filas = obtener_bd().eventos.aggregate([
        {"$group": {"_id": {
            "ciudad": "$ubicacion.ciudad",
            "region": "$ubicacion.region",
        }}},
        {"$sort": {"_id.region": 1, "_id.ciudad": 1}},
    ])
    por_clave = {}
    for fila in filas:
        ciudad = fila["_id"]["ciudad"]
        region = fila["_id"]["region"]
        ciudad_key = clave_ubicacion(ciudad)
        region_key = clave_ubicacion(region)
        clave = (ciudad_key, region_key)
        por_clave.setdefault(clave, {
            "ciudad": ciudad,
            "region": region,
            "ciudad_key": ciudad_key,
            "region_key": region_key,
        })
    return sorted(por_clave.values(), key=lambda fila: (fila["region"].casefold(), fila["ciudad"].casefold()))


def validar_ubicacion_catalogo(ubicacion: Ubicacion) -> None:
    catalogo = listar_ubicaciones()
    ciudades = {fila["ciudad_key"] for fila in catalogo}
    regiones = {fila["region_key"] for fila in catalogo}
    pares = {(fila["ciudad_key"], fila["region_key"]) for fila in catalogo}
    ciudad_key = clave_ubicacion(ubicacion.ciudad)
    region_key = clave_ubicacion(ubicacion.region)

    if ubicacion.region_nueva:
        if region_key in regiones:
            raise DatosInvalidos("La región ya existe; selecciónala en la lista de regiones.")
    else:
        regiones_coincidentes = [
            fila for fila in catalogo
            if fila["region_key"] == region_key
            and _etiqueta_normalizada(fila["region"]) == _etiqueta_normalizada(ubicacion.region)
        ]
        if not regiones_coincidentes:
            if region_key in regiones:
                raise DatosInvalidos("La región ya existe; selecciónala en la lista de regiones.")
            raise DatosInvalidos("Selecciona una región existente o elige 'Otro' para crearla.")
        ubicacion.region = regiones_coincidentes[0]["region"]

    if ubicacion.ciudad_nueva:
        if ciudad_key in ciudades:
            raise DatosInvalidos("La ciudad ya existe; selecciona su región y elige la ciudad en la lista.")
    else:
        ciudades_coincidentes = [
            fila for fila in catalogo
            if (fila["ciudad_key"], fila["region_key"]) == (ciudad_key, region_key)
            and _etiqueta_normalizada(fila["ciudad"]) == _etiqueta_normalizada(ubicacion.ciudad)
        ]
        if not ciudades_coincidentes:
            if (ciudad_key, region_key) in pares:
                raise DatosInvalidos("La ciudad ya existe; selecciónala en la lista de ciudades.")
            raise DatosInvalidos("Selecciona una ciudad existente o elige 'Otro' para crearla.")
        ubicacion.ciudad = ciudades_coincidentes[0]["ciudad"]
        ubicacion.region = ciudades_coincidentes[0]["region"]
