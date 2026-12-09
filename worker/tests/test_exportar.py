from datetime import date
from decimal import Decimal

from test_guardar import LATORRE, contar, producto

from worker.exportar import exportar, generar_sql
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


def test_fecha_sin_precios(conn):
    texto, n = generar_sql(conn, date(1999, 1, 1))
    assert n == 0
    assert texto.strip().endswith("COMMIT;")
