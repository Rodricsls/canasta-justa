"""GET /health: siempre 200 (Azure lo usa como liveness; un 503 reiniciaría la api).

- base_datos: SELECT 1 con 3 s de espera.
- llm: hay clave configurada (no se llama al modelo: cada sondeo costaría dinero).
- mlflow: solo si MLFLOW_TRACKING_URI tiene valor (en la nube va vacío, ADR-009).
"""

import urllib.request

import psycopg
from fastapi import APIRouter

from app import config
from app.esquemas import Salud

router = APIRouter()


def _base_datos_ok() -> bool:
    url = config.database_url()
    if not url:
        return False
    try:
        with psycopg.connect(url, connect_timeout=3) as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False


def _mlflow_ok(uri: str) -> bool:
    try:
        with urllib.request.urlopen(uri.rstrip("/") + "/health", timeout=2) as respuesta:
            return respuesta.status == 200
    except (OSError, ValueError):
        return False


@router.get("/health", response_model=Salud, response_model_exclude_none=True, summary="Estado del servicio")
def health() -> dict:
    dependencias = {"base_datos": _base_datos_ok(), "llm": bool(config.openrouter_api_key())}
    uri = config.mlflow_uri()
    if uri:
        dependencias["mlflow"] = _mlflow_ok(uri)
    caidas = [nombre for nombre, ok in dependencias.items() if not ok]
    respuesta = {"estado": "degradado" if caidas else "ok", "dependencias": dependencias}
    if caidas:
        respuesta["motivo"] = "No disponible: " + ", ".join(caidas)
    return respuesta
