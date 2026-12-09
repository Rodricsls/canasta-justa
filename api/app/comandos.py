"""Comandos de la imagen de la api (ADR-002).

    python -m app.comandos migrar      # aplica db/esquema.sql (idempotente); lo corre el despliegue
    python -m app.comandos emparejar   # F04, job diario después del worker
    python -m app.comandos recotizar   # F05, job diario después de emparejar
"""

import os
import sys
from pathlib import Path

import psycopg

# En la imagen el esquema se copia a /app/esquema.sql; en el repo vive en db/esquema.sql.
_ESQUEMA_CANDIDATOS = [Path("/app/esquema.sql"), Path(__file__).resolve().parents[2] / "db" / "esquema.sql"]


def migrar() -> int:
    url = os.environ.get("DATABASE_URL")
    if not url:
        print("Falta DATABASE_URL.", file=sys.stderr)
        return 1
    esquema = next((p for p in _ESQUEMA_CANDIDATOS if p.is_file()), None)
    if esquema is None:
        print("No se encontró esquema.sql.", file=sys.stderr)
        return 1
    with psycopg.connect(url) as conn:
        conn.execute(esquema.read_text(encoding="utf-8"))
    print(f"Esquema aplicado desde {esquema}.")
    return 0


def emparejar() -> int:
    """F04: agrupa productos nuevos entre cadenas (EAN, luego embeddings + LLM)."""
    from psycopg.rows import dict_row

    from app import config
    from app import emparejar as modulo
    from app.embeddings import embedder_global
    from app.ia import obtener_interprete

    url = os.environ.get("DATABASE_URL")
    if not url:
        print("Falta DATABASE_URL.", file=sys.stderr)
        return 1
    juez = obtener_interprete() if config.openrouter_api_key() else None
    if juez is None:
        print("Sin OPENROUTER_API_KEY: solo EAN y grupos nuevos sin candidatos.", file=sys.stderr)
    with psycopg.connect(url, row_factory=dict_row, autocommit=True) as conn:
        resumen = modulo.ejecutar(conn, embedder_global(), juez, config.openrouter_model())
    print(resumen.linea())
    return 0


def recotizar() -> int:
    """F05: cotiza cada canasta con la última fotografía de precios y crea avisos (sin LLM)."""
    from psycopg.rows import dict_row

    from app import config
    from app import recotizar as modulo

    url = os.environ.get("DATABASE_URL")
    if not url:
        print("Falta DATABASE_URL.", file=sys.stderr)
        return 1
    with psycopg.connect(url, row_factory=dict_row, autocommit=True) as conn:
        resumen = modulo.ejecutar(conn, config.umbral_variacion())
    print(resumen.linea())
    return 0


COMANDOS = {"migrar": migrar, "emparejar": emparejar, "recotizar": recotizar}


def main(argv: list[str]) -> int:
    if len(argv) == 1 and argv[0] in COMANDOS:
        return COMANDOS[argv[0]]()
    print("Uso: python -m app.comandos {migrar|emparejar|recotizar}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
