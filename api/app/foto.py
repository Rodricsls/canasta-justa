"""Identificación por foto (F06). La foto vive solo en memoria: no se guarda en disco, base ni logs.

1. Un modelo multimodal describe el producto (salida estructurada) y propone una consulta.
2. La búsqueda híbrida de F01 trae hasta 10 grupos del catálogo.
3. Un paso de texto elige hasta 3 entre ESOS grupos, con confianza (sin precios).
Los precios salen de la base (resumenes_de_grupos de F01), nunca del modelo.
"""

from psycopg import Connection

from app import catalogo, config
from app.cotizacion import SolicitudInvalida
from app.ia import Vision

MAX_BYTES = 5 * 1024 * 1024
CANDIDATOS_BUSQUEDA = 10
MAX_CANDIDATOS = 3
CONFIANZA_MINIMA = 0.5

_FIRMAS = {b"\xff\xd8\xff": "image/jpeg", b"\x89PNG\r\n\x1a\n": "image/png"}


def validar_imagen(datos: bytes) -> str:
    """Devuelve el tipo MIME según los bytes (no según el Content-Type del cliente)."""
    if not datos:
        raise SolicitudInvalida("foto: el archivo está vacío")
    if len(datos) > MAX_BYTES:
        raise SolicitudInvalida("foto: máximo 5 MB")
    for firma, mime in _FIRMAS.items():
        if datos.startswith(firma):
            return mime
    raise SolicitudInvalida("foto: debe ser JPEG o PNG")


def identificar(conn: Connection, embedder, vision: Vision, datos: bytes, mime: str) -> dict:
    descripcion, _ = vision.describir(datos, mime, config.openrouter_model_vision())
    texto = descripcion.descripcion.strip() or "No se reconoció un producto en la foto."
    consulta = descripcion.consulta.strip()
    if not descripcion.es_producto or not consulta:
        return {"descripcion": texto, "candidatos": []}

    ids = catalogo.buscar_ids(conn, consulta, embedder.consulta(consulta), CANDIDATOS_BUSQUEDA)
    if not ids:
        return {"descripcion": texto, "candidatos": []}
    grupos = catalogo.grupos_por_id(conn, ids)
    entrada = {
        "descripcion": texto,
        "nombre": descripcion.nombre,
        "marca": descripcion.marca,
        "presentacion": descripcion.presentacion,
        "candidatos": [
            {"grupo_id": g, "nombre": grupos[g]["nombre"], "marca": grupos[g]["marca"],
             "presentacion": grupos[g]["presentacion"]}
            for g in ids
            if g in grupos
        ],
    }
    elegidos, _ = vision.elegir_foto(entrada, config.openrouter_model())

    confianzas: dict[int, float] = {}
    for c in elegidos.items:  # solo ids de la búsqueda; el primero que aparezca gana
        if c.grupo_id in grupos and c.confianza >= CONFIANZA_MINIMA and c.grupo_id not in confianzas:
            confianzas[c.grupo_id] = round(min(c.confianza, 1.0), 2)
    orden = sorted(confianzas, key=lambda g: (-confianzas[g], ids.index(g)))[:MAX_CANDIDATOS]
    candidatos = [{**r, "confianza": confianzas[r["grupo_id"]]} for r in catalogo.resumenes_de_grupos(conn, orden)]
    return {"descripcion": texto, "candidatos": candidatos}
