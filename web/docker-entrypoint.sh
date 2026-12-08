#!/bin/sh
# Genera config.js con la configuración de tiempo de ejecución (ADR-007): la misma imagen
# sirve en local y en la nube cambiando solo variables de entorno.
set -eu
cat > /usr/share/nginx/html/config.js <<CONFIG
window.CONFIG = { API_URL: "${API_URL:-http://localhost:8000}", MODO_DATOS: "${MODO_DATOS:-real}" };
CONFIG
exec nginx -g "daemon off;"
