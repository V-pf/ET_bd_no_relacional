"""Agregaciones de indicadores. Python solo añade las descripciones."""
from ..config.database import obtener_bd
from .consultas import VENTA_CONFIRMADA, porcentaje, ventas_embebidas


def obtener_kpis() -> dict:
    bd = obtener_bd()
    ventas = next(bd.ordenes_compra.aggregate([
        {"$match": VENTA_CONFIRMADA},
        {"$lookup": {
            "from": "eventos", "localField": "evento_id", "foreignField": "_id", "as": "evento",
        }},
        {"$match": {"evento.0": {"$exists": True}}},
        # Se agrupa por orden para que las órdenes con más ítems no pesen más.
        {"$group": {
            "_id": None,
            "recaudacion_total": {"$sum": {"$sum": "$items.subtotal"}},
            "promedio": {"$avg": "$monto_total"},
        }},
        {"$project": {"_id": 0, "recaudacion_total": 1, "promedio": {"$round": ["$promedio", 2]}}},
    ]), {"recaudacion_total": 0, "promedio": None})
    ocupacion = next(bd.eventos.aggregate([
        *ventas_embebidas(),
        {"$group": {
            "_id": None,
            "vendidos": {"$sum": "$resumen_ventas.tickets_vendidos"},
            "inicial": {"$sum": "$stock_inicial_total"},
        }},
        {"$project": {"_id": 0, "valor": {"$round": [porcentaje("$vendidos", "$inicial"), 2]}}},
    ]), {"valor": 0})
    resenas = next(bd.resenas_evaluaciones.aggregate([
        {"$match": {"activo": True}},
        {"$lookup": {
            "from": "eventos", "localField": "evento_id", "foreignField": "_id", "as": "evento",
        }},
        {"$match": {"evento.0": {"$exists": True}}},
        {"$group": {"_id": None, "valor": {"$avg": "$puntuacion"}, "total_resenas": {"$sum": 1}}},
        {"$project": {"_id": 0, "valor": {"$round": ["$valor", 2]}, "total_resenas": 1}},
    ]), {"valor": None, "total_resenas": 0})
    return {
        "ventas_globales": {
            "recaudacion_total": ventas["recaudacion_total"],
            "ocupacion_porcentaje": ocupacion["valor"],
            "descripcion": "Subtotales pagados y confirmados de todos los eventos registrados. Ocupación sobre su stock inicial.",
        },
        "ticket_promedio": {
            "valor": ventas["promedio"],
            "descripcion": "Monto promedio por orden pagada y confirmada de todos los eventos registrados, en CLP.",
        },
        "satisfaccion": {
            **resenas,
            "descripcion": "Promedio de reseñas activas asociadas a eventos registrados, aunque estén inactivos, sobre 5.",
        },
    }
