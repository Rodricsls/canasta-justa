# Contexto para agentes · Canasta Justa (repo de código, público)

Producto: el usuario escribe su lista de compras como la diría y ve en qué supermercado le
sale más barata la compra completa, por precio unitario; puede guardar canastas que se
recotizan cada día. Hackathon de Product Development (Universidad Galileo).

**Este repo solo tiene código.** Las decisiones, specs y guías técnicas de cada feature viven
en el repo de documentación privado `canasta-justa-docs` (orquestador). Antes de implementar
un feature, lee su guía allí: `03-features/F0X-*/guia-tecnica.md`.

## Carriles: cada persona es dueña de sus carpetas

| Carril | Carpetas propias | Skill |
|---|---|---|
| **P1 · Backend e IA** | `api/` (incluye comandos `migrar`, `emparejar` y `recotizar`), `db/esquema.sql` | `especialista-backend` |
| **P2 · Frontend y evaluación** | `web/`, `evaluacion/` | `especialista-frontend` |
| **P3 · Nube, datos y operación** | `infra/` (incluye `infra/local/`), `.github/`, `worker/`, `db/datos/`, `docker-compose.yaml`, `.env.example`, `.dockerignore` | `especialista-cloud` |

Un PR solo toca las carpetas de su carril. Si necesitas algo de otro carril, pídeselo a su
dueño. Todo PR pasa por la skill `revision` antes del merge.

## Contratos

`contratos/` (API, base de datos, variables, ejemplos) es una **copia** de
`04-contratos/` del repo de documentación. **No se edita aquí**: los cambios se deciden con
un ADR del orquestador y se copian a este repo.

## Reglas que no se rompen

- **El LLM interpreta, el código calcula.** El modelo nunca ve precios ni el catálogo completo
  y nunca calcula montos.
- **Ante la duda, pendiente:** ambiguo con opciones o no encontrado; nunca inventar.
- **Secretos fuera del repo:** `.env` está ignorado; en la nube, Key Vault. gitleaks corre en
  cada PR.
- `docker compose up` debe funcionar siempre (mínimo del hackathon).
- Ramas `feat/F0X-descripcion`; Conventional Commits; PR con enlace a la guía; squash merge.
