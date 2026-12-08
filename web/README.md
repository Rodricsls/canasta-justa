# web · carril Frontend (F07)

Esqueleto: nginx sirviendo `public/`. Quien tome el carril elige el framework (React,
Vue/Nuxt, Angular… ADR-007) y reemplaza `public/` por su proyecto, agregando una etapa de
build al `Dockerfile`. Lo que **no cambia** (contrato con los otros carriles):

- Estáticos servidos con nginx en el puerto **8080** (`nginx.conf`).
- Configuración en tiempo de ejecución en `window.CONFIG` (`config.js`, generado por
  `docker-entrypoint.sh` con `API_URL` y `MODO_DATOS`).
- Consumir exactamente `../contratos/openapi.yaml`; en `MODO_DATOS=ejemplos` usar
  `../contratos/ejemplos/` sin backend.
