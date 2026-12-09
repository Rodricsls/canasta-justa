# Canasta Justa

Escribe tu lista de compras como la dirías —*"2 litros de leche, arroz, papel higiénico de 12
rollos"*— y descubre **en qué supermercado te sale más barata la compra completa**,
comparando por precio unitario. Guarda tus canastas y el sistema las recotiza cada día y te
avisa si el total cambia. ¿No sabes cómo se llama un producto? Búscalo con una foto.

Proyecto del Hackathon de Product Development · Universidad Galileo · 2026.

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
| `infra/` | Terraform de Azure (`bootstrap/` una vez, `terraform/` el producto) y scripts locales |
| `.github/` | CI (pruebas, gitleaks, Trivy, Terraform) y despliegue con OIDC |

## Nube (Azure)

Container Apps (api, web y jobs diarios), PostgreSQL Flexible privado con pgvector, Container
Registry, Key Vault con identidades administradas, Log Analytics y alerta de presupuesto, todo
con Terraform. El despliegue se lanza a mano desde Actions sobre `main`, con aprobación y autenticación
OIDC (sin contraseñas en GitHub). Instrucciones: [`infra/bootstrap/README.md`](infra/bootstrap/README.md).

## Seguridad

Secretos solo en `.env` (ignorado) y Key Vault · Postgres sin acceso público · OIDC sin
claves guardadas · gitleaks y Trivy en cada PR · acciones fijadas por SHA · límites de
solicitudes y tamaños en la API.

## Licencia

[MIT](LICENSE)
