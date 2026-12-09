"""Precio unitario y presentación. Funciones puras: el código calcula, la IA nunca."""

from decimal import ROUND_HALF_UP, Decimal

# unidad_medida del esquema -> (unidad de referencia, factor)
_REFERENCIA = {
    "ml": ("litro", Decimal(1000)),
    "g": ("kg", Decimal(1000)),
    "unidad": ("unidad", Decimal(1)),
    "rollo": ("rollo", Decimal(1)),
    "hoja": ("hoja", Decimal(1)),
    "metro": ("metro", Decimal(1)),
}

_PLURAL = {"unidad": "unidades", "rollo": "rollos", "hoja": "hojas", "metro": "metros"}

DOS_DECIMALES = Decimal("0.01")


def redondear(valor: Decimal) -> Decimal:
    return valor.quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)


def precio_unitario(
    precio: Decimal | None, cantidad: Decimal | None, unidad: str | None
) -> tuple[Decimal | None, str | None]:
    """Q por unidad de referencia: 22.90 por 750 ml -> (30.53, 'litro')."""
    if precio is None or cantidad is None or unidad not in _REFERENCIA:
        return None, None
    cantidad = Decimal(cantidad)
    if cantidad <= 0:
        return None, None
    referencia, factor = _REFERENCIA[unidad]
    return redondear(Decimal(precio) / cantidad * factor), referencia


def _numero(valor: Decimal) -> str:
    """1000 -> '1000', 1.5 -> '1.5', 946.000 -> '946'."""
    texto = format(Decimal(valor).normalize(), "f")
    return texto


def formatear_presentacion(cantidad: Decimal | None, unidad: str | None) -> str | None:
    """1000 ml -> '1 L', 750 ml -> '750 ml', 1500 g -> '1.5 kg', 4 rollo -> '4 rollos'."""
    if cantidad is None or unidad is None:
        return None
    cantidad = Decimal(cantidad)
    if unidad == "ml":
        return f"{_numero(cantidad / 1000)} L" if cantidad >= 1000 else f"{_numero(cantidad)} ml"
    if unidad == "g":
        return f"{_numero(cantidad / 1000)} kg" if cantidad >= 1000 else f"{_numero(cantidad)} g"
    if unidad in _PLURAL:
        nombre = unidad if cantidad == 1 else _PLURAL[unidad]
        return f"{_numero(cantidad)} {nombre}"
    return f"{_numero(cantidad)} {unidad}"


# Unidades que puede devolver el modelo -> (unidad base del esquema, factor)
_A_BASE = {
    "ml": ("ml", Decimal(1)),
    "l": ("ml", Decimal(1000)),
    "g": ("g", Decimal(1)),
    "kg": ("g", Decimal(1000)),
    "lb": ("g", Decimal("453.592")),
    "oz": ("g", Decimal("28.3495")),
    "unidad": ("unidad", Decimal(1)),
    "rollo": ("rollo", Decimal(1)),
    "hoja": ("hoja", Decimal(1)),
    "metro": ("metro", Decimal(1)),
}


def a_unidad_base(valor: float | Decimal | None, unidad: str | None) -> tuple[Decimal, str] | None:
    """2 l -> (2000, 'ml'); 1 lb -> (453.592, 'g'). None si falta o no se reconoce."""
    if valor is None or unidad not in _A_BASE:
        return None
    valor = Decimal(str(valor))
    if valor <= 0:
        return None
    base, factor = _A_BASE[unidad]
    return valor * factor, base
