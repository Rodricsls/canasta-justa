"""Conexión a Postgres para las pruebas de base: transacción que se revierte al final.

Sin DATABASE_URL, las pruebas que usan `conn` se saltan. El esquema (db/esquema.sql) debe estar
aplicado (en CI lo aplica un paso antes de pytest; en local, docker compose al crear el volumen).
"""

import os

import pytest


@pytest.fixture
def conn():
    url = os.environ.get("DATABASE_URL")
    if not url:
        pytest.skip("sin DATABASE_URL: se omiten las pruebas de base")
    import psycopg

    # force_rollback: la transacción externa siempre se revierte; las de guardar_cadena quedan
    # como savepoints dentro de ella (sin esto, conn.transaction() haría COMMIT de verdad).
    with psycopg.connect(url) as conexion, conexion.transaction(force_rollback=True):
        yield conexion
