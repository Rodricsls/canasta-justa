"""Emparejamiento entre cadenas (F04): arma los grupos "mismo producto en varias cadenas".

Tres pasos, del más barato y exacto al más caro:
1. embeddings de los productos que no lo tienen (e5, prefijo "passage:");
2. EAN idéntico entre cadenas → mismo grupo, sin LLM (ADR-013);
3. para el resto: grupos parecidos de otras cadenas, misma categoría, y (filtro en código)
   misma marca y medida; si el mejor supera el umbral, un LLM decide en lotes y el código une
   solo si confirma marca, variedad y presentación; si no, grupo nuevo.

Solo procesa productos sin grupo: correrlo dos veces no cambia nada ni repite llamadas.
"""

import logging
import re
import time
import unicodedata
from dataclasses import dataclass
from decimal import Decimal

from psycopg import Connection

from app.embeddings import como_vector
from app.ia import IANoDisponible, Juez, Uso
from app.unidades import formatear_presentacion

log = logging.getLogger(__name__)

UMBRAL_CANDIDATO = 0.80
CONFIANZA_MINIMA = 0.7
CANDIDATOS = 5
LOTE_LLM = 10
CANDIDATOS_SQL = 20
TOLERANCIA_MEDIDA = Decimal("0.03")
LOTE_EMBEDDINGS = 64
PAUSA_REINTENTO = 10  # segundos antes de reintentar un lote rechazado (p. ej. 429)


@dataclass
class Resumen:
    productos: int = 0
    embeddings: int = 0
    por_ean: int = 0
    por_llm: int = 0
    grupos_nuevos: int = 0
    llamadas_llm: int = 0
    sin_decidir: int = 0
    separados: int = 0

    def linea(self) -> str:
        return (
            f"emparejar: productos={self.productos} embeddings={self.embeddings} por_ean={self.por_ean} "
            f"por_llm={self.por_llm} grupos_nuevos={self.grupos_nuevos} llamadas_llm={self.llamadas_llm} "
            f"sin_decidir={self.sin_decidir} separados={self.separados}"
        )


_SQL_SIN_GRUPO = """
SELECT p.id, p.cadena_id, p.ean, p.nombre, p.marca, p.categoria, p.cantidad_medida, p.unidad_medida,
       p.embedding::text AS embedding
FROM productos p
WHERE p.activo AND NOT EXISTS (SELECT 1 FROM producto_grupo pg WHERE pg.producto_id = p.id)
ORDER BY p.cadena_id, p.id
"""

_SQL_CANDIDATOS = """
SELECT g.id, g.nombre, g.marca, g.cantidad_medida, g.unidad_medida,
       1 - (g.embedding <=> %(vec)s::vector) AS similitud
FROM grupos g
WHERE g.embedding IS NOT NULL AND g.categoria = %(categoria)s
  AND NOT EXISTS (SELECT 1 FROM producto_grupo pg JOIN productos p ON p.id = pg.producto_id
                  WHERE pg.grupo_id = g.id AND p.cadena_id = %(cadena)s)
ORDER BY g.embedding <=> %(vec)s::vector
LIMIT %(limite)s
"""


def _texto_producto(fila: dict) -> str:
    nombre = fila["nombre"]
    marca = fila.get("marca")
    if marca and marca.lower() not in nombre.lower():
        return f"{marca} {nombre}"
    return nombre


def calcular_embeddings(conn: Connection, embedder) -> int:
    """productos.embedding donde falta (el worker lo pone en NULL si cambia el nombre)."""
    filas = conn.execute(
        "SELECT id, nombre, marca FROM productos WHERE activo AND embedding IS NULL ORDER BY id"
    ).fetchall()
    for inicio in range(0, len(filas), LOTE_EMBEDDINGS):
        lote = filas[inicio : inicio + LOTE_EMBEDDINGS]
        vectores = embedder.pasajes([_texto_producto(f) for f in lote])
        with conn.transaction():
            for fila, vector in zip(lote, vectores, strict=True):
                conn.execute("UPDATE productos SET embedding = %s::vector WHERE id = %s",
                             (como_vector(vector), fila["id"]))
    return len(filas)


def _cadena_en_grupo(conn: Connection, grupo_id: int, cadena_id: str) -> bool:
    return conn.execute(
        """SELECT 1 FROM producto_grupo pg JOIN productos p ON p.id = pg.producto_id
           WHERE pg.grupo_id = %s AND p.cadena_id = %s LIMIT 1""",
        (grupo_id, cadena_id),
    ).fetchone() is not None


def _unir(conn: Connection, producto: dict, grupo_id: int, confianza: float, metodo: str) -> bool:
    """Une el producto al grupo si el grupo no tiene ya un producto de esa cadena."""
    if _cadena_en_grupo(conn, grupo_id, producto["cadena_id"]):
        return False
    conn.execute(
        "INSERT INTO producto_grupo (producto_id, grupo_id, confianza, metodo) VALUES (%s, %s, %s, %s)",
        (producto["id"], grupo_id, round(min(max(confianza, 0.0), 1.0), 3), metodo),
    )
    return True


def _crear_grupo(conn: Connection, producto: dict, metodo: str = "texto", confianza: float = 1.0) -> int:
    grupo_id = conn.execute(
        """INSERT INTO grupos (nombre, marca, categoria, cantidad_medida, unidad_medida, embedding)
           SELECT nombre, marca, categoria, cantidad_medida, unidad_medida, embedding FROM productos WHERE id = %s
           RETURNING id""",
        (producto["id"],),
    ).fetchone()["id"]
    conn.execute(
        "INSERT INTO producto_grupo (producto_id, grupo_id, confianza, metodo) VALUES (%s, %s, %s, %s)",
        (producto["id"], grupo_id, confianza, metodo),
    )
    return grupo_id


def emparejar_por_ean(conn: Connection, productos: list[dict], resumen: Resumen) -> list[dict]:
    """Agrupa por código de barras idéntico. Devuelve los productos que siguen sin grupo."""
    restantes = []
    with conn.transaction():
        for producto in productos:
            if not producto["ean"]:
                restantes.append(producto)
                continue
            grupos = conn.execute(
                """SELECT DISTINCT pg.grupo_id FROM producto_grupo pg JOIN productos p ON p.id = pg.producto_id
                   WHERE p.ean = %s AND p.cadena_id <> %s ORDER BY pg.grupo_id""",
                (producto["ean"], producto["cadena_id"]),
            ).fetchall()
            if any(_unir(conn, producto, g["grupo_id"], 1.0, "ean") for g in grupos):
                resumen.por_ean += 1
                continue
            otro = conn.execute(
                """SELECT 1 FROM productos p WHERE p.activo AND p.ean = %s AND p.cadena_id <> %s
                   AND NOT EXISTS (SELECT 1 FROM producto_grupo pg WHERE pg.producto_id = p.id) LIMIT 1""",
                (producto["ean"], producto["cadena_id"]),
            ).fetchone()
            if otro is not None:  # el primero de ese EAN crea el grupo; los de otras cadenas se unirán
                _crear_grupo(conn, producto, "ean", 1.0)
                resumen.grupos_nuevos += 1
            else:
                restantes.append(producto)
    return restantes


def _marca(texto: str | None) -> str:
    """'Scotch-Brite' y 'scotch brite' → 'scotchbrite' (sin acentos ni signos)."""
    if not texto:
        return ""
    sin_acentos = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", sin_acentos.lower())


_MEDIDA = r"(?:g|gr|grs|kg|mg|ml|l|lt|lts|cc|oz|lb|lbs)\b"
_PAQUETE = [
    re.compile(r"\b(\d+)\s*-?\s*(?:pack|pk)\b"),  # "6 Pack", "3-pack"
    re.compile(rf"\b(?:pack|paquete|fardo|caja)\s*(?:de|x)?\s*(\d+)\b(?!\s*{_MEDIDA})"),  # "Pack de 6"
    re.compile(r"\b(\d+)\s*x\s*\d"),  # "6 x 1 L", "6x355ml"
]
_COMBO = re.compile(r"\b(?:kit(?!\s*kat)|combo|set|duo)\b|\b(?:shampoo|champu)\s*(?:y|\+|&)\s*acondicionador")


def _normalizar(texto: str | None) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", (texto or "").lower()) if not unicodedata.combining(c))


def unidades_paquete(nombre: str | None) -> int:
    """Cuántas unidades trae el artículo según su nombre ("6 Pack - 1 L c/u" → 6; si no dice, 1).

    La medida del catálogo es por unidad, así que un paquete de 6 leches y una leche dicen los
    dos "1000 ml". Solo cuenta paquetes ("Pack", "Paquete", "Fardo", "6 x 1 L"): "12 Uds" o
    "56 Unidades" describen el contenido de UN artículo (rollos, pañales) y una cadena a veces
    no lo pone en el nombre. "Doypack" es un tipo de bolsa, no un paquete.
    """
    texto = _normalizar(nombre)
    if re.search(r"\bsix\s*pack\b", texto):
        return 6
    for patron in _PAQUETE:
        m = patron.search(texto)
        if m and int(m.group(1)) >= 2:
            return int(m.group(1))
    return 1


def es_combo(nombre: str | None) -> bool:
    """Kits y combos ("Shampoo y Acondicionador") no son la misma presentación que uno solo."""
    return bool(_COMBO.search(_normalizar(nombre)))


def compatibles(producto: dict, grupo: dict) -> bool:
    """Filtro en código antes del LLM: misma marca y misma medida (si ambos las tienen), mismo
    número de unidades por paquete y combo solo con combo.

    En la prueba con datos reales el modelo unió marcas y tamaños distintos con confianza alta;
    estas dos reglas no se le delegan. Ante la duda, no se une (un grupo de más es mejor que una
    comparación de precios equivocada).
    """
    marca_p, marca_g = _marca(producto.get("marca")), _marca(grupo.get("marca"))
    if marca_p and marca_g and marca_p != marca_g:
        return False
    cant_p, cant_g = producto.get("cantidad_medida"), grupo.get("cantidad_medida")
    if cant_p and cant_g:
        if producto.get("unidad_medida") != grupo.get("unidad_medida"):
            return False
        cant_p, cant_g = Decimal(cant_p), Decimal(cant_g)
        if abs(cant_p - cant_g) / max(cant_p, cant_g) > TOLERANCIA_MEDIDA:
            return False
    if unidades_paquete(producto.get("nombre")) != unidades_paquete(grupo.get("nombre")):
        return False
    return es_combo(producto.get("nombre")) == es_combo(grupo.get("nombre"))


_SQL_UNIONES_LLM = """
SELECT p.id, p.nombre, p.marca, p.cantidad_medida, p.unidad_medida,
       g.nombre AS g_nombre, g.marca AS g_marca, g.cantidad_medida AS g_cantidad, g.unidad_medida AS g_unidad
FROM producto_grupo pg
JOIN productos p ON p.id = pg.producto_id
JOIN grupos g ON g.id = pg.grupo_id
WHERE pg.metodo = 'llm'
ORDER BY p.id
"""


def revisar_uniones_llm(conn: Connection) -> int:
    """Vuelve a pasar las reglas de código sobre las uniones que ya decidió el LLM y suelta las
    que no las cumplen; esos productos se procesan otra vez en esta misma corrida. Así una regla
    nueva corrige también los datos de corridas anteriores (por ejemplo, un paquete de 6 unido a
    una unidad). Las uniones por EAN no se tocan: el código de barras es el mismo artículo."""
    separados = 0
    with conn.transaction():
        for f in conn.execute(_SQL_UNIONES_LLM).fetchall():
            grupo = {"nombre": f["g_nombre"], "marca": f["g_marca"],
                     "cantidad_medida": f["g_cantidad"], "unidad_medida": f["g_unidad"]}
            if not compatibles(f, grupo):
                conn.execute("DELETE FROM producto_grupo WHERE producto_id = %s", (f["id"],))
                separados += 1
    return separados


def _candidatos(conn: Connection, producto: dict) -> list[dict]:
    if producto["embedding"] is None:
        return []
    filas = conn.execute(
        _SQL_CANDIDATOS,
        {"vec": producto["embedding"], "categoria": producto["categoria"], "cadena": producto["cadena_id"],
         "limite": CANDIDATOS_SQL},
    ).fetchall()
    filas = [f for f in filas if compatibles(producto, f)][:CANDIDATOS]
    if not filas or filas[0]["similitud"] < UMBRAL_CANDIDATO:
        return []
    return filas


def _decidir(juez: Juez, entradas: list[dict], modelo: str, resumen: Resumen):
    """Pide la decisión del lote. Si el proveedor la rechaza (límite de uso, caída breve),
    espera PAUSA_REINTENTO y prueba una vez más; si vuelve a fallar, el lote queda sin decidir
    y se reintenta en la próxima corrida."""
    for intento in (1, 2):
        try:
            resumen.llamadas_llm += 1
            return juez.emparejar(entradas, modelo)
        except IANoDisponible as error:
            if intento == 1:
                log.warning("Lote rechazado, reintento en %s s: %s", PAUSA_REINTENTO, error)
                time.sleep(PAUSA_REINTENTO)
            else:
                log.warning("Lote sin decidir (se reintenta en la próxima corrida): %s", error)
    return None


def emparejar_por_similitud(
    conn: Connection, productos: list[dict], juez: Juez | None, modelo: str, resumen: Resumen
) -> Uso:
    """Embeddings proponen, el LLM confirma, en lotes. Sin candidatos → grupo nuevo."""
    uso = Uso()
    for inicio in range(0, len(productos), LOTE_LLM):
        lote = productos[inicio : inicio + LOTE_LLM]
        with conn.transaction():
            con_candidatos: dict[int, list[dict]] = {}
            for producto in lote:
                candidatos = _candidatos(conn, producto)
                if candidatos:
                    con_candidatos[producto["id"]] = candidatos
                else:
                    _crear_grupo(conn, producto)
                    resumen.grupos_nuevos += 1
            if not con_candidatos:
                continue
            if juez is None:
                resumen.sin_decidir += len(con_candidatos)
                continue
            entradas = [
                {
                    "producto_id": p["id"],
                    "nombre": p["nombre"],
                    "marca": p["marca"],
                    "presentacion": formatear_presentacion(p["cantidad_medida"], p["unidad_medida"]),
                    "candidatos": [
                        {"grupo_id": c["id"], "nombre": c["nombre"], "marca": c["marca"],
                         "presentacion": formatear_presentacion(c["cantidad_medida"], c["unidad_medida"])}
                        for c in con_candidatos[p["id"]]
                    ],
                }
                for p in lote
                if p["id"] in con_candidatos
            ]
            respuesta = _decidir(juez, entradas, modelo, resumen)
            if respuesta is None:
                resumen.sin_decidir += len(con_candidatos)
                continue
            decisiones, uso_lote = respuesta
            uso = uso + uso_lote
            por_producto = {}
            for decision in decisiones.items:
                por_producto.setdefault(decision.producto_id, decision)
            for producto in lote:
                if producto["id"] not in con_candidatos:
                    continue
                decision = por_producto.get(producto["id"])
                permitidos = {c["id"] for c in con_candidatos[producto["id"]]}
                if (
                    decision is not None
                    and decision.grupo_id in permitidos
                    and decision.misma_marca
                    and decision.misma_variedad
                    and decision.misma_presentacion
                    and decision.confianza >= CONFIANZA_MINIMA
                    and _unir(conn, producto, decision.grupo_id, decision.confianza, "llm")
                ):
                    resumen.por_llm += 1
                else:
                    _crear_grupo(conn, producto)
                    resumen.grupos_nuevos += 1
    return uso


def ejecutar(conn: Connection, embedder, juez: Juez | None, modelo: str) -> Resumen:
    resumen = Resumen()
    resumen.separados = revisar_uniones_llm(conn)
    resumen.embeddings = calcular_embeddings(conn, embedder)
    productos = conn.execute(_SQL_SIN_GRUPO).fetchall()
    resumen.productos = len(productos)
    restantes = emparejar_por_ean(conn, productos, resumen)
    emparejar_por_similitud(conn, restantes, juez, modelo, resumen)
    return resumen
