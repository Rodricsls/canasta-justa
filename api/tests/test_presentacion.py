"""Elección de presentación (medida) y equivalentes, sin base."""

from datetime import date
from decimal import Decimal

from app.cotizacion import resolver_item
from app.unidades import a_unidad_base

F = date(2026, 12, 8)
GRUPOS = {
    9001: {"nombre": "Leche entera La Vaquita 1 L", "cantidad_medida": Decimal(1000), "unidad_medida": "ml", "presentacion": "1 L"},
    9005: {"nombre": "Leche entera La Vaquita 2 L", "cantidad_medida": Decimal(2000), "unidad_medida": "ml", "presentacion": "2 L"},
    9006: {"nombre": "Arroz Campo Verde 1 lb", "cantidad_medida": Decimal(454), "unidad_medida": "g", "presentacion": "454 g"},
    9007: {"nombre": "Arroz Gallo Dorado 1 lb", "cantidad_medida": Decimal(454), "unidad_medida": "g", "presentacion": "454 g"},
}


def fila(producto_id: int, precio: str, disponible: bool = True) -> dict:
    return {"producto_id": producto_id, "nombre_en_cadena": f"p{producto_id}", "precio": Decimal(precio),
            "disponible": disponible, "fecha": F}


PRECIOS = {
    9001: {"walmart": fila(90011, "13.50"), "latorre": fila(90021, "12.95")},
    9005: {"walmart": fila(90015, "26.20"), "latorre": fila(90025, "26.50")},
    9006: {"walmart": fila(90016, "6.25"), "latorre": fila(90026, "6.40")},
    9007: {"walmart": fila(90017, "6.50"), "latorre": fila(90027, "6.10")},
}
CADENAS = ["latorre", "walmart"]


def test_a_unidad_base():
    assert a_unidad_base(2, "l") == (Decimal(2000), "ml")
    assert a_unidad_base(1, "lb") == (Decimal("453.592"), "g")
    assert a_unidad_base(16, "oz") == (Decimal("453.5920"), "g")
    assert a_unidad_base(None, "l") is None
    assert a_unidad_base(2, "galón") is None


def test_dos_litros_elige_por_cadena():
    item = resolver_item(0, "2 litros de leche", [9001, 9005], GRUPOS, PRECIOS, CADENAS, 1, (Decimal(2000), "ml"))
    walmart, latorre = item.por_cadena["walmart"], item.por_cadena["latorre"]
    assert (walmart.grupo_id, walmart.unidades, walmart.costo) == (9005, 1, Decimal("26.20"))
    assert (latorre.grupo_id, latorre.unidades, latorre.costo) == (9001, 2, Decimal("25.90"))
    # la cadena más barata es La Torre: el ítem informa 2 × 1 L
    assert item.grupo_id == 9001 and item.cantidad == 2
    assert item.presentacion_por_confirmar == "2 × 1 L"


def test_litro_y_medio_redondea_hacia_arriba():
    item = resolver_item(0, "1.5 l", [9001], GRUPOS, PRECIOS, CADENAS, 1, (Decimal(1500), "ml"))
    assert item.cantidad == 2 and item.presentacion_por_confirmar == "2 × 1 L"


def test_unidad_incompatible_ignora_la_medida():
    item = resolver_item(0, "leche", [9001], GRUPOS, PRECIOS, CADENAS, 3, (Decimal(500), "g"))
    assert item.cantidad == 3 and item.presentacion_por_confirmar is None


def test_sin_medida_no_hay_presentacion_por_confirmar():
    item = resolver_item(0, "leche", [9001], GRUPOS, PRECIOS, CADENAS, 2)
    assert item.cantidad == 2 and item.presentacion_por_confirmar is None
    assert item.por_cadena["latorre"].costo == Decimal("25.90")


def test_generico_el_mas_barato_en_cada_cadena():
    item = resolver_item(1, "arroz", [9006, 9007], GRUPOS, PRECIOS, CADENAS, 1, nombre_generico="Arroz 1 lb")
    assert item.equivalente is True
    assert item.por_cadena["walmart"].grupo_id == 9006  # 6.25 < 6.50
    assert item.por_cadena["latorre"].grupo_id == 9007  # 6.10 < 6.40
    assert item.grupo_id == 9007  # el de la cadena más barata
    assert item.nombre == "Arroz 1 lb (el más barato en cada cadena)"


def test_no_disponible_no_cuenta():
    precios = {9001: {"walmart": fila(90011, "13.50", disponible=False), "latorre": fila(90021, "12.95")}}
    item = resolver_item(0, "leche", [9001], GRUPOS, precios, CADENAS, 1)
    assert item.por_cadena["walmart"] is None
