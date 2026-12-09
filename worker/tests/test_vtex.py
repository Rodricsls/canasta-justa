import copy
import json
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

from worker.config import CADENAS
from worker.vtex import ClienteVtex, parsear_producto, ruta_categoria

DATOS = Path(__file__).parent / "datos"


def cargar(archivo: str, nombre: str | None = None) -> dict:
    productos = json.loads((DATOS / archivo).read_text(encoding="utf-8"))
    if nombre is None:
        return productos[0]
    return next(p for p in productos if p["productName"] == nombre)


def oferta(producto: dict) -> dict:
    return producto["items"][0]["sellers"][0]["commertialOffer"]


def test_parsear_latorre():
    [p] = parsear_producto(cargar("latorre_leche.json"), "latorre", "abarrotes")
    assert p.cadena_id == "latorre"
    assert p.sku_cadena == "11373"
    assert p.ean == "0763517611304"  # La Torre publica 12 dígitos: se rellena a GTIN-13
    assert p.nombre == "Leche UHT Entera Foremost"
    assert p.marca == "Foremost"
    assert p.categoria == "abarrotes"
    assert p.presentacion == "946ml."
    assert (p.cantidad_medida, p.unidad_medida) == (Decimal(946), "ml")
    assert p.url == "https://www.latorre.com.gt/leche-uht-entera-foremost-2017266/p"
    assert p.imagen_url.startswith("https://latorremx.vteximg.com.br/arquivos/ids/188509/")
    assert p.precio == Decimal("13.15")
    assert p.precio_regular is None  # ListPrice igual a Price
    assert p.disponible is True


def test_parsear_walmart():
    productos = json.loads((DATOS / "walmart_leche.json").read_text(encoding="utf-8"))
    foremost = next(p for p in productos if "Foremost" in p["productName"])
    [p] = parsear_producto(foremost, "walmart", "abarrotes")
    assert (p.cadena_id, p.sku_cadena, p.ean) == ("walmart", "15620", "0763517611304")
    assert p.nombre == "Leche Entera Foremost Uht - 946 ml"
    assert p.marca == "Foremost"
    assert p.presentacion == "946 ml"  # especificación "Tamaño (Gramaje, Volumen)"
    assert (p.cantidad_medida, p.unidad_medida) == (Decimal(946), "ml")
    assert p.precio == Decimal("12.95") and p.precio_regular is None and p.disponible
    assert CADENAS["walmart"].admite(ruta_categoria(foremost), "abarrotes")


def test_mismo_ean_en_las_dos_cadenas():
    """F04 empareja exacto por EAN: la misma leche debe tener el mismo código en ambas cadenas."""
    [torre] = parsear_producto(cargar("latorre_leche.json"), "latorre", "abarrotes")
    walmart = next(p for p in json.loads((DATOS / "walmart_leche.json").read_text(encoding="utf-8"))
                   if "Foremost" in p["productName"])
    [wm] = parsear_producto(walmart, "walmart", "abarrotes")
    assert torre.ean == wm.ean


@pytest.mark.parametrize(
    ("ean", "esperado"),
    [("7441001638589", "7441001638589"), ("763517611304", "0763517611304"), (" 0763-517611304", "0763517611304"),
     ("", None), (None, None), ("0000000000000", None)],
)
def test_normaliza_ean(ean, esperado):
    producto = copy.deepcopy(cargar("latorre_leche.json"))
    producto["items"][0]["ean"] = ean
    [p] = parsear_producto(producto, "latorre", "abarrotes")
    assert p.ean == esperado


def test_descuento_walmart():
    productos = json.loads((DATOS / "walmart_leche.json").read_text(encoding="utf-8"))
    delactomy = next(p for p in productos if "Delactomy" in p["productName"])
    [p] = parsear_producto(delactomy, "walmart", "abarrotes")
    assert (p.precio, p.precio_regular) == (Decimal("22.41"), Decimal("24.90"))


def test_descuento():
    [p] = parsear_producto(cargar("latorre_aceite.json", "Aceite Oliva Extra Virgen Presa"), "latorre", "abarrotes")
    assert p.precio == Decimal("66.75")
    assert p.precio_regular == Decimal("111.30")


def test_paquete_multiplica_la_medida_por_unidad():
    producto = cargar("latorre_aceite.json", "Atún Aceite Lomo Trozos Vegetales Calvo 3 Pack")
    [p] = parsear_producto(producto, "latorre", "abarrotes")
    assert (p.cantidad_medida, p.unidad_medida) == (Decimal(426), "g")
    assert p.presentacion == "3 x 142gr."


def test_papel_higienico_en_rollos():
    [p] = parsear_producto(cargar("latorre_papel_higienico.json"), "latorre", "cuidado_personal")
    assert (p.cantidad_medida, p.unidad_medida) == (Decimal(4), "rollo")


def test_medida_desde_el_nombre_si_falta_la_especificacion():
    producto = copy.deepcopy(cargar("latorre_leche.json"))
    del producto["Contenido Neto"]
    producto["items"][0]["nameComplete"] = "Leche Entera Foremost 1 L"
    [p] = parsear_producto(producto, "latorre", "abarrotes")
    assert (p.cantidad_medida, p.unidad_medida) == (Decimal(1000), "ml")


def test_sin_medida():
    producto = copy.deepcopy(cargar("latorre_leche.json"))
    del producto["Contenido Neto"]
    [p] = parsear_producto(producto, "latorre", "abarrotes")
    assert (p.presentacion, p.cantidad_medida, p.unidad_medida) == (None, None, None)


def test_no_disponible():
    producto = copy.deepcopy(cargar("latorre_leche.json"))
    oferta(producto).update(Price=0, ListPrice=13.15, IsAvailable=False, AvailableQuantity=0)
    [p] = parsear_producto(producto, "latorre", "abarrotes")
    assert p.precio == Decimal("13.15")
    assert p.precio_regular is None
    assert p.disponible is False

    oferta(producto).update(ListPrice=0)
    [p] = parsear_producto(producto, "latorre", "abarrotes")
    assert p.precio is None


def test_disponible_requiere_existencias():
    producto = copy.deepcopy(cargar("latorre_leche.json"))
    oferta(producto).update(IsAvailable=True, AvailableQuantity=0)
    [p] = parsear_producto(producto, "latorre", "abarrotes")
    assert p.disponible is False


def test_ruta_filtra_productos_de_otra_categoria():
    latorre = CADENAS["latorre"]
    pledge = cargar("latorre_aceite.json", "Limpiador Muebles Aceite Pledge")
    aceite = cargar("latorre_aceite.json", "Aceite Oliva Extra Virgen Presa")
    papel = cargar("latorre_papel_higienico.json")
    assert ruta_categoria(pledge) == "Limpieza y Cuidado del Hogar/Otros Limpiadores/Madera"
    assert not latorre.admite(ruta_categoria(pledge), "abarrotes")
    assert latorre.admite(ruta_categoria(pledge), "limpieza")
    assert latorre.admite(ruta_categoria(aceite), "abarrotes")
    # El papel higiénico vive bajo limpieza en la tienda, pero es cuidado personal en el contrato
    assert latorre.admite(ruta_categoria(papel), "cuidado_personal")
    assert not latorre.admite(ruta_categoria(papel), "limpieza")
    # Jabón para ropa encontrado con el término "jabón" (cuidado personal): se descarta
    assert not latorre.admite("Limpieza y Cuidado del Hogar/Cuidado de Ropa/Jabón en Barra", "cuidado_personal")
    assert not latorre.admite("Mascotas/Gato/Alimentos Gato", "abarrotes")
    assert not latorre.admite("", "abarrotes")


def test_rutas_walmart():
    walmart = CADENAS["walmart"]
    assert walmart.admite("Lácteos/Leche/Leche Entera", "abarrotes")
    assert walmart.admite("Limpieza/Papel Higiénico", "cuidado_personal")
    assert not walmart.admite("Limpieza/Papel Higiénico", "limpieza")
    assert walmart.admite("Limpieza/Detergente", "limpieza")
    # "jabón" (cuidado personal) trae jabón de lavandería: se descarta
    assert not walmart.admite("Limpieza/Jabón de lavandería", "cuidado_personal")
    assert walmart.admite("Bebes y Niños/Pañales", "cuidado_personal")
    assert not walmart.admite("Bebes y Niños/Comida para bebé y lactancia", "abarrotes")
    assert not walmart.admite("Jugos y Bebidas/Gaseosas", "abarrotes")
    assert not walmart.admite("Mascota/Gatos", "abarrotes")


# --- Cliente HTTP (sin red: httpx.MockTransport) ---


def cliente_con(respuestas: list[httpx.Response], vistas: list[httpx.Request]) -> tuple[ClienteVtex, list[float]]:
    pendientes = iter(respuestas)
    esperas: list[float] = []

    def responder(request: httpx.Request) -> httpx.Response:
        vistas.append(request)
        return next(pendientes)

    cliente = ClienteVtex(
        "https://tienda.example", "PruebaBot/1.0", pausa=0, transporte=httpx.MockTransport(responder),
        dormir=esperas.append,
    )
    return cliente, esperas


def test_cliente_206_se_acepta():
    vistas: list[httpx.Request] = []
    cliente, _ = cliente_con([httpx.Response(206, json=[{"productId": "1"}])], vistas)
    assert cliente.buscar("papel higiénico", 0, 49) == [{"productId": "1"}]
    url = str(vistas[0].url)
    assert "/api/catalog_system/pub/products/search?ft=papel%20higi%C3%A9nico&_from=0&_to=49" in url
    assert "+" not in url


def test_cliente_429_reintenta_y_obtiene_datos():
    vistas: list[httpx.Request] = []
    lento = httpx.Response(429, headers={"Retry-After": "7"})
    cliente, esperas = cliente_con([lento, httpx.Response(429), httpx.Response(206, json=[])], vistas)
    assert cliente.buscar("leche", 0, 49) == []
    assert len(vistas) == 3
    assert 7.0 in esperas and 30.0 in esperas  # Retry-After y, si falta, 30 s


def test_cliente_429_tres_veces_omite_el_termino():
    vistas: list[httpx.Request] = []
    cliente, _ = cliente_con([httpx.Response(429)] * 3, vistas)
    assert cliente.buscar("leche", 0, 49) is None
    assert len(vistas) == 3


def test_cliente_400_no_reintenta():
    vistas: list[httpx.Request] = []
    cliente, _ = cliente_con([httpx.Response(400)], vistas)
    assert cliente.buscar("leche", 0, 49) is None
    assert len(vistas) == 1


@pytest.mark.parametrize("pausa", [0, 2.5])
def test_pausa_entre_solicitudes(pausa):
    vistas: list[httpx.Request] = []
    esperas: list[float] = []
    cliente = ClienteVtex(
        "https://tienda.example", "PruebaBot/1.0", pausa=pausa,
        transporte=httpx.MockTransport(lambda r: vistas.append(r) or httpx.Response(200, json=[])),
        dormir=esperas.append,
    )
    cliente.buscar("leche", 0, 49)
    cliente.buscar("arroz", 0, 49)
    assert esperas == [pausa]  # ninguna antes de la primera solicitud, una entre las dos


def test_user_agent():
    vistas: list[httpx.Request] = []
    cliente, _ = cliente_con([httpx.Response(200, json=[]), httpx.Response(200, json=[])], vistas)
    cliente.buscar("leche", 0, 49)
    cliente.buscar("arroz", 0, 49)
    assert [r.headers["User-Agent"] for r in vistas] == ["PruebaBot/1.0", "PruebaBot/1.0"]
