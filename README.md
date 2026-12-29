# Canasta Justa

Escribe tu lista de compras como la dirías —*"2 litros de leche, arroz, papel higiénico de 12
rollos"*— y descubre **en qué supermercado te sale más barata la compra completa**,
comparando por precio unitario. Guarda tus canastas y el sistema las recotiza cada día y te
avisa si el total cambia. ¿No sabes cómo se llama un producto? Búscalo con una foto.

Proyecto del Hackathon de Product Development · Universidad Galileo · 2026.

> **La versión en línea ya no está disponible.** Estuvo publicada en Azure durante el
> hackathon y la infraestructura se destruyó el 2026-12-28 al terminar. Para probarla, levántala
> en local con un comando (abajo): trae los datos precargados.

Cubre abarrotes, limpieza y cuidado personal de **Walmart** y **La Torre**. En la nube, los
precios se recolectaban cada madrugada; el repo guarda las fotografías del 9 y el 10 de
diciembre de 2026.

## Levantar todo con un comando

Requisitos: Docker con Docker Compose.

```bash
cp .env.example .env      # y define POSTGRES_PASSWORD (y OPENROUTER_API_KEY para la IA)
docker compose up --build
```

| Servicio | URL |
|---|---|
| Web | http://localhost:8080 |
| API y documentación (OpenAPI) | http://localhost:8000/docs |
| MLflow (evaluación de modelos) | http://localhost:5000 |

La base se crea con el esquema (`db/esquema.sql`) y los datos precargados (`db/datos/`). Los
scrapers no corren solos: `docker compose run --rm worker`.

## Arquitectura

```
web (nginx, estáticos) ──► api (FastAPI) ──► PostgreSQL + pgvector
                              │  └─► OpenRouter (LLM: interpreta, nunca calcula)
                              └─ comandos: migrar · emparejar · recotizar
worker (scrapers) ──► PostgreSQL            mlflow (solo local, evaluación)
```

- **El LLM interpreta, el código calcula.** El modelo convierte la lista en productos
  estructurados y elige entre candidatos; los precios y totales los calcula el código.
- **Emparejamiento entre cadenas** con embeddings locales (`multilingual-e5-small`) y
  confirmación del LLM.
- **Evaluación de modelos** en MLflow con listas y pares etiquetados (`evaluacion/`).

## Decisiones y elección del modelo

- **Por qué cada componente:** 14 decisiones de arquitectura (ADR) en
  [`docs/decisiones/`](docs/decisiones/README.md): fuente de datos, tareas diarias,
  emparejamiento, rol del LLM, modelos, búsqueda por foto, front, nube, MLflow, seguridad y más.
- **Por qué este modelo:** comparamos `google/gemini-2.5-flash-lite`, Claude Haiku 4.5 y
  GPT-4.1 mini en MLflow, por calidad, latencia, costo y que no alteren precios. Resultados en
  [`evaluacion/resultados/comparacion.md`](evaluacion/resultados/comparacion.md) y
  [ADR-005](docs/decisiones/ADR-005-modelos-y-embeddings.md).
- **Privacidad:** no hay cuentas ni datos personales (una canasta es un enlace con UUID). Los
  embeddings (`multilingual-e5-small`) corren dentro de la imagen de la api; al LLM solo le
  llegan el texto de la lista (o la foto, en la búsqueda por imagen) y nombres de candidatos,
  nunca precios.

Contratos entre componentes en [`contratos/`](contratos/): API (`openapi.yaml`), base de
datos (`esquema.sql`), variables de entorno (`variables.md`) y respuestas de ejemplo.

## Estructura

| Carpeta | Contenido |
|---|---|
| `api/` | API FastAPI y comandos del proceso diario |
| `web/` | Interfaz (estáticos servidos con nginx) |
| `worker/` | Scrapers de precios |
| `db/` | Esquema y datos precargados |
| `evaluacion/` | Evaluación de la IA con MLflow |
| `docs/` | Decisiones de arquitectura (ADR) |
| `infra/` | Terraform de Azure (`bootstrap/` una vez, `terraform/` el producto) y scripts locales |
| `.github/` | CI (pruebas, gitleaks, Trivy, Terraform) y despliegue con OIDC |

## Nube (Azure)

Container Apps (api, web y jobs diarios), PostgreSQL Flexible privado con pgvector, Container
Registry, Key Vault con identidades administradas, Log Analytics y alerta de presupuesto, todo
con Terraform. El despliegue se lanza a mano desde Actions sobre `main`, con aprobación y autenticación
OIDC (sin contraseñas en GitHub). Instrucciones: [`infra/bootstrap/README.md`](infra/bootstrap/README.md).

Esta infraestructura se destruyó el 2026-12-28 (`terraform destroy` del producto y del
bootstrap). El workflow de despliegue queda desactivado: para volver a desplegar, aplicar de
nuevo `infra/bootstrap`, actualizar las variables del repo en GitHub y definir la variable
`DESPLIEGUE_ACTIVO=true`.

## Seguridad

Secretos solo en `.env` (ignorado) y Key Vault · Postgres sin acceso público · OIDC sin
claves guardadas · gitleaks y Trivy en cada PR · acciones fijadas por SHA · límites de
solicitudes y tamaños en la API.

## Licencia

[MIT](LICENSE)
