"""Utilidades compartidas: lectura de casos y consultas de solo lectura a la base local.

Las consultas se pasan a los scorers como funciones, así las pruebas no necesitan Postgres.
"""
from __future__ import annotations

import json
import os
from decimal import Decimal
from functools import cache
from pathlib import Path
from typing import Callable

RAIZ = Path(__file__).resolve().parent


def leer_jsonl(ruta: Path) -> list[dict]:
    with open(ruta, encoding="utf-8") as f:
        return [json.loads(linea) for linea in f if linea.strip()]


def leer_modelos(ruta: Path = RAIZ / "modelos.txt") -> list[str]:
    lineas = (l.strip() for l in ruta.read_text(encoding="utf-8").splitlines())
    return [l for l in lineas if l and not l.startswith("#")]


def conectar():
    import psycopg

    return psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)


def consultas_bd(conn) -> tuple[Callable[[int], set[str]], Callable[[int, str], Decimal | None]]:
    """Devuelve (productos_del_grupo, precio_de) con caché, sobre `producto_grupo` y `precios`."""

    @cache
    def productos_del_grupo(grupo_id: int) -> frozenset[str]:
        filas = conn.execute(
            "SELECT p.cadena_id || ':' || p.sku_cadena FROM producto_grupo pg "
            "JOIN productos p ON p.id = pg.producto_id WHERE pg.grupo_id = %s",
            (grupo_id,),
        ).fetchall()
        return frozenset(f[0] for f in filas)

    @cache
    def precio_de(producto_id: int, fecha: str) -> Decimal | None:
        fila = conn.execute(
            "SELECT precio FROM precios WHERE producto_id = %s AND fecha = %s", (producto_id, fecha)
        ).fetchone()
        return fila[0] if fila else None

    return productos_del_grupo, precio_de
