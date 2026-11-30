"""Cliente compartido durante la vida de la API para reutilizar conexiones."""
import os
from datetime import timezone
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.database import Database

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
cliente = MongoClient(
    os.getenv("MONGO_URI", "mongodb://localhost:27017"),
    serverSelectionTimeoutMS=3000,
    tz_aware=True,
    tzinfo=timezone.utc,
)


def obtener_bd() -> Database:
    """Selecciona la base configurada sin crear colecciones ni índices."""
    return cliente[os.getenv("MONGO_DB", "eventify_db")]
