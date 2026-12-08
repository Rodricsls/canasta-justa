#!/bin/bash
# Inicializa la base local la primera vez que se crea el volumen:
# 1) esquema (carril Backend, db/esquema.sql)  2) datos (carril Nube y datos, db/datos/*.sql)
set -euo pipefail
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /canasta/esquema.sql
for archivo in $(ls /canasta/datos/*.sql 2>/dev/null | sort); do
    echo "Cargando $archivo"
    psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f "$archivo"
done
