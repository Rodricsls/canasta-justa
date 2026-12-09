"""Variables de entorno de la api (contrato: contratos/variables.md).

Se leen en el momento de usarse, no al importar, para que las pruebas puedan cambiarlas.
"""

import os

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
