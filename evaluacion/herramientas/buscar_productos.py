"""Busca productos en la base local para etiquetar `productos_aceptables`.

    python herramientas/buscar_productos.py "leche foremost"

Imprime `cadena:sku`, EAN, nombre, presentación y último precio.
"""
import os
import sys

import psycopg

termino = " ".join(sys.argv[1:])
with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    filas = conn.execute(
        """
        SELECT p.cadena_id || ':' || p.sku_cadena, coalesce(p.ean, ''), p.nombre, coalesce(p.presentacion, ''),
               (SELECT precio FROM precios pr WHERE pr.producto_id = p.id ORDER BY fecha DESC LIMIT 1)
        FROM productos p
        WHERE p.activo AND p.nombre ILIKE ALL (%s)
        ORDER BY p.cadena_id, p.nombre LIMIT 40
        """,
        ([f"%{palabra}%" for palabra in termino.split()],),
    ).fetchall()
for clave, ean, nombre, presentacion, precio in filas:
    print(f"{clave:18} {ean:14} Q{precio or '-':>7}  {nombre} [{presentacion}]")
