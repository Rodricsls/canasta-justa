"""Exporta los precios de una fecha a db/datos/10_precios_AAAA-MM-DD.sql (fotografía para la demo).

Los ids cambian entre bases: los precios se enlazan por (cadena_id, sku_cadena). Sin embedding:
lo calcula el comando emparejar (F04). Todo valor pasa por psycopg.sql.Literal (sin concatenar).
"""

from datetime import date
from pathlib import Path

import psycopg
from psycopg import sql

COLUMNAS_PRODUCTO = (
    "cadena_id", "sku_cadena", "ean", "nombre", "marca", "categoria", "presentacion",
    "cantidad_medida", "unidad_medida", "url", "imagen_url",
)

CONSULTA = sql.SQL(
    "SELECT {columnas}, pr.precio, pr.precio_regular, pr.disponible "
    "FROM precios pr JOIN productos p ON p.id = pr.producto_id "
    "WHERE pr.fecha = %s ORDER BY p.cadena_id, p.sku_cadena"
).format(columnas=sql.SQL(", ").join(sql.Identifier("p", c) for c in COLUMNAS_PRODUCTO))


def generar_sql(conn: psycopg.Connection, fecha: date) -> tuple[str, int]:
    """Devuelve (texto SQL, número de precios) para la fecha."""

    def lit(valor) -> str:
        return sql.Literal(valor).as_string(conn)

    filas = conn.execute(CONSULTA, (fecha,)).fetchall()
    lineas = [
        f"-- Fotografía de precios del {fecha.isoformat()} generada por el worker (F10).",
        "-- Se carga al crear el volumen local, después de 00_cadenas.sql. Idempotente.",
        "BEGIN;",
    ]
    columnas = ", ".join(COLUMNAS_PRODUCTO)
    for fila in filas:
        producto, (precio, precio_regular, disponible) = fila[: len(COLUMNAS_PRODUCTO)], fila[len(COLUMNAS_PRODUCTO):]
        cadena_id, sku = producto[0], producto[1]
        valores = ", ".join(lit(v) for v in producto)
        lineas.append(
            f"INSERT INTO productos ({columnas}) VALUES ({valores}) "
            "ON CONFLICT (cadena_id, sku_cadena) DO NOTHING;"
        )
        lineas.append(
            "INSERT INTO precios (producto_id, fecha, precio, precio_regular, disponible) "
            f"SELECT p.id, {lit(fecha)}, {lit(precio)}, {lit(precio_regular)}::numeric, {lit(disponible)} "
            f"FROM productos p WHERE p.cadena_id = {lit(cadena_id)} AND p.sku_cadena = {lit(sku)} "
            "ON CONFLICT DO NOTHING;"
        )
    lineas.append("COMMIT;")
    return "\n".join(lineas) + "\n", len(filas)


def exportar(conn: psycopg.Connection, fecha: date, salida: Path) -> tuple[Path, int]:
    texto, n = generar_sql(conn, fecha)
    salida.mkdir(parents=True, exist_ok=True)
    archivo = salida / f"10_precios_{fecha.isoformat()}.sql"
    archivo.write_text(texto, encoding="utf-8", newline="\n")
    return archivo, n
