from datetime import date
from decimal import Decimal

from test_guardar import LATORRE, contar, producto

from worker.exportar import exportar, exportar_grupos, generar_sql
from worker.guardar import guardar_cadena

FECHA = date(2026, 12, 9)


def test_exportar_recrea_los_precios_y_aguanta_comillas(conn, tmp_path):
    lote = [
        producto("prueba-e1", nombre="Pringles Sour Cream & Onion"),
        producto("prueba-e2", nombre="Salsa D'Gari", marca="D'Gari", ean=None, precio=Decimal("9.50"),
                 precio_regular=Decimal("12.00"), disponible=False, cantidad_medida=None, unidad_medida=None,
                 presentacion=None),
    ]
    guardar_cadena(conn, LATORRE, lote, FECHA)
    archivo, n = exportar(conn, FECHA, tmp_path)
    assert archivo.name == "10_precios_2026-12-09.sql"
    assert n >= 2
    texto = archivo.read_text(encoding="utf-8")
    assert "D''Gari" in texto  # comilla escapada por psycopg.sql.Literal

    # Base "vacía" para estos productos: se borran y se recrean desde el archivo
    conn.execute("DELETE FROM productos WHERE sku_cadena LIKE 'prueba-e%'")
    assert contar(conn, "prueba-e") == (0, 0)
    cuerpo = texto.replace("BEGIN;", "").replace("COMMIT;", "")  # ya estamos en la transacción de la prueba
    conn.execute(cuerpo)
    assert contar(conn, "prueba-e") == (2, 2)

    fila = conn.execute(
        "SELECT p.nombre, p.marca, p.ean, pr.precio, pr.precio_regular, pr.disponible "
        "FROM productos p JOIN precios pr ON pr.producto_id = p.id "
        "WHERE p.sku_cadena = 'prueba-e2' AND pr.fecha = %s", (FECHA,)
    ).fetchone()
    assert fila == ("Salsa D'Gari", "D'Gari", None, Decimal("9.50"), Decimal("12.00"), False)

    # Cargarlo dos veces no duplica
    conn.execute(cuerpo)
    assert contar(conn, "prueba-e") == (2, 2)


def test_exportar_grupos_se_recargan_por_sku(conn, tmp_path):
    guardar_cadena(conn, LATORRE, [producto("prueba-g1", nombre="Leche D'Gari 1 L")], FECHA)
    vector = "[" + ",".join(["0.5"] * 384) + "]"
    gid = conn.execute(
        "INSERT INTO grupos (nombre, marca, categoria, cantidad_medida, unidad_medida, embedding) "
        "VALUES ('Leche D''Gari', 'D''Gari', 'abarrotes', 1000, 'ml', %s::vector) RETURNING id",
        (vector,),
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO producto_grupo (producto_id, grupo_id, confianza, metodo) "
        "SELECT id, %s, 0.950, 'llm' FROM productos WHERE sku_cadena = 'prueba-g1'",
        (gid,),
    )

    archivo, n_grupos, n_enlaces = exportar_grupos(conn, tmp_path)
    assert archivo.name == "20_grupos.sql"
    assert n_grupos >= 1 and n_enlaces >= 1
    texto = archivo.read_text(encoding="utf-8")
    assert "D''Gari" in texto

    # Se borra el grupo y se recrea desde el archivo; el producto se busca por su sku
    conn.execute("DELETE FROM grupos WHERE id = %s", (gid,))
    cuerpo = texto.replace("BEGIN;", "").replace("COMMIT;", "")
    conn.execute(cuerpo)
    fila = conn.execute(
        "SELECT g.nombre, g.marca, g.embedding IS NOT NULL, pg.confianza, pg.metodo "
        "FROM producto_grupo pg JOIN grupos g ON g.id = pg.grupo_id JOIN productos p ON p.id = pg.producto_id "
        "WHERE p.sku_cadena = 'prueba-g1'"
    ).fetchone()
    assert fila == ("Leche D'Gari", "D'Gari", True, Decimal("0.950"), "llm")
    # La secuencia queda por delante de los ids cargados
    siguiente = conn.execute("SELECT nextval(pg_get_serial_sequence('grupos', 'id'))").fetchone()[0]
    assert siguiente > gid


def test_fecha_sin_precios(conn):
    texto, n = generar_sql(conn, date(1999, 1, 1))
    assert n == 0
    assert texto.strip().endswith("COMMIT;")
