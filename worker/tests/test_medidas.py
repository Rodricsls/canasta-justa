from decimal import Decimal

import pytest

from worker.medidas import extraer_medida


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("946ml.", (Decimal(946), "ml")),
        ("5 L", (Decimal(5000), "ml")),
        ("1lt.", (Decimal(1000), "ml")),
        ("1.9lt.", (Decimal(1900), "ml")),
        ("1.5 kg", (Decimal(1500), "g")),
        ("1,5 kg", (Decimal(1500), "g")),
        ("110gr.", (Decimal(110), "g")),
        ("5lb.", (Decimal("2267.96"), "g")),
        ("16 oz", (Decimal("453.592"), "g")),
        ("4 Rollos", (Decimal(4), "rollo")),
        ("30und.", (Decimal(30), "unidad")),
        ("1000 Hojas", (Decimal(1000), "hoja")),
        ("6 x 355 ml", (Decimal(2130), "ml")),
        ("Cerveza Lata 355 ml 6 x 355 ml", (Decimal(2130), "ml")),
        ("142gr./und.", (Decimal(142), "g")),
        # Formatos de Walmart
        ("946 Ml", (Decimal(946), "ml")),
        ("1 Lt", (Decimal(1000), "ml")),
        ("Kit De Viaje Gum - 1unidad", (Decimal(1), "unidad")),
        ("Hisopos Zuum Adulto 150 Unds", (Decimal(150), "unidad")),
        ("Johnson Cotonetes 150Ea", (Decimal(150), "unidad")),
        ("Rasuradora Bic Comfort 3H Sensitive 2Uni", (Decimal(2), "unidad")),
        ("Cepillo Dental Oral-B - 1 Ud", (Decimal(1), "unidad")),
        ("Toallas Femeninas Saba - 22 Pzas", (Decimal(22), "unidad")),
        ("Saba con alas - 32 piezas", (Decimal(32), "unidad")),
        ("Esponja Supermax doble uso - 2 pack", (Decimal(2), "unidad")),
        ("Fabuloso Limón - 1 gal", (Decimal("3785.41"), "ml")),
        ("Leche Delactomy 3 Pack - 1000 ml", (Decimal(1000), "ml")),  # gana el volumen
        ("2.5 lts", (Decimal(2500), "ml")),
        ("Detergente Ariel", (None, None)),
        ("", (None, None)),
        (None, (None, None)),
    ],
)
def test_extraer_medida(texto, esperado):
    assert extraer_medida(texto) == esperado


def test_no_confunde_palabras_con_unidades():
    # "Mantequilla" o "Gel" no deben leerse como metros o gramos
    assert extraer_medida("Mantequilla Sin Sal Anchor") == (None, None)
