"""Pipelines de la evaluación 2 y variantes para el dashboard."""
from datetime import datetime, timezone

from bson import ObjectId

from ..config.database import obtener_bd
from ..models.eventos import clave_ubicacion
from .errores import NoEncontrado

VENTA_CONFIRMADA = {"estado": "pagada", "confirmado": True}
PRECIO_MAX_PROMOCION = 50_000


def unir_compras_con_eventos(filtros: dict) -> list[dict]:
    """Une antes de desglosar los ítems para filtrar por la ciudad del evento."""
    return [
        {"$match": {**VENTA_CONFIRMADA, **filtros}},
        {"$lookup": {
            "from": "eventos", "localField": "evento_id", "foreignField": "_id", "as": "evento",
        }},
        {"$unwind": "$evento"},
    ]


def resumir_compras(agrupacion: str | None, etiqueta: str | None = None) -> list[dict]:
    # Una orden con varios tipos de ticket debe contar una sola vez.
    grupo = {
            "_id": agrupacion,
            "gasto_total": {"$sum": "$items.subtotal"},
            "tickets_comprados": {"$sum": "$items.cantidad"},
            "ordenes": {"$addToSet": "$_id"},
        }
    if etiqueta:
        grupo["ciudad"] = {"$first": etiqueta}
    return [
        {"$group": grupo},
        {"$project": {
            "_id": 0, "gasto_total": 1, "tickets_comprados": 1,
            "cantidad_ordenes": {"$size": "$ordenes"},
            **({"ciudad": "$ciudad" if etiqueta else "$_id"} if agrupacion else {}),
        }},
    ]


def _compras_usuario_id(usuario_id: ObjectId, ciudad: str, skip: int, limit: int) -> dict:
    bd = obtener_bd()
    ciudad_normalizada = clave_ubicacion(ciudad)
    pipeline = [
        *unir_compras_con_eventos({"usuario_id": usuario_id}),
        {"$match": {"evento.ubicacion.ciudad_key": ciudad_normalizada}},
        {"$unwind": {"path": "$items", "includeArrayIndex": "posicion_item"}},
        {"$facet": {
            "detalle": [
                {"$sort": {"fecha_compra": -1, "_id": 1, "posicion_item": 1}},
                {"$skip": skip},
                {"$limit": limit},
                {"$project": {
                    "_id": 0, "orden_id": "$_id", "fecha_compra": 1,
                    "nombre_evento": "$evento.nombre", "ciudad": "$evento.ubicacion.ciudad",
                    "tipo_ticket": "$items.tipo_ticket", "cantidad": "$items.cantidad",
                    "precio_unitario": "$items.precio_unitario", "subtotal": "$items.subtotal",
                }},
            ],
            "resumen": resumir_compras(None),
            "total_detalle": [{"$count": "total"}],
        }},
    ]
    salida = next(bd.ordenes_compra.aggregate(pipeline), {
        "detalle": [], "resumen": [], "total_detalle": [],
    })
    return {
        "detalle": salida["detalle"],
        "resumen": next(iter(salida["resumen"]), {
            "gasto_total": 0, "tickets_comprados": 0, "cantidad_ordenes": 0,
        }),
        "total_detalle": next(iter(salida["total_detalle"]), {}).get("total", 0),
    }


def compras_usuario(correo: str, ciudad: str, skip: int = 0, limit: int = 50) -> dict:
    bd = obtener_bd()
    usuario = bd.usuarios.find_one({"correo": correo}, {"_id": 1})
    if usuario is None:
        raise NoEncontrado("No existe un usuario con ese correo.")
    return _compras_usuario_id(usuario["_id"], ciudad, skip, limit)


def ciudades_usuario(usuario_id: str) -> list[str]:
    bd = obtener_bd()
    id_objetivo = ObjectId(usuario_id)
    if bd.usuarios.find_one({"_id": id_objetivo}, {"_id": 1}) is None:
        raise NoEncontrado("No existe el usuario seleccionado.")
    ciudades = bd.ordenes_compra.aggregate([
        {"$match": {**VENTA_CONFIRMADA, "usuario_id": id_objetivo}},
        {"$lookup": {
            "from": "eventos", "localField": "evento_id", "foreignField": "_id", "as": "evento",
        }},
        {"$unwind": "$evento"},
        {"$group": {
            "_id": "$evento.ubicacion.ciudad_key",
            "ciudad": {"$first": "$evento.ubicacion.ciudad"},
        }},
        {"$sort": {"ciudad": 1}},
    ])
    return [fila["ciudad"] for fila in ciudades]


def compras_usuario_por_id(usuario_id: str, ciudad: str, skip: int = 0, limit: int = 50) -> dict:
    bd = obtener_bd()
    id_objetivo = ObjectId(usuario_id)
    if bd.usuarios.find_one({"_id": id_objetivo}, {"_id": 1}) is None:
        raise NoEncontrado("No existe el usuario seleccionado.")
    return _compras_usuario_id(id_objetivo, ciudad, skip, limit)


def gasto_por_ciudad() -> list[dict]:
    resultados = list(obtener_bd().ordenes_compra.aggregate([
        *unir_compras_con_eventos({}),
        {"$unwind": "$items"},
        *resumir_compras("$evento.ubicacion.ciudad_key", "$evento.ubicacion.ciudad"),
        {"$sort": {"gasto_total": -1, "ciudad": 1}},
    ]))
    for fila in resultados:
        fila["ciudad"] = " ".join(fila["ciudad"].split())
    return resultados


def ventas_embebidas() -> list[dict]:
    """Resume las ventas dentro del lookup y conserva eventos sin órdenes."""
    return [
        {"$lookup": {
            "from": "ordenes_compra",
            "let": {"idEvento": "$_id"},
            "pipeline": [
                {"$match": {**VENTA_CONFIRMADA, "$expr": {"$eq": ["$evento_id", "$$idEvento"]}}},
                {"$unwind": "$items"},
                {"$group": {
                    "_id": None,
                    "total_recaudado": {"$sum": "$items.subtotal"},
                    "tickets_vendidos": {"$sum": "$items.cantidad"},
                }},
                {"$project": {"_id": 0}},
            ],
            "as": "ventas",
        }},
        {"$set": {
            "resumen_ventas": {"$ifNull": [
                {"$arrayElemAt": ["$ventas", 0]},
                {"total_recaudado": 0, "tickets_vendidos": 0},
            ]},
            "stock_inicial_total": {"$sum": "$tickets_disponibles.stock_inicial"},
        }},
    ]


def porcentaje(numerador: str, denominador: str) -> dict:
    """Devuelve cero cuando el stock inicial es cero."""
    return {"$cond": [
        {"$gt": [denominador, 0]},
        {"$multiply": [{"$divide": [numerador, denominador]}, 100]},
        0,
    ]}


def ventas_por_evento(umbral: float) -> list[dict]:
    return list(obtener_bd().eventos.aggregate([
        *ventas_embebidas(),
        {"$set": {"porcentaje_venta": porcentaje("$resumen_ventas.tickets_vendidos", "$stock_inicial_total")}},
        {"$set": {"rendimiento": {"$cond": [
            {"$gte": ["$porcentaje_venta", umbral]}, "Exitoso", "Por Mejorar",
        ]}}},
        {"$project": {
            "_id": 0, "evento_id": "$_id", "nombre": 1, "categoria": 1,
            "fecha_evento": 1, "ciudad": "$ubicacion.ciudad",
            "total_recaudado": "$resumen_ventas.total_recaudado",
            "tickets_vendidos": "$resumen_ventas.tickets_vendidos",
            "stock_inicial_total": 1, "porcentaje_venta": {"$round": ["$porcentaje_venta", 2]}, "rendimiento": 1,
        }},
        {"$sort": {"porcentaje_venta": -1, "nombre": 1}},
    ]))


def filtrar_tickets(operador: str, precio_max: float) -> dict:
    """La búsqueda usa un límite estricto. La promoción incluye su límite."""
    return {"$filter": {
        "input": "$tickets_disponibles", "as": "ticket",
        "cond": {"$and": [
            {"$gt": ["$$ticket.stock_disponible", 0]},
            {operador: ["$$ticket.precio", precio_max]},
        ]},
    }}


def eventos_tickets_baratos(ciudad: str, precio_max: float) -> list[dict]:
    ahora = datetime.now(timezone.utc)
    return list(obtener_bd().eventos.aggregate([
        {"$match": {
            "fecha_evento": {"$gt": ahora}, "fecha_fin_venta": {"$gt": ahora},
            "ubicacion.ciudad_key": clave_ubicacion(ciudad), "activo": True,
        }},
        {"$set": {"tickets_disponibles": filtrar_tickets("$lt", precio_max)}},
        {"$match": {"tickets_disponibles.0": {"$exists": True}}},
        {"$project": {
            "_id": 0, "nombre": 1, "categoria": 1, "fecha_evento": 1,
            "ciudad": "$ubicacion.ciudad", "tickets_disponibles": 1,
        }},
        {"$sort": {"fecha_evento": 1}},
    ]))


def ciudades() -> list[str]:
    filas = obtener_bd().eventos.aggregate([
        {"$group": {
            "_id": "$ubicacion.ciudad_key",
            "ciudad": {"$first": "$ubicacion.ciudad"},
        }},
        {"$sort": {"ciudad": 1}},
    ])
    return [fila["ciudad"] for fila in filas]


def alertas_baja_venta() -> list[dict]:
    ahora = datetime.now(timezone.utc)
    return list(obtener_bd().eventos.aggregate([
        {"$match": {"fecha_evento": {"$gt": ahora}, "activo": True}},
        {"$set": {"stock_inicial_total": {"$sum": "$tickets_disponibles.stock_inicial"}}},
        {"$match": {"stock_inicial_total": {"$gt": 0}}},
        *ventas_embebidas(),
        {"$set": {
            "milisegundos_para_evento": {"$subtract": ["$fecha_evento", ahora]},
            "venta_abierta": {"$gt": ["$fecha_fin_venta", ahora]},
            "stock_disponible_total": {"$sum": "$tickets_disponibles.stock_disponible"},
            "tickets_promocionables": {"$cond": [
                {"$gt": ["$fecha_fin_venta", ahora]},
                filtrar_tickets("$lte", PRECIO_MAX_PROMOCION),
                [],
            ]},
            "porcentaje_vendido": porcentaje("$resumen_ventas.tickets_vendidos", "$stock_inicial_total"),
        }},
        {"$set": {
            "dias_para_evento": {"$divide": ["$milisegundos_para_evento", 86_400_000]},
            "horas_para_evento": {"$ceil": {"$divide": ["$milisegundos_para_evento", 3_600_000]}},
        }},
        {"$set": {"nivel_riesgo": {"$switch": {
            "branches": [
                {"case": {"$and": [
                    {"$lte": ["$milisegundos_para_evento", 604_800_000]},
                    {"$lt": ["$porcentaje_vendido", 10]},
                ]}, "then": "Crítico"},
                {"case": {"$and": [
                    {"$lte": ["$milisegundos_para_evento", 2_592_000_000]},
                    {"$lt": ["$porcentaje_vendido", 20]},
                ]}, "then": "Alto"},
                {"case": {"$lt": ["$porcentaje_vendido", 30]}, "then": "Medio"},
            ],
            "default": "Bajo",
        }}}},
        {"$match": {"nivel_riesgo": {"$in": ["Crítico", "Alto"]}}},
        {"$project": {
            "_id": 0, "nombre": 1, "categoria": 1, "ciudad": "$ubicacion.ciudad",
            "direccion": "$ubicacion.calle",
            "fecha_evento": 1, "fecha_fin_venta": 1, "venta_abierta": 1,
            "dias_para_evento": {"$round": ["$dias_para_evento", 2]},
            "horas_para_evento": 1,
            "tickets_vendidos": "$resumen_ventas.tickets_vendidos",
            "ingresos": "$resumen_ventas.total_recaudado",
            "stock_inicial_total": 1, "stock_disponible_total": 1,
            "limite_precio_promocion": {"$literal": PRECIO_MAX_PROMOCION},
            "porcentaje_vendido": {"$round": ["$porcentaje_vendido", 2]},
            "nivel_riesgo": 1, "tickets_promocionables": 1,
        }},
        {"$sort": {"dias_para_evento": 1, "porcentaje_vendido": 1}},
    ]))
