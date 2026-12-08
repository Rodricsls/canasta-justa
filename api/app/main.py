"""Esqueleto de la API. El carril Backend e IA implementa aquí los features F01–F06
siguiendo contratos/openapi.yaml y las guías técnicas del repo de documentación."""

import os

import psycopg
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Canasta Justa API",
    version="1.1.0",
    description="Contrato: contratos/openapi.yaml. Esqueleto inicial: solo /health.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:8080").split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _base_datos_ok() -> bool:
    url = os.environ.get("DATABASE_URL")
    if not url:
        return False
    try:
        with psycopg.connect(url, connect_timeout=3) as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False


@app.get("/health")
def health() -> dict:
    """Salud según el contrato. `llm` y `mlflow` los completa el carril Backend."""
    dependencias = {"base_datos": _base_datos_ok(), "llm": bool(os.environ.get("OPENROUTER_API_KEY"))}
    caidas = [nombre for nombre, ok in dependencias.items() if not ok]
    respuesta = {"estado": "degradado" if caidas else "ok", "dependencias": dependencias}
    if caidas:
        respuesta["motivo"] = "No disponible: " + ", ".join(caidas)
    return respuesta
