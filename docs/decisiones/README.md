# Decisiones de arquitectura (ADR)

Cada decisión importante del proyecto, con el contexto, las opciones que se consideraron, la
elegida y por qué. Formato: contexto → opciones → decisión → por qué → consecuencias.

| ADR | Decisión |
|---|---|
| [ADR-001](ADR-001-fuente-de-datos-scrapers.md) | Fuente de precios: scrapers nuevos |
| [ADR-002](ADR-002-tareas-periodicas-worker-y-job.md) | Tareas periódicas: worker + Container Apps Job |
| [ADR-003](ADR-003-emparejamiento-embeddings-llm.md) | Emparejamiento entre cadenas con embeddings + LLM en lote |
| [ADR-004](ADR-004-rol-del-llm-y-cotizacion-sincrona.md) | Rol del LLM y cotización síncrona |
| [ADR-005](ADR-005-modelos-y-embeddings.md) | Modelos de lenguaje candidatos y embeddings locales |
| [ADR-006](ADR-006-busqueda-por-imagen.md) | Búsqueda por imagen con modelo multimodal |
| [ADR-007](ADR-007-front-libre-con-estaticos.md) | Front: framework a elección del carril, estáticos con nginx |
| [ADR-008](ADR-008-azure-un-ambiente.md) | Nube: Azure con Postgres privado y un solo ambiente |
| [ADR-009](ADR-009-mlflow-local.md) | MLflow solo en local |
| [ADR-010](ADR-010-seguridad-evaluacion-pruebas.md) | Seguridad de la API, evaluación y pruebas |
| [ADR-011](ADR-011-campo-uso-para-evaluacion.md) | Campo `uso` en la cotización para medir el costo |
| [ADR-012](ADR-012-preparacion-del-repo-y-despliegue.md) | Preparación del repo de código y detalles del despliegue |
| [ADR-013](ADR-013-ean-en-productos.md) | Código de barras (`ean`) en `productos` |
| [ADR-014](ADR-014-walmart-uso-academico.md) | Walmart como segunda cadena, con fines académicos |

La evidencia para elegir el modelo de lenguaje (calidad, latencia y costo de tres modelos,
evaluados en MLflow) está en
[`evaluacion/resultados/comparacion.md`](../../evaluacion/resultados/comparacion.md).
