"""Extrae la medida de un texto ("946ml.", "1.5 kg", "6 x 355 ml") en unidades del contrato.

Unidades del contrato (esquema.sql): ml, g, unidad, rollo, hoja, metro.
"""

import re
from decimal import Decimal

# unidad leída -> (unidad del contrato, factor)
_CONVERSION: dict[str, tuple[str, Decimal]] = {}
for _alias, _destino in [
    (("ml",), ("ml", Decimal(1))),
    (("l", "lt", "lts", "litro", "litros"), ("ml", Decimal(1000))),
    (("gal", "galon", "galón", "galones"), ("ml", Decimal("3785.41"))),
    (("g", "gr", "grs", "gramo", "gramos"), ("g", Decimal(1))),
    (("kg", "kilo", "kilos"), ("g", Decimal(1000))),
    (("lb", "lbs", "libra", "libras"), ("g", Decimal("453.592"))),
    (("oz",), ("g", Decimal("28.3495"))),
    (("rollo", "rollos"), ("rollo", Decimal(1))),
    (("hoja", "hojas"), ("hoja", Decimal(1))),
    (("m", "mts", "metro", "metros"), ("metro", Decimal(1))),
    (
        ("unidad", "unidades", "und", "unds", "un", "uds", "ud", "unid", "uni", "ea",
         "pieza", "piezas", "pza", "pzas", "pzs", "pack", "packs"),
        ("unidad", Decimal(1)),
    ),
]:
    for _a in _alias:
        _CONVERSION[_a] = _destino

# Alternativas de la más larga a la más corta, para que "lts" no se lea como "l".
_UNIDAD = "|".join(sorted((re.escape(a) for a in _CONVERSION), key=len, reverse=True))
_NUMERO = r"\d+(?:[.,]\d+)?"
_MEDIDA = re.compile(rf"({_NUMERO})\s*({_UNIDAD})\b\.?", re.IGNORECASE)
_PAQUETE = re.compile(rf"(\d+)\s*[x×]\s*({_NUMERO})\s*({_UNIDAD})\b\.?", re.IGNORECASE)

# Si un texto trae varias medidas ("3 Pack - 1000 ml"), gana la de volumen o peso.
_PRIORIDAD = {"ml": 0, "g": 0, "rollo": 1, "hoja": 1, "metro": 1, "unidad": 2}
_TRES_DECIMALES = Decimal("0.001")


def _a_decimal(numero: str) -> Decimal:
    return Decimal(numero.replace(",", "."))


def _convertir(cantidad: Decimal, unidad: str) -> tuple[Decimal, str]:
    destino, factor = _CONVERSION[unidad.lower()]
    total = (cantidad * factor).quantize(_TRES_DECIMALES).normalize()
    return total, destino


def extraer_medida(texto: str | None) -> tuple[Decimal, str] | tuple[None, None]:
    """Devuelve (cantidad, unidad) normalizadas o (None, None) si no reconoce una medida.

    Un paquete "N x M unidad" cuenta como N × M y gana sobre las demás medidas. Si no hay
    paquete y hay varias medidas, gana la primera de volumen o peso.
    """
    if not texto:
        return None, None
    paquete = _PAQUETE.search(texto)
    if paquete:
        n, cantidad, unidad = paquete.groups()
        return _convertir(Decimal(n) * _a_decimal(cantidad), unidad)
    medidas = [_convertir(_a_decimal(c), u) for c, u in _MEDIDA.findall(texto)]
    if not medidas:
        return None, None
    return min(medidas, key=lambda m: _PRIORIDAD[m[1]])  # min es estable: la primera gana en empate
