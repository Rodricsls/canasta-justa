# web · carril Frontend (F07)

Interfaz de Canasta Justa en **React + Vite + TypeScript** (ADR-007). El `Dockerfile` corre las
pruebas, construye los estáticos y los sirve con nginx en el puerto **8080**.

## Contrato con los otros carriles (no cambia)

- Estáticos servidos con nginx en el puerto **8080** (`nginx.conf`, con fallback de SPA para `/canasta/{id}`).
- Configuración en tiempo de ejecución en `window.CONFIG` (`config.js`, generado por
  `docker-entrypoint.sh` con `API_URL` y `MODO_DATOS`): la misma imagen sirve en local y en Azure.
- Consume exactamente `../contratos/openapi.yaml`. Con `MODO_DATOS=ejemplos` usa los JSON de
  `../contratos/ejemplos/` (copiados en `src/api/ejemplos/`) y no necesita backend.

## Correr

```bash
# Desarrollo (Node ≥ 22.12), modo ejemplos por defecto (public/config.js)
cd web && npm install && npm run dev        # http://localhost:5173

# Pruebas y build
npm test && npm run build

# Contenedor sin backend
MODO_DATOS=ejemplos docker compose up --build web    # http://localhost:8080

# Todo junto (modo real)
docker compose up --build
```

Para usar la API local en `npm run dev`, cambia `MODO_DATOS` a `"real"` en `public/config.js`.

En modo ejemplos las canastas se simulan en el navegador (sobreviven a recargar) y puedes ver los
estados de error escribiendo `#422`, `#429` o `#503` en la lista; una foto cuyo nombre contenga
`nada` da "sin resultado".

## Estructura

| Carpeta | Contenido |
|---|---|
| `src/api/` | Tipos del contrato y cliente con dos modos (`real.ts`, `ejemplos.ts`) |
| `src/paginas/` | Inicio (lista, búsqueda, foto), Producto, Mis canastas, Canasta |
| `src/componentes/` | Resultado de cotización, tarjeta de producto, agregar/guardar canasta, gráfica, estados |
| `src/lib/` | Formato de montos (sin recalcular), canastas recordadas (máx. 10), hooks |
| `scripts/sincronizar-contrato.mjs` | `npm run contrato`: vuelve a copiar los ejemplos si cambia el contrato |

Guía técnica: `03-features/F07-interfaz-web/guia-tecnica.md` en el repo de documentación.
