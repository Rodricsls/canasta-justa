"""Configuración del worker: variables de entorno y cadenas conocidas (F10)."""

import os
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from zoneinfo import ZoneInfo

USER_AGENT_POR_DEFECTO = "CanastaJustaBot/1.0 (+https://github.com/Rodricsls/canasta-justa)"
PAUSA_POR_DEFECTO = 2.0
PAGINAS_POR_TERMINO = 1
RESULTADOS_POR_PAGINA = 50  # máximo que acepta la API de VTEX por solicitud
ZONA_HORARIA = ZoneInfo("America/Guatemala")

ABARROTES = frozenset({"abarrotes"})
LIMPIEZA = frozenset({"limpieza"})
CUIDADO_PERSONAL = frozenset({"cuidado_personal"})


def normalizar(texto: str) -> str:
    """Minúsculas y sin tildes, para comparar nombres de departamentos y términos."""
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return " ".join(sin_tildes.lower().split())


@dataclass(frozen=True)
class Cadena:
    id: str
    nombre: str
    grupo_empresarial: str
    url: str
    # Ruta en el árbol de la tienda ("departamento/subcategoría/...") -> categorías del contrato
    # que puede contener. Gana el prefijo más largo que coincida. Un producto cuya ruta no
    # coincide, o no admite la categoría del término que lo encontró, se descarta
    # (p. ej. "aceite" trae un limpiador de muebles; "jabón" trae jabón para ropa).
    rutas: dict[str, frozenset[str]] = field(default_factory=dict)

    def admite(self, ruta: str, categoria: str) -> bool:
        partes = [normalizar(p) for p in ruta.strip("/").split("/") if p.strip()]
        for n in range(len(partes), 0, -1):
            permitidas = self.rutas.get("/".join(partes[:n]))
            if permitidas is not None:
                return categoria in permitidas
        return False


# Igual que db/datos/00_cadenas.sql. La revisión de términos de uso de cada sitio está en el
# repo de documentación (F10/revision-sitios.md). Walmart se usa por decisión del equipo, solo
# con fines académicos (ADR-014): una corrida al día, con pausa y User-Agent que nos identifica.
CADENAS: dict[str, Cadena] = {
    "walmart": Cadena(
        id="walmart",
        nombre="Walmart",
        grupo_empresarial="Walmart de México y Centroamérica",
        url="https://www.walmart.com.gt",
        rutas={
            "abarrotes": ABARROTES,
            "lacteos": ABARROTES,
            "panaderia y tortilleria": ABARROTES,
            "limpieza": LIMPIEZA,
            "limpieza/papel higienico": CUIDADO_PERSONAL,
            "higiene y belleza": CUIDADO_PERSONAL,
            "bebes y ninos/panales": CUIDADO_PERSONAL,
            "bebes y ninos/higiene del bebe": CUIDADO_PERSONAL,
            "farmacia/dermatologia": CUIDADO_PERSONAL,  # protector solar
            "farmacia/primeros auxilios": CUIDADO_PERSONAL,  # hisopos
            "farmacia/cuidado de pies": CUIDADO_PERSONAL,  # talco
        },
    ),
    "latorre": Cadena(
        id="latorre",
        nombre="La Torre",
        grupo_empresarial="Unisuper",
        url="https://www.latorre.com.gt",
        rutas={
            "abarrotes": ABARROTES,
            "leches, huevos y derivados": ABARROTES,
            "quesos y embutidos": ABARROTES,
            "panaderia y reposteria": ABARROTES,
            "snacks y confiteria": ABARROTES,
            "limpieza y cuidado del hogar": LIMPIEZA,
            # El papel higiénico está dentro de limpieza, pero el contrato lo pone en cuidado personal.
            "limpieza y cuidado del hogar/desechables/papel higienico": CUIDADO_PERSONAL,
            "cuidado personal y belleza": CUIDADO_PERSONAL,
            "bebes": CUIDADO_PERSONAL,  # pañales y toallitas
        },
    ),
}


def cadenas_activas() -> list[str]:
    return [c.strip() for c in os.environ.get("CADENAS_ACTIVAS", "").split(",") if c.strip()]


def user_agent() -> str:
    return os.environ.get("SCRAPER_USER_AGENT") or USER_AGENT_POR_DEFECTO


def pausa_segundos() -> float:
    valor = os.environ.get("SCRAPER_PAUSA_SEGUNDOS")
    return float(valor) if valor else PAUSA_POR_DEFECTO


def hoy_guatemala() -> date:
    """Fecha local: una corrida a medianoche UTC todavía es 'ayer' en Guatemala."""
    return datetime.now(ZONA_HORARIA).date()
