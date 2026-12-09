"""Escribe cadenas, productos y precios del día. Idempotente: repetir el mismo día no duplica."""

from collections.abc import Iterable
from datetime import date

import psycopg

from .config import Cadena
from .vtex import Producto

SQL_CADENA = """
INSERT INTO cadenas (id, nombre, grupo_empresarial, url) VALUES (%s, %s, %s, %s)
ON CONFLICT (id) DO UPDATE SET nombre = EXCLUDED.nombre,
    grupo_empresarial = EXCLUDED.grupo_empresarial, url = EXCLUDED.url
"""

# La categoría no se actualiza: se queda la del primer día, para que un producto encontrado
# por otro término no salte de categoría. Si cambia el nombre se borra el embedding para que
# el comando emparejar (F04, api) lo recalcule.
SQL_PRODUCTO = """
INSERT INTO productos (cadena_id, sku_cadena, ean, nombre, marca, categoria, presentacion,
                       cantidad_medida, unidad_medida, url, imagen_url, activo, actualizado_en)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, true, now())
ON CONFLICT (cadena_id, sku_cadena) DO UPDATE SET
    ean = EXCLUDED.ean, nombre = EXCLUDED.nombre, marca = EXCLUDED.marca,
    presentacion = EXCLUDED.presentacion,
    cantidad_medida = EXCLUDED.cantidad_medida, unidad_medida = EXCLUDED.unidad_medida,
    url = EXCLUDED.url, imagen_url = EXCLUDED.imagen_url, activo = true, actualizado_en = now(),
    embedding = CASE WHEN productos.nombre IS DISTINCT FROM EXCLUDED.nombre
                     THEN NULL ELSE productos.embedding END
RETURNING id
"""

SQL_PRECIO = """
INSERT INTO precios (producto_id, fecha, precio, precio_regular, disponible)
VALUES (%s, %s, %s, %s, %s)
ON CONFLICT (producto_id, fecha) DO UPDATE SET precio = EXCLUDED.precio,
    precio_regular = EXCLUDED.precio_regular, disponible = EXCLUDED.disponible
"""


def deduplicar(productos: Iterable[Producto]) -> list[Producto]:
    """Un solo registro por SKU: gana el primero (el del primer término que lo encontró)."""
    vistos: dict[str, Producto] = {}
    for p in productos:
        vistos.setdefault(p.sku_cadena, p)
    return list(vistos.values())


def guardar_cadena(conn: psycopg.Connection, cadena: Cadena, productos: list[Producto], fecha: date) -> tuple[int, int]:
    """Guarda todo en una transacción (o savepoint). Devuelve (productos, precios) guardados."""
    n_productos = n_precios = 0
    with conn.transaction(), conn.cursor() as cur:
        cur.execute(SQL_CADENA, (cadena.id, cadena.nombre, cadena.grupo_empresarial, cadena.url))
        for p in deduplicar(productos):
            cur.execute(
                SQL_PRODUCTO,
                (p.cadena_id, p.sku_cadena, p.ean, p.nombre, p.marca, p.categoria, p.presentacion,
                 p.cantidad_medida, p.unidad_medida, p.url, p.imagen_url),
            )
            producto_id = cur.fetchone()[0]
            n_productos += 1
            if p.precio is not None:
                cur.execute(SQL_PRECIO, (producto_id, fecha, p.precio, p.precio_regular, p.disponible))
                n_precios += 1
    return n_productos, n_precios
