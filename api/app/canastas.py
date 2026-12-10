"""Canastas guardadas (F03). El id es un UUID v4 aleatorio: es el enlace privado (sin login).

Cotizar una canasta reutiliza `cotizacion.cotizar_items` (F02, sin LLM). El historial y los
avisos los escribe el comando `recotizar` (F05); aquí solo se leen y se marcan como leídos.
"""

import uuid
from uuid import UUID

from psycopg import Connection

from app import catalogo, cotizacion
from app.cotizacion import SolicitudInvalida

MAX_PRODUCTOS = 50
MAX_CANTIDAD = 99
MAX_HISTORIAL = 60
MAX_AVISOS = 100


class NoEncontrado(LookupError):
    """La ruta responde 404 con este mensaje."""


def _validar_grupos(conn: Connection, ids: list[int]) -> None:
    existentes = catalogo.grupos_por_id(conn, ids)
    faltan = [str(g) for g in dict.fromkeys(ids) if g not in existentes]
    if faltan:
        raise SolicitudInvalida(f"items: no existe el producto {', '.join(faltan)}")


def _validar_cadenas(conn: Connection, excluir: list[str]) -> list[str]:
    todas = {c["id"] for c in catalogo.listar_cadenas(conn)}
    desconocidas = sorted(set(excluir) - todas)
    if desconocidas:
        raise SolicitudInvalida(f"excluir_cadenas: cadena desconocida {', '.join(desconocidas)}")
    return sorted(set(excluir))


def obtener(conn: Connection, canasta_id: UUID) -> dict:
    canasta = conn.execute(
        "SELECT id, nombre, excluir_cadenas, creada_en FROM canastas WHERE id = %s", (canasta_id,)
    ).fetchone()
    if canasta is None:
        raise NoEncontrado("No existe la canasta")
    items = conn.execute(
        """SELECT ci.id, ci.grupo_id, g.nombre, ci.cantidad
           FROM canasta_items ci JOIN grupos g ON g.id = ci.grupo_id
           WHERE ci.canasta_id = %s ORDER BY ci.id""",
        (canasta_id,),
    ).fetchall()
    no_leidos = conn.execute(
        "SELECT count(*) AS n FROM avisos WHERE canasta_id = %s AND NOT leido", (canasta_id,)
    ).fetchone()["n"]
    return {**canasta, "items": items, "avisos_no_leidos": no_leidos}


def crear(conn: Connection, nombre: str, items: list[dict], excluir: list[str]) -> dict:
    cantidades: dict[int, int] = {}
    for item in items:  # repetidos en la solicitud se suman
        cantidades[item["grupo_id"]] = cantidades.get(item["grupo_id"], 0) + item["cantidad"]
    if len(cantidades) > MAX_PRODUCTOS:
        raise SolicitudInvalida(f"items: una canasta admite como máximo {MAX_PRODUCTOS} productos")
    if any(c > MAX_CANTIDAD for c in cantidades.values()):
        raise SolicitudInvalida(f"cantidad: debe ser como máximo {MAX_CANTIDAD}")
    _validar_grupos(conn, list(cantidades))
    excluir = _validar_cadenas(conn, excluir)
    canasta_id = uuid.uuid4()
    with conn.transaction():
        conn.execute(
            "INSERT INTO canastas (id, nombre, excluir_cadenas) VALUES (%s, %s, %s)",
            (canasta_id, nombre, excluir),
        )
        for grupo_id, cantidad in cantidades.items():
            conn.execute(
                "INSERT INTO canasta_items (canasta_id, grupo_id, cantidad) VALUES (%s, %s, %s)",
                (canasta_id, grupo_id, cantidad),
            )
    return obtener(conn, canasta_id)


def cambiar(conn: Connection, canasta_id: UUID, cambios: dict) -> dict:
    obtener(conn, canasta_id)
    if "excluir_cadenas" in cambios and cambios["excluir_cadenas"] is not None:
        cambios["excluir_cadenas"] = _validar_cadenas(conn, cambios["excluir_cadenas"])
    campos = {k: v for k, v in cambios.items() if v is not None and k in ("nombre", "excluir_cadenas")}
    if campos:
        asignaciones = ", ".join(f"{k} = %({k})s" for k in campos)  # claves fijas, no texto del usuario
        conn.execute(
            f"UPDATE canastas SET {asignaciones}, actualizada_en = now() WHERE id = %(id)s",
            {**campos, "id": canasta_id},
        )
    return obtener(conn, canasta_id)


def borrar(conn: Connection, canasta_id: UUID) -> None:
    if conn.execute("DELETE FROM canastas WHERE id = %s", (canasta_id,)).rowcount == 0:
        raise NoEncontrado("No existe la canasta")


def agregar_item(conn: Connection, canasta_id: UUID, grupo_id: int, cantidad: int) -> dict:
    obtener(conn, canasta_id)
    _validar_grupos(conn, [grupo_id])
    with conn.transaction():
        # Bloquea la canasta: dos altas simultáneas se atienden una tras otra, así la segunda
        # suma en vez de chocar con UNIQUE (canasta_id, grupo_id) y el tope de 50 se respeta.
        conn.execute("SELECT 1 FROM canastas WHERE id = %s FOR UPDATE", (canasta_id,))
        actual = conn.execute(
            "SELECT id, cantidad FROM canasta_items WHERE canasta_id = %s AND grupo_id = %s FOR UPDATE",
            (canasta_id, grupo_id),
        ).fetchone()
        if actual is not None:
            nueva = actual["cantidad"] + cantidad
            if nueva > MAX_CANTIDAD:
                raise SolicitudInvalida(f"cantidad: debe ser como máximo {MAX_CANTIDAD}")
            conn.execute("UPDATE canasta_items SET cantidad = %s WHERE id = %s", (nueva, actual["id"]))
        else:
            total = conn.execute(
                "SELECT count(*) AS n FROM canasta_items WHERE canasta_id = %s", (canasta_id,)
            ).fetchone()["n"]
            if total >= MAX_PRODUCTOS:
                raise SolicitudInvalida(f"items: una canasta admite como máximo {MAX_PRODUCTOS} productos")
            conn.execute(
                "INSERT INTO canasta_items (canasta_id, grupo_id, cantidad) VALUES (%s, %s, %s)",
                (canasta_id, grupo_id, cantidad),
            )
        conn.execute("UPDATE canastas SET actualizada_en = now() WHERE id = %s", (canasta_id,))
    return obtener(conn, canasta_id)


def cambiar_item(conn: Connection, canasta_id: UUID, item_id: int, cantidad: int) -> dict:
    obtener(conn, canasta_id)
    filas = conn.execute(
        "UPDATE canasta_items SET cantidad = %s WHERE id = %s AND canasta_id = %s",
        (cantidad, item_id, canasta_id),
    ).rowcount
    if filas == 0:
        raise NoEncontrado("No existe el producto en la canasta")
    return obtener(conn, canasta_id)


def quitar_item(conn: Connection, canasta_id: UUID, item_id: int) -> dict:
    obtener(conn, canasta_id)
    filas = conn.execute(
        "DELETE FROM canasta_items WHERE id = %s AND canasta_id = %s", (item_id, canasta_id)
    ).rowcount
    if filas == 0:
        raise NoEncontrado("No existe el producto en la canasta")
    return obtener(conn, canasta_id)


def cotizar(conn: Connection, canasta_id: UUID) -> dict:
    """Cotización con los precios más recientes, sin LLM (modo items de F02)."""
    canasta = obtener(conn, canasta_id)
    cadenas = cotizacion.validar_cadenas(conn, canasta["excluir_cadenas"])
    items = [{"grupo_id": i["grupo_id"], "cantidad": i["cantidad"]} for i in canasta["items"]]
    resultado = cotizacion.cotizar_items(conn, items, cadenas)
    return {**resultado, "modelo": None, "uso": None}


def historial(conn: Connection, canasta_id: UUID) -> list[dict]:
    obtener(conn, canasta_id)
    filas = conn.execute(
        "SELECT fecha, resultado FROM cotizaciones_canasta WHERE canasta_id = %s ORDER BY fecha DESC LIMIT %s",
        (canasta_id, MAX_HISTORIAL),
    ).fetchall()
    puntos = []
    for fila in filas:
        resultado = fila["resultado"]
        unica = resultado["tienda_unica"]
        puntos.append(
            {
                "fecha": fila["fecha"],
                "tienda_unica": {"cadena_id": unica["cadena_id"], "total_comparable": unica["total_comparable"]},
                "por_cadena": [
                    {"cadena_id": c["cadena_id"], "total_comparable": c["total_comparable"]}
                    for c in resultado["por_cadena"]
                ],
            }
        )
    return puntos


def avisos(conn: Connection, canasta_id: UUID) -> list[dict]:
    obtener(conn, canasta_id)
    return conn.execute(
        """SELECT id, fecha, tipo, mensaje, datos, leido FROM avisos
           WHERE canasta_id = %s ORDER BY fecha DESC, id DESC LIMIT %s""",
        (canasta_id, MAX_AVISOS),
    ).fetchall()


def marcar_aviso(conn: Connection, canasta_id: UUID, aviso_id: int, leido: bool) -> dict:
    obtener(conn, canasta_id)
    aviso = conn.execute(
        """UPDATE avisos SET leido = %s WHERE id = %s AND canasta_id = %s
           RETURNING id, fecha, tipo, mensaje, datos, leido""",
        (leido, aviso_id, canasta_id),
    ).fetchone()
    if aviso is None:
        raise NoEncontrado("No existe el aviso")
    return aviso


def reportar(conn: Connection, tipo: str, grupo_id: int, cadena_id: str | None, comentario: str | None) -> None:
    _validar_grupos(conn, [grupo_id])
    if cadena_id is not None:
        _validar_cadenas(conn, [cadena_id])
    conn.execute(
        "INSERT INTO reportes (tipo, grupo_id, cadena_id, comentario) VALUES (%s, %s, %s, %s)",
        (tipo, grupo_id, cadena_id, comentario),
    )

