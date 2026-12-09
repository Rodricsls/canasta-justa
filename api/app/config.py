"""Variables de entorno de la api (contrato: contratos/variables.md).

Se leen en el momento de usarse, no al importar, para que las pruebas puedan cambiarlas.
"""

import os
from decimal import Decimal

EMBEDDINGS_MODEL_POR_DEFECTO = "intfloat/multilingual-e5-small"


def database_url() -> str:
    return os.environ.get("DATABASE_URL", "")


def embeddings_model() -> str:
    return os.environ.get("EMBEDDINGS_MODEL") or EMBEDDINGS_MODEL_POR_DEFECTO


def mlflow_uri() -> str:
    """Vacío = sin MLflow (así va en la nube, ADR-009)."""
    return os.environ.get("MLFLOW_TRACKING_URI", "").strip()


def openrouter_api_key() -> str:
    return os.environ.get("OPENROUTER_API_KEY", "")


def cors_origins() -> list[str]:
    return [o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:8080").split(",") if o.strip()]


def openrouter_model() -> str:
    return os.environ.get("OPENROUTER_MODEL") or "google/gemini-2.5-flash-lite"


def rate_limit_por_minuto() -> int:
    try:
        return max(1, int(os.environ.get("RATE_LIMIT_POR_MINUTO", "30")))
    except ValueError:
        return 30


def evaluacion_habilitada() -> bool:
    return os.environ.get("EVALUACION_HABILITADA", "false").strip().lower() == "true"


def umbral_variacion() -> Decimal:
    """Variación relativa del total que genera un aviso (F05)."""
    return Decimal(os.environ.get("UMBRAL_VARIACION", "0.05"))


def openrouter_model_vision() -> str:
    """Modelo multimodal para la identificación por foto (F06)."""
    return os.environ.get("OPENROUTER_MODEL_VISION") or "google/gemini-2.5-flash-lite"
