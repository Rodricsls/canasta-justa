"""Punto de entrada del worker (F10): solo recolecta precios; no empareja ni usa LLM.

    python -m worker                      # = recolectar: corre las cadenas de CADENAS_ACTIVAS
    python -m worker recolectar
    python -m worker exportar --fecha AAAA-MM-DD --salida ../db/datos
    python -m worker exportar-grupos --salida ../db/datos   # después de emparejar (api)

Código de salida de recolectar: 0 si al menos una cadena guardó productos; 1 si fallaron todas
(así el job de Azure aparece como fallido).
"""

import argparse
import logging
import os
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .config import (
    CADENAS,
    PAGINAS_POR_TERMINO,
    RESULTADOS_POR_PAGINA,
    Cadena,
    cadenas_activas,
    hoy_guatemala,
    pausa_segundos,
    user_agent,
)
from .terminos import TERMINOS
from .vtex import ClienteVtex, Producto, parsear_producto, ruta_categoria

log = logging.getLogger("worker")


@dataclass
class Resumen:
    cadena_id: str
    terminos: int = 0
    productos: int = 0
    precios: int = 0
    sin_medida: int = 0
    descartados: int = 0
    errores: int = 0
    segundos: float = 0.0
    fallo: str | None = None

    def linea(self) -> str:
        m, s = divmod(int(self.segundos), 60)
        texto = (
            f"[{self.cadena_id}] términos={self.terminos} productos={self.productos} precios={self.precios} "
            f"sin_medida={self.sin_medida} descartados={self.descartados} errores={self.errores} "
            f"duración={m}m{s:02d}s"
        )
        return texto + (f" FALLÓ: {self.fallo}" if self.fallo else "")


def obtener_productos(cadena: Cadena, cliente: ClienteVtex, resumen: Resumen) -> list[Producto]:
    """Busca todos los términos y devuelve los productos cuya ruta admite la categoría del término."""
    productos: list[Producto] = []
    for termino, categoria in TERMINOS:
        resumen.terminos += 1
        for pagina in range(PAGINAS_POR_TERMINO):
            desde = pagina * RESULTADOS_POR_PAGINA
            datos = cliente.buscar(termino, desde, desde + RESULTADOS_POR_PAGINA - 1)
            if datos is None:
                resumen.errores += 1
                break
            for producto in datos:
                if cadena.admite(ruta_categoria(producto), categoria):
                    productos.extend(parsear_producto(producto, cadena.id, categoria))
                else:
                    resumen.descartados += 1
            if len(datos) < RESULTADOS_POR_PAGINA:
                break
    return productos


def recolectar(
    ids: list[str],
    conectar: Callable[[], object],
    crear_cliente: Callable[[Cadena], ClienteVtex],
    guardar: Callable[..., tuple[int, int]],
    fecha: date,
) -> tuple[int, list[Resumen]]:
    """Corre cada cadena por separado: la falla de una no detiene a las demás."""
    resumenes: list[Resumen] = []
    conn = None
    try:
        for cadena_id in ids:
            resumen = Resumen(cadena_id)
            resumenes.append(resumen)
            inicio = time.monotonic()
            try:
                cadena = CADENAS.get(cadena_id)
                if cadena is None:
                    raise ValueError(f"cadena desconocida '{cadena_id}' (conocidas: {', '.join(CADENAS)})")
                cliente = crear_cliente(cadena)
                try:
                    productos = obtener_productos(cadena, cliente, resumen)
                finally:
                    cliente.cerrar()
                if conn is None:
                    conn = conectar()
                resumen.productos, resumen.precios = guardar(conn, cadena, productos, fecha)
                resumen.sin_medida = sum(1 for p in {p.sku_cadena: p for p in productos}.values()
                                         if p.cantidad_medida is None)
            except Exception as error:  # se registra y se sigue con la siguiente cadena
                resumen.fallo = f"{type(error).__name__}: {error}"
                log.exception("[%s] falló", cadena_id)
            resumen.segundos = time.monotonic() - inicio
            print(resumen.linea(), flush=True)
    finally:
        if conn is not None:
            conn.close()
    exito = any(r.fallo is None and r.productos > 0 for r in resumenes)
    return (0 if exito else 1), resumenes


def _conectar():
    import psycopg

    return psycopg.connect(os.environ["DATABASE_URL"])


def comando_recolectar(_args) -> int:
    from .guardar import guardar_cadena

    ids = cadenas_activas()
    if not ids:
        print("CADENAS_ACTIVAS está vacío: no hay scrapers que correr.")
        return 0
    fecha = hoy_guatemala()
    print(f"Recolectando {', '.join(ids)} para el {fecha.isoformat()} (hora de Guatemala)", flush=True)
    codigo, _ = recolectar(
        ids,
        conectar=_conectar,
        crear_cliente=lambda c: ClienteVtex(c.url, user_agent(), pausa_segundos()),
        guardar=guardar_cadena,
        fecha=fecha,
    )
    return codigo


def comando_exportar(args) -> int:
    from .exportar import exportar

    fecha = date.fromisoformat(args.fecha) if args.fecha else hoy_guatemala()
    with _conectar() as conn:
        archivo, n = exportar(conn, fecha, Path(args.salida))
    print(f"{archivo}: {n} precios del {fecha.isoformat()}")
    return 0 if n else 1


def comando_exportar_grupos(args) -> int:
    from .exportar import exportar_grupos

    with _conectar() as conn:
        archivo, n_grupos, n_enlaces = exportar_grupos(conn, Path(args.salida))
    print(f"{archivo}: {n_grupos} grupos y {n_enlaces} productos agrupados")
    return 0 if n_grupos else 1


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    parser = argparse.ArgumentParser(prog="python -m worker", description="Recolector de precios (F10)")
    sub = parser.add_subparsers(dest="comando")
    sub.add_parser("recolectar", help="corre los scrapers de CADENAS_ACTIVAS (por defecto)")
    exp = sub.add_parser("exportar", help="genera db/datos/10_precios_AAAA-MM-DD.sql")
    exp.add_argument("--fecha", help="AAAA-MM-DD (por defecto, hoy en Guatemala)")
    exp.add_argument("--salida", default="../db/datos", help="carpeta de salida (por defecto ../db/datos)")
    grp = sub.add_parser("exportar-grupos", help="genera db/datos/20_grupos.sql (después de emparejar)")
    grp.add_argument("--salida", default="../db/datos", help="carpeta de salida (por defecto ../db/datos)")
    args = parser.parse_args(argv)
    if args.comando == "exportar":
        return comando_exportar(args)
    if args.comando == "exportar-grupos":
        return comando_exportar_grupos(args)
    return comando_recolectar(args)


if __name__ == "__main__":
    sys.exit(main())
