import dataclasses
from datetime import date
from decimal import Decimal

from worker.config import CADENAS
from worker.guardar import deduplicar, guardar_cadena
from worker.vtex import Producto

FECHA = date(2026, 12, 9)
LATORRE = CADENAS["latorre"]


def producto(sku: str, nombre: str = "Leche UHT Entera Prueba", **cambios) -> Producto:
    base = Producto(
        cadena_id="latorre", sku_cadena=sku, ean="7400000000001", nombre=nombre, marca="Prueba",
        categoria="abarrotes", presentacion="946ml.", cantidad_medida=Decimal(946), unidad_medida="ml",
        url="https://www.latorre.com.gt/x/p", imagen_url=None, precio=Decimal("13.15"),
        precio_regular=None, disponible=True,
    )
    return dataclasses.replace(base, **cambios)


def contar(conn, sku_prefijo: str = "prueba-") -> tuple[int, int]:
    n_prod = conn.execute(
        "SELECT count(*) FROM productos WHERE cadena_id = 'latorre' AND sku_cadena LIKE %s", (sku_prefijo + "%",)
    ).fetchone()[0]
    n_prec = conn.execute(
        "SELECT count(*) FROM precios pr JOIN productos p ON p.id = pr.producto_id "
        "WHERE p.cadena_id = 'latorre' AND p.sku_cadena LIKE %s",
        (sku_prefijo + "%",),
    ).fetchone()[0]
    return n_prod, n_prec


def test_deduplicar_gana_el_primero():
    a = producto("prueba-1", categoria="abarrotes")
    b = producto("prueba-1", categoria="limpieza")
    assert deduplicar([a, b, producto("prueba-2")]) == [a, producto("prueba-2")]


def test_idempotente(conn):
    lote = [producto("prueba-1"), producto("prueba-2"), producto("prueba-1")]
    assert guardar_cadena(conn, LATORRE, lote, FECHA) == (2, 2)
    assert contar(conn) == (2, 2)
    # Misma fecha otra vez, con precio nuevo: no duplica y actualiza
    assert guardar_cadena(conn, LATORRE, [producto("prueba-1", precio=Decimal("12.00"))], FECHA) == (1, 1)
    assert contar(conn) == (2, 2)
    precio = conn.execute(
        "SELECT pr.precio FROM precios pr JOIN productos p ON p.id = pr.producto_id "
        "WHERE p.sku_cadena = 'prueba-1' AND pr.fecha = %s", (FECHA,)
    ).fetchone()[0]
    assert precio == Decimal("12.00")
    # Otro día: nueva fila de precio, mismo producto
    guardar_cadena(conn, LATORRE, [producto("prueba-1")], date(2026, 12, 10))
    assert contar(conn) == (2, 3)


def test_sin_precio_guarda_el_producto_pero_no_el_precio(conn):
    assert guardar_cadena(conn, LATORRE, [producto("prueba-3", precio=None)], FECHA) == (1, 0)
    assert contar(conn) == (1, 0)


def test_categoria_no_cambia_entre_corridas(conn):
    guardar_cadena(conn, LATORRE, [producto("prueba-4", categoria="abarrotes")], FECHA)
    guardar_cadena(conn, LATORRE, [producto("prueba-4", categoria="limpieza")], FECHA)
    categoria = conn.execute("SELECT categoria FROM productos WHERE sku_cadena = 'prueba-4'").fetchone()[0]
    assert categoria == "abarrotes"


def test_cambio_de_nombre_limpia_embedding(conn):
    guardar_cadena(conn, LATORRE, [producto("prueba-5")], FECHA)
    vector = "[" + ",".join(["0.1"] * 384) + "]"
    conn.execute("UPDATE productos SET embedding = %s::vector WHERE sku_cadena = 'prueba-5'", (vector,))

    def tiene_embedding() -> bool:
        return conn.execute(
            "SELECT embedding IS NOT NULL FROM productos WHERE sku_cadena = 'prueba-5'"
        ).fetchone()[0]

    guardar_cadena(conn, LATORRE, [producto("prueba-5")], FECHA)  # mismo nombre: se conserva
    assert tiene_embedding()
    guardar_cadena(conn, LATORRE, [producto("prueba-5", nombre="Leche UHT Entera Prueba 1L")], FECHA)
    assert not tiene_embedding()
