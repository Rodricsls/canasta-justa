"""Cliente de la API pública de catálogo de VTEX y parser de sus productos (F10).

Ruta usada: /api/catalog_system/pub/products/search (no prohibida por robots.txt).
"""

import logging
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from urllib.parse import quote

import httpx

from .medidas import extraer_medida

log = logging.getLogger(__name__)

RUTA_BUSQUEDA = "/api/catalog_system/pub/products/search"
ESPECIFICACIONES_MEDIDA = ("Contenido Neto", "Tamaño (Gramaje, Volumen)")
REINTENTOS = 2
ESPERA_POR_DEFECTO = 30.0
_CENTAVOS = Decimal("0.01")
_PACK = re.compile(r"(\d+)\s*pack\b", re.IGNORECASE)
_PAPEL_EN_ROLLOS = re.compile(r"papel\s+(higi[eé]nico|toalla|de\s+cocina)", re.IGNORECASE)


@dataclass(frozen=True)
class Producto:
    cadena_id: str
    sku_cadena: str
    ean: str | None
    nombre: str
    marca: str | None
    categoria: str
    presentacion: str | None
    cantidad_medida: Decimal | None
    unidad_medida: str | None
    url: str | None
    imagen_url: str | None
    precio: Decimal | None  # None: sin precio ese día (no se guarda fila en precios)
    precio_regular: Decimal | None
    disponible: bool


class ClienteVtex:
    """Busca productos por término. Una pausa entre solicitudes y reintentos ante 429/5xx."""

    def __init__(
        self,
        url_base: str,
        user_agent: str,
        pausa: float,
        transporte: httpx.BaseTransport | None = None,
        dormir: Callable[[float], None] = time.sleep,
    ):
        self.url_base = url_base.rstrip("/")
        self.pausa = pausa
        self.dormir = dormir
        self.solicitudes = 0
        self._http = httpx.Client(
            timeout=20,
            headers={"User-Agent": user_agent, "Accept": "application/json"},
            transport=transporte,
        )

    def cerrar(self) -> None:
        self._http.close()

    def buscar(self, termino: str, desde: int, hasta: int) -> list[dict] | None:
        """Devuelve los productos o None si el término no se pudo consultar (se omite)."""
        # VTEX rechaza "+" como espacio (400): se codifica con %20.
        url = (
            f"{self.url_base}{RUTA_BUSQUEDA}?ft={quote(termino)}"
            f"&_from={desde}&_to={hasta}&O=OrderByTopSaleDESC"
        )
        for intento in range(REINTENTOS + 1):
            if self.solicitudes:
                self.dormir(self.pausa)
            self.solicitudes += 1
            try:
                respuesta = self._http.get(url)
            except httpx.TransportError as error:
                log.warning("'%s': error de red (%s), intento %d", termino, error, intento + 1)
                espera = ESPERA_POR_DEFECTO
            else:
                if respuesta.status_code in (200, 206):  # VTEX responde 206 con resultados parciales
                    return respuesta.json()
                if respuesta.status_code != 429 and respuesta.status_code < 500:
                    log.warning("'%s': HTTP %d, se omite", termino, respuesta.status_code)
                    return None
                espera = _retry_after(respuesta) or ESPERA_POR_DEFECTO
                log.warning("'%s': HTTP %d, intento %d", termino, respuesta.status_code, intento + 1)
            if intento < REINTENTOS:
                self.dormir(espera)
        log.warning("'%s': sin respuesta después de %d reintentos, se omite", termino, REINTENTOS)
        return None


def _retry_after(respuesta: httpx.Response) -> float | None:
    try:
        return float(respuesta.headers["Retry-After"])
    except (KeyError, ValueError):
        return None


def ruta_categoria(producto: dict) -> str:
    """Ruta más específica del árbol de la tienda: 'Abarrotes/Granos/Arroz'."""
    rutas = producto.get("categories") or []
    if not rutas:
        return ""
    return max(rutas, key=len).strip("/")


def _dinero(valor) -> Decimal:
    return Decimal(str(valor)).quantize(_CENTAVOS)


def _texto_medida(producto: dict) -> str | None:
    for nombre in ESPECIFICACIONES_MEDIDA:
        valor = producto.get(nombre)
        if isinstance(valor, list) and valor:
            return str(valor[0]).strip()
        if isinstance(valor, str) and valor.strip():
            return valor.strip()
    return None


def _medida(producto: dict, nombre: str):
    """(presentacion, cantidad, unidad) desde la especificación o, si falta, desde el nombre."""
    texto = _texto_medida(producto)
    cantidad, unidad = extraer_medida(texto)
    if cantidad is None:
        texto = None
        cantidad, unidad = extraer_medida(nombre)
        if cantidad is not None:
            texto = nombre
    if cantidad is None:
        return None, None, None
    presentacion = texto
    # "142gr./und." en un producto "3 Pack" es la medida de cada unidad: el total es 3 × 142.
    pack = _PACK.search(nombre)
    if texto and "/und" in texto.lower() and pack:
        n = int(pack.group(1))
        cantidad = (cantidad * n).normalize()
        presentacion = f"{n} x {texto.split('/')[0]}"
    # El papel higiénico se vende por rollos aunque la tienda diga "4und."
    if unidad == "unidad" and _PAPEL_EN_ROLLOS.search(nombre):
        unidad = "rollo"
    return presentacion, cantidad, unidad


def _oferta(item: dict) -> dict:
    vendedores = item.get("sellers") or []
    elegido = next((s for s in vendedores if s.get("sellerDefault")), vendedores[0] if vendedores else {})
    return elegido.get("commertialOffer") or {}


def _precios(oferta: dict) -> tuple[Decimal | None, Decimal | None, bool]:
    precio = _dinero(oferta.get("Price") or 0)
    lista = _dinero(oferta.get("ListPrice") or 0)
    disponible = bool(oferta.get("IsAvailable")) and (oferta.get("AvailableQuantity") or 0) > 0
    if precio == 0:
        # Sin precio de venta: se usa el de lista; si tampoco hay, no hay precio ese día.
        return (lista if lista > 0 else None), None, disponible
    return precio, (lista if lista > precio else None), disponible


def _ean(item: dict) -> str | None:
    """Solo dígitos y al menos 13 (GTIN-13): Walmart publica '0763517611304' y La Torre
    '763517611304' para el mismo producto; sin rellenar, F04 no los emparejaría por EAN."""
    digitos = re.sub(r"\D", "", str(item.get("ean") or ""))
    if not digitos or not digitos.strip("0"):
        return None
    return digitos.zfill(13)


def _marca(producto: dict) -> str | None:
    marca = (producto.get("brand") or "").strip()
    return marca.title() if marca else None


def parsear_producto(producto: dict, cadena_id: str, categoria: str) -> list[Producto]:
    """Convierte un producto VTEX en uno o más Producto (uno por item/SKU). Función pura."""
    resultado = []
    for item in producto.get("items") or []:
        nombre = (item.get("nameComplete") or producto.get("productName") or "").strip()
        if not item.get("itemId") or not nombre:
            continue
        presentacion, cantidad, unidad = _medida(producto, nombre)
        precio, precio_regular, disponible = _precios(_oferta(item))
        imagenes = item.get("images") or []
        resultado.append(
            Producto(
                cadena_id=cadena_id,
                sku_cadena=str(item["itemId"]),
                ean=_ean(item),
                nombre=nombre,
                marca=_marca(producto),
                categoria=categoria,
                presentacion=presentacion,
                cantidad_medida=cantidad,
                unidad_medida=unidad,
                url=producto.get("link"),
                imagen_url=imagenes[0].get("imageUrl") if imagenes else None,
                precio=precio,
                precio_regular=precio_regular,
                disponible=disponible,
            )
        )
    return resultado
