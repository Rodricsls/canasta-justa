"""Consultas del catálogo (F01): cadenas, búsqueda híbrida y detalle de un grupo.

La búsqueda combina tres rankings con Reciprocal Rank Fusion (RRF, k=60):
- semántico: distancia coseno entre el embedding de la consulta y grupos.embedding;
- texto: word_similarity de pg_trgm sobre grupos.nombre;
- inicio: grupos cuyo nombre EMPIEZA con la consulta (sin acentos, singular o plural), con peso
  doble. Sin este ranking, "azúcar" traía "Bebida … Sin Azúcar" antes que el azúcar, y "sal"
  traía "Mantequilla Con Sal": los nombres del catálogo empiezan por lo que el producto es.
RRF suma 1/(60 + posición) de cada ranking: premia lo que sale arriba en varios sin calibrar
escalas distintas. Si no hay embedding (modelo no disponible o grupos sin calcular), sin semántico.
"""

import re
import unicodedata
from decimal import Decimal

from psycopg import Connection

from app import unidades
from app.embeddings import como_vector

UMBRAL_TEXTO = 0.3
CANDIDATOS_POR_RANKING = 50
K_RRF = 60
PESO_INICIO = 2.0

_SQL_BUSCAR = """
WITH sem AS (
    SELECT id, row_number() OVER (ORDER BY d) AS r
    FROM (SELECT id, embedding <=> %(vec)s::vector AS d
          FROM grupos
          WHERE embedding IS NOT NULL AND %(vec)s::vector IS NOT NULL
          ORDER BY d LIMIT %(candidatos)s) s
),
txt AS (
    SELECT id, row_number() OVER (ORDER BY sim DESC) AS r
    FROM (SELECT id, word_similarity(%(q)s, nombre) AS sim
          FROM grupos
          WHERE word_similarity(%(q)s, nombre) >= %(umbral)s
          ORDER BY sim DESC LIMIT %(candidatos)s) t
),
ini AS (
    SELECT id, row_number() OVER (ORDER BY length(nombre), id) AS r
    FROM (SELECT id, nombre
          FROM grupos
          WHERE %(patron)s <> ''
            AND lower(translate(nombre, 'ÁÉÍÓÚÜÑáéíóúüñ', 'AEIOUUNaeiouun')) ~ %(patron)s
          ORDER BY length(nombre), id LIMIT %(candidatos)s) i
)
SELECT c.id,
       COALESCE(1.0 / (%(k)s + c.r_sem), 0) + COALESCE(1.0 / (%(k)s + c.r_txt), 0)
       + COALESCE(%(peso_inicio)s / (%(k)s + c.r_ini), 0) AS puntaje
FROM (SELECT id, min(r_sem) AS r_sem, min(r_txt) AS r_txt, min(r_ini) AS r_ini
      FROM (SELECT id, r AS r_sem, NULL::bigint AS r_txt, NULL::bigint AS r_ini FROM sem
            UNION ALL SELECT id, NULL, r, NULL FROM txt
            UNION ALL SELECT id, NULL, NULL, r FROM ini) u
      GROUP BY id) c
WHERE EXISTS (SELECT 1 FROM producto_grupo pg JOIN productos p ON p.id = pg.producto_id
              WHERE pg.grupo_id = c.id AND p.activo)
ORDER BY puntaje DESC, c.id
LIMIT %(limite)s
"""

_SQL_GRUPOS = """
SELECT id, nombre, marca, categoria, cantidad_medida, unidad_medida
FROM grupos WHERE id = ANY(%(ids)s)
"""

# Un precio por grupo y cadena: el más reciente de cada producto activo; si una cadena tiene
# dos productos en el mismo grupo, gana el disponible y más barato.
_SQL_PRECIOS = """
SELECT DISTINCT ON (pg.grupo_id, p.cadena_id)
       pg.grupo_id, p.cadena_id, p.id AS producto_id, p.nombre AS nombre_en_cadena,
       p.url, p.cantidad_medida, p.unidad_medida,
       pr.precio, pr.precio_regular, pr.disponible, pr.fecha
FROM producto_grupo pg
JOIN productos p ON p.id = pg.producto_id AND p.activo
JOIN LATERAL (SELECT precio, precio_regular, disponible, fecha FROM precios
              WHERE producto_id = p.id ORDER BY fecha DESC LIMIT 1) pr ON true
WHERE pg.grupo_id = ANY(%(ids)s)
ORDER BY pg.grupo_id, p.cadena_id, pr.disponible DESC, pr.precio ASC, p.id
"""

_SQL_IMAGENES = """
SELECT DISTINCT ON (pg.grupo_id) pg.grupo_id, p.imagen_url
FROM producto_grupo pg JOIN productos p ON p.id = pg.producto_id
WHERE pg.grupo_id = ANY(%(ids)s) AND p.activo AND p.imagen_url IS NOT NULL
ORDER BY pg.grupo_id, p.id
"""

_SQL_HISTORIAL = """
SELECT p.cadena_id, pr.fecha, pr.precio, pr.precio_regular
FROM producto_grupo pg
JOIN productos p ON p.id = pg.producto_id AND p.activo
JOIN precios pr ON pr.producto_id = p.id
WHERE pg.grupo_id = %(id)s
ORDER BY p.cadena_id, pr.fecha, p.id
"""


def _float(valor: Decimal | None) -> float | None:
    return None if valor is None else float(valor)


def listar_cadenas(conn: Connection) -> list[dict]:
    return conn.execute("SELECT id, nombre, grupo_empresarial FROM cadenas ORDER BY nombre").fetchall()


def patron_inicio(q: str) -> str:
    """Regex para "el nombre empieza con la consulta": sin acentos, en minúsculas, solo letras,
    números y espacios (así el texto del usuario nunca se interpreta como regex), y acepta el
    plural ("huevo" encuentra "Huevos"). Consulta vacía tras limpiar → '' (ranking apagado)."""
    sin_acentos = "".join(c for c in unicodedata.normalize("NFKD", q.lower()) if not unicodedata.combining(c))
    limpio = " ".join(re.sub(r"[^a-z0-9 ]", " ", sin_acentos).split())
    return f"^{limpio}(s|es)?( |$)" if limpio else ""


def buscar_ids(conn: Connection, q: str, vector: list[float] | None, limite: int) -> list[int]:
    filas = conn.execute(
        _SQL_BUSCAR,
        {
            "q": q,
            "vec": como_vector(vector),
            "umbral": UMBRAL_TEXTO,
            "candidatos": CANDIDATOS_POR_RANKING,
            "k": K_RRF,
            "patron": patron_inicio(q),
            "peso_inicio": PESO_INICIO,
            "limite": limite,
        },
    ).fetchall()
    return [f["id"] for f in filas]


def _precio_cadena(fila: dict, grupo: dict) -> dict:
    disponible = bool(fila["disponible"])
    cantidad = fila["cantidad_medida"] if fila["cantidad_medida"] is not None else grupo["cantidad_medida"]
    unidad = fila["unidad_medida"] if fila["unidad_medida"] is not None else grupo["unidad_medida"]
    unitario, referencia = unidades.precio_unitario(fila["precio"], cantidad, unidad) if disponible else (None, None)
    return {
        "cadena_id": fila["cadena_id"],
        "producto_id": fila["producto_id"],
        "nombre_en_cadena": fila["nombre_en_cadena"],
        "precio": _float(fila["precio"]) if disponible else None,
        "precio_regular": _float(fila["precio_regular"]) if disponible else None,
        "precio_unitario": _float(unitario),
        "unidad_referencia": referencia,
        "disponible": disponible,
        "url": fila["url"],
        "fecha": fila["fecha"],
    }


def grupos_por_id(conn: Connection, ids: list[int]) -> dict[int, dict]:
    """Datos de cada grupo (sin precios) con su presentación ya formateada."""
    if not ids:
        return {}
    grupos = {g["id"]: g for g in conn.execute(_SQL_GRUPOS, {"ids": list(ids)}).fetchall()}
    for g in grupos.values():
        g["presentacion"] = unidades.formatear_presentacion(g["cantidad_medida"], g["unidad_medida"])
    return grupos


_SQL_POR_NOMBRE = """
SELECT g.id, regexp_replace(lower(g.nombre), '\\s+', ' ', 'g') AS clave, g.cantidad_medida, g.unidad_medida
FROM grupos g
WHERE regexp_replace(lower(g.nombre), '\\s+', ' ', 'g') = ANY(%(nombres)s)
  AND EXISTS (SELECT 1 FROM producto_grupo pg JOIN productos p ON p.id = pg.producto_id
              WHERE pg.grupo_id = g.id AND p.activo)
ORDER BY g.id
"""


def clave_nombre(nombre: str) -> str:
    """Nombre comparable: minúsculas y espacios simples (como `clave` en _SQL_POR_NOMBRE)."""
    return " ".join(nombre.lower().split())


def grupos_por_nombre(conn: Connection, nombres: list[str]) -> dict[str, list[dict]]:
    """{clave del nombre: [grupos con productos y ese nombre exacto]} con su presentación formateada.

    Varios grupos pueden compartir el nombre (misma marca, distinto tamaño): quien llama desempata.
    """
    claves = sorted({clave_nombre(n) for n in nombres if n and n.strip()})
    salida: dict[str, list[dict]] = {}
    if not claves:
        return salida
    for fila in conn.execute(_SQL_POR_NOMBRE, {"nombres": claves}).fetchall():
        fila["presentacion"] = unidades.formatear_presentacion(fila["cantidad_medida"], fila["unidad_medida"])
        salida.setdefault(fila["clave"], []).append(fila)
    return salida


def precios_por_grupo(conn: Connection, ids: list[int]) -> dict[int, dict[str, dict]]:
    """Último precio de cada grupo por cadena: {grupo_id: {cadena_id: fila}} (montos en Decimal).

    Reglas de F01: producto activo, precio más reciente; si una cadena tiene dos productos en el
    grupo, gana el disponible y más barato. Lo reutilizan la búsqueda y la cotización (F02).
    """
    resultado: dict[int, dict[str, dict]] = {}
    if not ids:
        return resultado
    for fila in conn.execute(_SQL_PRECIOS, {"ids": list(ids)}).fetchall():
        resultado.setdefault(fila["grupo_id"], {})[fila["cadena_id"]] = fila
    return resultado


def resumenes_de_grupos(conn: Connection, ids: list[int]) -> list[dict]:
    """GrupoResumen de cada id, en el mismo orden. F02 y F06 lo reutilizan (opciones, candidatos)."""
    if not ids:
        return []
    grupos = grupos_por_id(conn, ids)
    imagenes = {f["grupo_id"]: f["imagen_url"] for f in conn.execute(_SQL_IMAGENES, {"ids": ids}).fetchall()}
    precios: dict[int, list[dict]] = {}
    for grupo_id, por_cadena in precios_por_grupo(conn, ids).items():
        for cadena_id in sorted(por_cadena):
            precios.setdefault(grupo_id, []).append(_precio_cadena(por_cadena[cadena_id], grupos[grupo_id]))
    resultado = []
    for grupo_id in ids:
        grupo = grupos.get(grupo_id)
        if grupo is None:
            continue
        resultado.append(
            {
                "grupo_id": grupo["id"],
                "nombre": grupo["nombre"],
                "marca": grupo["marca"],
                "categoria": grupo["categoria"],
                "presentacion": grupo["presentacion"],
                "imagen_url": imagenes.get(grupo_id),
                "precios": precios.get(grupo_id, []),
            }
        )
    return resultado


def buscar(conn: Connection, q: str, vector: list[float] | None, limite: int) -> list[dict]:
    return resumenes_de_grupos(conn, buscar_ids(conn, q, vector, limite))


def detalle(conn: Connection, grupo_id: int) -> dict | None:
    resumenes = resumenes_de_grupos(conn, [grupo_id])
    if not resumenes:
        return None
    historial = conn.execute(_SQL_HISTORIAL, {"id": grupo_id}).fetchall()
    return {
        **resumenes[0],
        "historial": [
            {
                "cadena_id": h["cadena_id"],
                "fecha": h["fecha"],
                "precio": float(h["precio"]),
                "precio_regular": _float(h["precio_regular"]),
            }
            for h in historial
        ],
    }
