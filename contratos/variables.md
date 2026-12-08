# Contrato de variables de entorno y puertos · v1 (2026-12-07)

Nunca valores reales en el repositorio. En local van en `.env` (ignorado por git) a partir
de `.env.example` (carril Nube y datos). En Azure, los secretos vienen de Key Vault mediante
identidad administrada.

## Puertos (local)

| Servicio | Puerto | Nota |
|---|---|---|
| `web` | 8080 | nginx con los estáticos |
| `api` | 8000 | FastAPI, documentación en `/docs` |
| `postgres` | 5432 | solo para desarrollo local |
| `mlflow` | 5000 | solo local |

## api

| Variable | Secreto | Ejemplo / valor por defecto | Uso |
|---|---|---|---|
| `DATABASE_URL` | Sí | `postgresql://canasta:***@postgres:5432/canasta` | Conexión a Postgres |
| `OPENROUTER_API_KEY` | Sí | — | LLM de texto y multimodal |
| `OPENROUTER_MODEL` | No | `google/gemini-2.5-flash-lite` (el ganador de la evaluación) | Interpretación y elección |
| `OPENROUTER_MODEL_VISION` | No | `google/gemini-2.5-flash-lite` | Identificación por foto |
| `EMBEDDINGS_MODEL` | No | `intfloat/multilingual-e5-small` | Embeddings locales (384) |
| `CORS_ORIGINS` | No | `http://localhost:8080` | Orígenes permitidos (separados por coma) |
| `RATE_LIMIT_POR_MINUTO` | No | `30` | Solicitudes por IP y minuto |
| `UMBRAL_VARIACION` | No | `0.05` | Umbral de aviso de variación del total |
| `MLFLOW_TRACKING_URI` | No | `http://mlflow:5000` (vacío en la nube) | Trazas; si está vacío, no se envían |
| `EVALUACION_HABILITADA` | No | `false` (`true` solo en local) | Permite el campo `modelo` en `POST /cotizaciones` |

## web

| Variable | Secreto | Ejemplo | Uso |
|---|---|---|---|
| `API_URL` | No | `http://localhost:8000` | Se inyecta al arrancar el contenedor (`config.js`), no en el build |
| `MODO_DATOS` | No | `real` | `ejemplos` usa `04-contratos/ejemplos/` sin backend |

## worker

| Variable | Secreto | Ejemplo | Uso |
|---|---|---|---|
| `DATABASE_URL` | Sí | igual que la api | Escribe cadenas, productos y precios |
| `CADENAS_ACTIVAS` | No | `walmart,latorre` | Scrapers a ejecutar |
| `SCRAPER_USER_AGENT` | No | `CanastaJustaBot/1.0 (+url del repo)` | Identificación honesta |
| `SCRAPER_PAUSA_SEGUNDOS` | No | `2` | Pausa entre solicitudes |

## postgres (local)

| Variable | Secreto | Ejemplo |
|---|---|---|
| `POSTGRES_USER` | No | `canasta` |
| `POSTGRES_PASSWORD` | Sí | — |
| `POSTGRES_DB` | No | `canasta` |
