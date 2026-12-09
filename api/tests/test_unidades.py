from decimal import Decimal

import pytest

from app.unidades import formatear_presentacion, precio_unitario


@pytest.mark.parametrize(
    ("precio", "cantidad", "unidad", "esperado"),
    [
        ("22.90", "750", "ml", (Decimal("30.53"), "litro")),
        ("13.50", "1000", "ml", (Decimal("13.50"), "litro")),
        ("8.75", "110", "g", (Decimal("79.55"), "kg")),
        ("24.90", "4", "rollo", (Decimal("6.23"), "rollo")),
        ("10.00", "3", "unidad", (Decimal("3.33"), "unidad")),
        ("45.00", "200", "hoja", (Decimal("0.23"), "hoja")),
        ("30.00", "20", "metro", (Decimal("1.50"), "metro")),
    ],
)
def test_precio_unitario(precio, cantidad, unidad, esperado):
    assert precio_unitario(Decimal(precio), Decimal(cantidad), unidad) == esperado


def test_redondeo_hacia_arriba_en_la_mitad():
    # 0.125 por unidad -> 0.13 (ROUND_HALF_UP), no 0.12 (redondeo bancario)
    assert precio_unitario(Decimal("1.00"), Decimal(8), "unidad") == (Decimal("0.13"), "unidad")


@pytest.mark.parametrize(
    ("precio", "cantidad", "unidad"),
    [(None, "750", "ml"), ("10", None, "ml"), ("10", "0", "ml"), ("10", "750", None), ("10", "750", "oz")],
)
def test_sin_datos_suficientes(precio, cantidad, unidad):
    p = Decimal(precio) if precio is not None else None
    c = Decimal(cantidad) if cantidad is not None else None
    assert precio_unitario(p, c, unidad) == (None, None)


@pytest.mark.parametrize(
    ("cantidad", "unidad", "esperado"),
    [
        ("1000", "ml", "1 L"),
        ("750", "ml", "750 ml"),
        ("946.000", "ml", "946 ml"),
        ("1500", "g", "1.5 kg"),
        ("110", "g", "110 g"),
        ("4", "rollo", "4 rollos"),
        ("1", "unidad", "1 unidad"),
        ("6", "unidad", "6 unidades"),
    ],
)
def test_formatear_presentacion(cantidad, unidad, esperado):
    assert formatear_presentacion(Decimal(cantidad), unidad) == esperado


def test_presentacion_sin_medida():
    assert formatear_presentacion(None, None) is None
