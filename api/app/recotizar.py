"""Recotización diaria y avisos (F05). Sin LLM: plantillas con montos calculados en código.

La fecha de la recotización es la de la última fotografía de precios (max(precios.fecha)), no
la del reloj: así una corrida sin datos nuevos no crea un día falso y la demo puede recotizar en
vivo tras cargar la segunda fotografía. Idempotente por (canasta, fecha) y (canasta, fecha, tipo).
"""

import logging
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from psycopg import Connection
from psycopg.types.json import Jsonb

from app import catalogo, cotizacion
from app.cotizacion import SolicitudInvalida
from app.esquemas import Cotizacion
from app.unidades import redondear

log = logging.getLogger(__name__)


@dataclass
class Resumen:
    fecha: date | None = None
    canastas: int = 0
    cotizadas: int = 0
    omitidas: int = 0
    fallidas: int = 0
    avisos: int = 0

    def linea(self) -> str:
        return (
            f"recotizar: fecha={self.fecha} canastas={self.canastas} cotizadas={self.cotizadas} "
            f"omitidas={self.omitidas} fallidas={self.fallidas} avisos={self.avisos}"
        )


def _q(monto: Decimal) -> str:
    return f"Q{redondear(monto):.2f}"


def _dec(valor) -> Decimal:
    return Decimal(str(valor))


def _totales(resultado: dict) -> dict[str, Decimal]:
    return {c["cadena_id"]: _dec(c["total_comparable"]) for c in resultado["por_cadena"]}


def _disponibles(resultado: dict) -> dict[tuple[int, str], str]:
    """{(grupo_id, cadena_id): nombre del item} de los items con precio en esa cadena."""
    salida = {}
    for item in resultado["items"]:
        if item.get("grupo_id") is None:
            continue
        for precio in item.get("por_cadena", []):
            if precio.get("disponible") and precio.get("precio") is not None:
                salida[(item["grupo_id"], precio["cadena_id"])] = item["nombre"]
    return salida


def avisos_entre(anterior: dict | None, actual: dict, nombres: dict[str, str], umbral: Decimal) -> list[dict]:
    """Compara dos cotizaciones guardadas y devuelve los avisos (tipo, mensaje, datos). Pura."""
    if anterior is None:
        return []
    avisos = []
    nombre = lambda c: nombres.get(c, c)
    hoy = _totales(actual)
    ayer = _totales(anterior)
    antes = anterior["tienda_unica"]["cadena_id"]
    ahora = actual["tienda_unica"]["cadena_id"]

    # "" = sin tienda única (ningún producto en todas las cadenas): no hay cambio ni variación que avisar
    if antes != ahora and antes in hoy and ahora in hoy:
        diferencia = redondear(hoy[antes] - hoy[ahora])
        if diferencia > 0:
            avisos.append({
                "tipo": "cambio_tienda",
                "mensaje": f"Hoy tu canasta sale {_q(diferencia)} más barata en {nombre(ahora)} que en {nombre(antes)}",
                "datos": {"antes": antes, "ahora": ahora, "diferencia": float(diferencia)},
            })

    if ahora in ayer and ayer[ahora] > 0:
        cambio = hoy[ahora] - ayer[ahora]
        relativo = abs(cambio) / ayer[ahora]
        if relativo > umbral:
            pct = (relativo * 100).quantize(Decimal("0.1"))
            verbo = "subió" if cambio > 0 else "bajó"
            avisos.append({
                "tipo": "variacion_total",
                "mensaje": f"Tu canasta {verbo} {_q(abs(cambio))} ({pct} %) en {nombre(ahora)}: hoy cuesta {_q(hoy[ahora])}",
                "datos": {"cadena_id": ahora, "antes": float(redondear(ayer[ahora])),
                          "ahora": float(redondear(hoy[ahora])), "variacion_pct": float(pct)},
            })

    hoy_disp = _disponibles(actual)
    perdidos = [
        (grupo_id, cadena_id, item_nombre)
        for (grupo_id, cadena_id), item_nombre in sorted(_disponibles(anterior).items())
        if (grupo_id, cadena_id) not in hoy_disp and cadena_id in hoy  # la cadena sigue en la canasta
    ]
    if perdidos:
        avisos.append({
            "tipo": "no_disponible",
            "mensaje": "; ".join(f"{n} no está disponible en {nombre(c)}" for _, c, n in perdidos),
            "datos": {"grupo_id": perdidos[0][0], "cadena_id": perdidos[0][1],
                      "productos": [{"grupo_id": g, "cadena_id": c} for g, c, _ in perdidos]},
        })
    return avisos


def fecha_actual(conn: Connection) -> date | None:
    return conn.execute("SELECT max(fecha) AS f FROM precios").fetchone()["f"]


def recotizar_canasta(conn: Connection, canasta: dict, fecha: date, nombres: dict[str, str], umbral: Decimal) -> int:
    """Cotiza, guarda y crea avisos de una canasta. Devuelve cuántos avisos nuevos creó."""
    items = conn.execute(
        "SELECT grupo_id, cantidad FROM canasta_items WHERE canasta_id = %s ORDER BY id", (canasta["id"],)
    ).fetchall()
    if not items:
        raise SolicitudInvalida("canasta vacía")
    cadenas = cotizacion.validar_cadenas(conn, canasta["excluir_cadenas"])
    bruto = cotizacion.cotizar_items(conn, items, cadenas)
    resultado = Cotizacion.model_validate({**bruto, "modelo": None, "uso": None}).model_dump(mode="json")
    with conn.transaction():
        conn.execute(
            """INSERT INTO cotizaciones_canasta (canasta_id, fecha, resultado) VALUES (%s, %s, %s)
               ON CONFLICT (canasta_id, fecha) DO UPDATE SET resultado = EXCLUDED.resultado""",
            (canasta["id"], fecha, Jsonb(resultado)),
        )
        anterior = conn.execute(
            """SELECT resultado FROM cotizaciones_canasta WHERE canasta_id = %s AND fecha < %s
               ORDER BY fecha DESC LIMIT 1""",
            (canasta["id"], fecha),
        ).fetchone()
        creados = 0
        for aviso in avisos_entre(anterior and anterior["resultado"], resultado, nombres, umbral):
            creados += conn.execute(
                """INSERT INTO avisos (canasta_id, fecha, tipo, mensaje, datos) VALUES (%s, %s, %s, %s, %s)
                   ON CONFLICT (canasta_id, fecha, tipo) DO NOTHING""",
                (canasta["id"], fecha, aviso["tipo"], aviso["mensaje"], Jsonb(aviso["datos"])),
            ).rowcount
    return creados


def ejecutar(conn: Connection, umbral: Decimal) -> Resumen:
    resumen = Resumen(fecha=fecha_actual(conn))
    if resumen.fecha is None:
        return resumen
    nombres = {c["id"]: c["nombre"] for c in catalogo.listar_cadenas(conn)}
    canastas = conn.execute("SELECT id, excluir_cadenas FROM canastas ORDER BY creada_en, id").fetchall()
    resumen.canastas = len(canastas)
    for canasta in canastas:
        try:
            resumen.avisos += recotizar_canasta(conn, canasta, resumen.fecha, nombres, umbral)
            resumen.cotizadas += 1
        except SolicitudInvalida:
            resumen.omitidas += 1  # vacía o con todas las cadenas excluidas
        except Exception:
            resumen.fallidas += 1
            log.exception("No se pudo recotizar la canasta %s", canasta["id"])
    return resumen
