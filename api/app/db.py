"""Pool de conexiones a Postgres y dependencia de FastAPI para obtener una conexión."""

from collections.abc import Iterator

from fastapi import HTTPException
from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app import config

_pool: ConnectionPool | None = None


def abrir_pool() -> None:
    """Abre el pool sin esperar a la base: la api arranca aunque Postgres tarde."""
    global _pool
    url = config.database_url()
    if not url or _pool is not None:
        return
    _pool = ConnectionPool(url, min_size=1, max_size=5, open=False, kwargs={"row_factory": dict_row})
    _pool.open(wait=False)


def cerrar_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


def obtener_conexion() -> Iterator[Connection]:
    if _pool is None:
        raise HTTPException(status_code=503, detail="Base de datos no configurada")
    with _pool.connection() as conn:
        yield conn
