"""Punto de entrada HTTP y traducción de errores a respuestas JSON."""
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import ConnectionFailure, DuplicateKeyError, OperationFailure, PyMongoError

from .controllers import consultas, eventos, kpis, usuarios
from .database import obtener_bd
from .services.errores import Conflicto, DatosInvalidos, NoEncontrado

logger = logging.getLogger(__name__)
app = FastAPI(
    title="Eventify Analytics",
    version="1.0.0",
    description="API de administración y analítica de ventas para Eventify Global.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)
for modulo in (usuarios, eventos, consultas, kpis):
    app.include_router(modulo.router, prefix="/api/v1")


@app.get("/health", tags=["Sistema"])
def salud() -> dict:
    obtener_bd().command("ping")
    return {"estado": "ok", "mongodb": "conectado"}


@app.exception_handler(NoEncontrado)
@app.exception_handler(DatosInvalidos)
@app.exception_handler(Conflicto)
def error_de_negocio(request: Request, error: Exception) -> JSONResponse:
    codigo = {NoEncontrado: 404, DatosInvalidos: 422, Conflicto: 409}[type(error)]
    return JSONResponse(status_code=codigo, content={"detail": str(error)})


@app.exception_handler(PyMongoError)
def error_de_mongo(request: Request, error: PyMongoError) -> JSONResponse:
    """Evita exponer la URI o los detalles internos del servidor."""
    if isinstance(error, DuplicateKeyError):
        key_pattern = (error.details or {}).get("keyPattern", {})
        if "rut_busqueda" in key_pattern or "uq_usuarios_rut" in str(error):
            codigo, mensaje = 409, "Ya existe un usuario con ese RUT."
        else:
            codigo, mensaje = 409, "Ya existe un usuario con ese correo."
    elif isinstance(error, OperationFailure) and error.code == 121:
        codigo, mensaje = 422, "MongoDB rechazó el documento. Revisa los campos y sus tipos."
    elif isinstance(error, ConnectionFailure):
        codigo, mensaje = 503, "No hay conexión con MongoDB. Verifica que el servicio esté iniciado."
    else:
        logger.error("Error de MongoDB de tipo %s", type(error).__name__)
        codigo, mensaje = 500, "Ocurrió un error al consultar MongoDB."
    return JSONResponse(status_code=codigo, content={"detail": mensaje})
