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


# --- Grupos (resultado del comando emparejar de la api, F04) ---------------------------------
#
# grupos se exporta con su id y su embedding (la búsqueda semántica usa grupos.embedding).
# producto_grupo se enlaza por (cadena_id, sku_cadena), como los precios, porque los ids de
# productos dependen del orden de carga. Al final la secuencia de grupos avanza para que el
# próximo emparejar no choque con los ids cargados (setval nunca la retrocede).

COLUMNAS_GRUPO = ("id", "nombre", "marca", "categoria", "cantidad_medida", "unidad_medida")

CONSULTA_GRUPOS = sql.SQL("SELECT {columnas}, g.embedding::text FROM grupos g ORDER BY g.id").format(
    columnas=sql.SQL(", ").join(sql.Identifier("g", c) for c in COLUMNAS_GRUPO)
)

CONSULTA_PRODUCTO_GRUPO = sql.SQL(
    "SELECT p.cadena_id, p.sku_cadena, pg.grupo_id, pg.confianza, pg.metodo, pg.creado_en "
    "FROM producto_grupo pg JOIN productos p ON p.id = pg.producto_id "
    "ORDER BY pg.grupo_id, p.cadena_id, p.sku_cadena"
)


def generar_sql_grupos(conn: psycopg.Connection) -> tuple[str, int, int]:
    """Devuelve (texto SQL, número de grupos, número de productos agrupados)."""

    def lit(valor) -> str:
        return sql.Literal(valor).as_string(conn)

    grupos = conn.execute(CONSULTA_GRUPOS).fetchall()
    enlaces = conn.execute(CONSULTA_PRODUCTO_GRUPO).fetchall()
    lineas = [
        "-- Grupos de productos entre cadenas (resultado de `python -m app.comandos emparejar`, F04),",
        "-- exportados por el worker. Se cargan después de las fotografías de precios (10_*.sql).",
        "BEGIN;",
    ]
    columnas = ", ".join(COLUMNAS_GRUPO)
    for fila in grupos:
        *valores, embedding = fila
        vector = f"{lit(embedding)}::vector" if embedding is not None else "NULL"
        lineas.append(
            f"INSERT INTO grupos ({columnas}, embedding) VALUES ({', '.join(lit(v) for v in valores)}, {vector}) "
            "ON CONFLICT (id) DO NOTHING;"
        )
    for cadena_id, sku, grupo_id, confianza, metodo, creado_en in enlaces:
        lineas.append(
            "INSERT INTO producto_grupo (producto_id, grupo_id, confianza, metodo, creado_en) "
            f"SELECT p.id, {lit(grupo_id)}, {lit(confianza)}, {lit(metodo)}, {lit(creado_en)} "
            f"FROM productos p WHERE p.cadena_id = {lit(cadena_id)} AND p.sku_cadena = {lit(sku)} "
            "ON CONFLICT DO NOTHING;"
        )
    lineas.append(
        "SELECT setval(pg_get_serial_sequence('grupos', 'id'), "
        "GREATEST((SELECT COALESCE(max(id), 1) FROM grupos), "
        "(SELECT last_value FROM grupos_id_seq)));"
    )
    lineas.append("COMMIT;")
    return "\n".join(lineas) + "\n", len(grupos), len(enlaces)


def exportar_grupos(conn: psycopg.Connection, salida: Path) -> tuple[Path, int, int]:
    texto, n_grupos, n_enlaces = generar_sql_grupos(conn)
    salida.mkdir(parents=True, exist_ok=True)
    archivo = salida / "20_grupos.sql"
    archivo.write_text(texto, encoding="utf-8", newline="\n")
    return archivo, n_grupos, n_enlaces
