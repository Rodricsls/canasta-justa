"""Cotización de una lista (F02). El LLM interpreta; este módulo calcula.

- `elegir_opciones`: por cadena, la opción más barata entre los grupos compatibles (cubriendo la
  medida pedida si la hay).
- `calcular`: función pura que arma la Cotizacion (totales, faltantes, tienda única,
  combinación, ahorros) con Decimal y redondeo mitad hacia arriba.
- `cotizar_lista` / `cotizar_items`: orquestan base de datos, búsqueda e intérprete.
"""

import logging
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import ROUND_CEILING, Decimal
from zoneinfo import ZoneInfo

from psycopg import Connection

from app import catalogo
from app.embeddings import Embedder
from app.ia import Eleccion, Interprete, Uso
from app.unidades import a_unidad_base, redondear

CANDIDATOS_POR_ITEM = 10
MAX_UNIDADES = 99
ZONA = ZoneInfo("America/Guatemala")

log = logging.getLogger(__name__)


class SolicitudInvalida(ValueError):
    """Error de datos de la solicitud: la ruta responde 422 con este mensaje."""


@dataclass
class Opcion:
    """Cómo se compra un ítem en una cadena."""

    grupo_id: int
    producto_id: int
    nombre_en_cadena: str
    precio: Decimal
    unidades: int
    fecha: date
    presentacion: str | None = None

    @property
    def costo(self) -> Decimal:
        return redondear(self.precio * self.unidades)


@dataclass
class ItemResuelto:
    indice: int
    texto: str
    nombre: str
    grupo_id: int
    cantidad: int
    por_cadena: dict[str, Opcion | None]
    equivalente: bool = False
    presentacion_por_confirmar: str | None = None


@dataclass
class ItemPendiente:
    indice: int
    texto: str
    estado: str  # "ambiguo" | "no_encontrado"
    cantidad: int = 1
    opciones: list[dict] = field(default_factory=list)


def hoy() -> date:
    return datetime.now(ZONA).date()


def unidades_pedidas(texto: str, cantidad: int | None, medida_valor: float | None) -> int:
    """Unidades que pidió la persona (1–99).

    En "2 litros de leche" el 2 es la medida, no la cantidad, pero el modelo a veces lo devuelve
    en los dos campos y la compra se duplica (4 L). Si el texto tiene un solo número y es igual
    a la medida, ese número ya está contado en la medida: la cantidad es 1. Con dos números
    ("2 leches de 1 litro") se respeta lo que dijo el modelo.
    """
    unidades = min(max(cantidad or 1, 1), MAX_UNIDADES)
    if medida_valor is None or unidades == 1:
        return unidades
    numeros = re.findall(r"\d+(?:[.,]\d+)?", texto)
    if len(numeros) == 1 and Decimal(numeros[0].replace(",", ".")) == Decimal(str(medida_valor)) == unidades:
        return 1
    return unidades


# --- Elección de presentación y equivalentes -------------------------------------------------


def _unidades_para(total: tuple[Decimal, str] | None, grupo: dict, cantidad: int) -> int | None:
    """Unidades del grupo que cubren la medida total; None si la unidad no es compatible."""
    if total is None:
        return cantidad
    valor, base = total
    if grupo.get("unidad_medida") != base or not grupo.get("cantidad_medida"):
        return None
    unidades = int((valor / Decimal(grupo["cantidad_medida"])).to_integral_value(rounding=ROUND_CEILING))
    return min(max(unidades, 1), MAX_UNIDADES)


def elegir_opciones(
    compatibles: list[int],
    grupos: dict[int, dict],
    precios: dict[int, dict[str, dict]],
    cadenas: list[str],
    cantidad: int,
    medida: tuple[Decimal, str] | None,
) -> tuple[dict[str, Opcion | None], bool]:
    """Por cadena, la opción más barata entre los compatibles. Devuelve (opciones, usó_medida).

    Con medida: unidades = ceil(total / presentación) y gana el menor costo (empate: menos
    unidades). Si ningún grupo tiene una unidad compatible, se ignora la medida.
    """
    usar_medida = medida is not None and any(_unidades_para(medida, grupos[g], cantidad) for g in compatibles)
    total = medida if usar_medida else None
    resultado: dict[str, Opcion | None] = {}
    for cadena in cadenas:
        mejor: Opcion | None = None
        for grupo_id in compatibles:
            fila = precios.get(grupo_id, {}).get(cadena)
            if fila is None or not fila["disponible"]:
                continue
            unidades = _unidades_para(total, grupos[grupo_id], cantidad)
            if unidades is None:
                continue
            opcion = Opcion(
                grupo_id=grupo_id,
                producto_id=fila["producto_id"],
                nombre_en_cadena=fila["nombre_en_cadena"],
                precio=Decimal(fila["precio"]),
                unidades=unidades,
                fecha=fila["fecha"],
                presentacion=grupos[grupo_id].get("presentacion"),
            )
            if mejor is None or (opcion.costo, opcion.unidades, opcion.grupo_id) < (
                mejor.costo,
                mejor.unidades,
                mejor.grupo_id,
            ):
                mejor = opcion
        resultado[cadena] = mejor
    return resultado, usar_medida


def resolver_item(
    indice: int,
    texto: str,
    compatibles: list[int],
    grupos: dict[int, dict],
    precios: dict[int, dict[str, dict]],
    cadenas: list[str],
    cantidad: int,
    medida: tuple[Decimal, str] | None = None,
    nombre_generico: str | None = None,
) -> ItemResuelto:
    """Ítem resuelto: grupo, cantidad y presentación salen de la cadena más barata."""
    por_cadena, usa_medida = elegir_opciones(compatibles, grupos, precios, cadenas, cantidad, medida)
    disponibles = [(o.costo, c, o) for c, o in por_cadena.items() if o is not None]
    ganadora = min(disponibles, key=lambda t: (t[0], t[1]))[2] if disponibles else None
    grupo_id = ganadora.grupo_id if ganadora else compatibles[0]
    equivalente = nombre_generico is not None
    if equivalente:
        nombre = f"{nombre_generico} (el más barato en cada cadena)"
    else:
        nombre = grupos[grupo_id]["nombre"]
    presentacion = None
    if usa_medida and ganadora is not None:
        presentacion = f"{ganadora.unidades} × {ganadora.presentacion or grupos[grupo_id]['nombre']}"
    return ItemResuelto(
        indice=indice,
        texto=texto,
        nombre=nombre,
        grupo_id=grupo_id,
        cantidad=ganadora.unidades if ganadora else cantidad,
        por_cadena=por_cadena,
        equivalente=equivalente,
        presentacion_por_confirmar=presentacion,
    )


# --- Cálculo puro --------------------------------------------------------------------------


def _f(valor: Decimal) -> float:
    return float(redondear(valor))


def calcular(items: list[ItemResuelto | ItemPendiente], cadenas: list[str], fecha_hoy: date) -> dict:
    """Arma la Cotizacion (sin `modelo` ni `uso`). Solo código: ningún monto sale del modelo."""
    cadenas = sorted(cadenas)
    resueltos = [i for i in items if isinstance(i, ItemResuelto)]
    comparables = [i for i in resueltos if all(i.por_cadena.get(c) is not None for c in cadenas)]
    ids_comparables = {i.indice for i in comparables}

    totales = {c: Decimal(0) for c in cadenas}
    disponibles = {c: Decimal(0) for c in cadenas}
    faltantes: dict[str, list[int]] = {c: [] for c in cadenas}
    fechas: list[date] = []
    for item in resueltos:
        for c in cadenas:
            opcion = item.por_cadena.get(c)
            if opcion is None:
                faltantes[c].append(item.indice)
                continue
            fechas.append(opcion.fecha)
            disponibles[c] += opcion.costo
            if item.indice in ids_comparables:
                totales[c] += opcion.costo

    # Sin ningún producto que esté en todas las cadenas no hay compra completa que comparar: todos
    # los totales comparables son 0 y elegir una ganadora señalaría una cadena donde falta lo
    # pedido. La tienda única queda vacía ("") y la interfaz explica por qué.
    unica = min(cadenas, key=lambda c: (totales[c], c)) if comparables else ""
    total_unica = totales[unica] if unica else Decimal(0)
    mas_cara = max(totales.values()) if comparables else Decimal(0)
    ahorro = mas_cara - total_unica
    ahorro_pct = redondear(ahorro / mas_cara * 100) if mas_cara > 0 else Decimal(0)

    asignacion = []
    total_combinacion = Decimal(0)
    for item in sorted(comparables, key=lambda i: i.indice):
        # empate: la tienda única y luego orden alfabético
        cadena = min(cadenas, key=lambda c: (item.por_cadena[c].costo, c != unica, c))
        asignacion.append({"indice": item.indice, "cadena_id": cadena})
        total_combinacion += item.por_cadena[cadena].costo

    salida_items = []
    for item in sorted(items, key=lambda i: i.indice):
        if isinstance(item, ItemResuelto):
            salida_items.append(
                {
                    "indice": item.indice,
                    "texto": item.texto,
                    "estado": "resuelto",
                    "cantidad": item.cantidad,
                    "grupo_id": item.grupo_id,
                    "nombre": item.nombre,
                    "equivalente": item.equivalente,
                    "presentacion_por_confirmar": item.presentacion_por_confirmar,
                    "opciones": [],
                    "por_cadena": [
                        {"cadena_id": c, "disponible": False, "producto_id": None, "nombre_en_cadena": None,
                         "precio": None, "subtotal": None}
                        if item.por_cadena.get(c) is None
                        else {
                            "cadena_id": c,
                            "disponible": True,
                            "producto_id": item.por_cadena[c].producto_id,
                            "nombre_en_cadena": item.por_cadena[c].nombre_en_cadena,
                            "precio": _f(item.por_cadena[c].precio),
                            "subtotal": _f(item.por_cadena[c].costo),
                        }
                        for c in cadenas
                    ],
                }
            )
        else:
            salida_items.append(
                {
                    "indice": item.indice,
                    "texto": item.texto,
                    "estado": item.estado,
                    "cantidad": item.cantidad,
                    "grupo_id": None,
                    "nombre": None,
                    "equivalente": False,
                    "presentacion_por_confirmar": None,
                    "opciones": item.opciones,
                    "por_cadena": [],
                }
            )

    pendientes = [i for i in items if isinstance(i, ItemPendiente)]
    return {
        "fecha_precios": max(fechas) if fechas else fecha_hoy,
        "items": salida_items,
        "por_cadena": [
            {
                "cadena_id": c,
                "total_comparable": _f(totales[c]),
                "total_disponible": _f(disponibles[c]),
                "faltantes": faltantes[c],
            }
            for c in cadenas
        ],
        "tienda_unica": {
            "cadena_id": unica,
            "total_comparable": _f(total_unica),
            "ahorro_vs_mas_cara": _f(ahorro),
            "ahorro_pct": float(ahorro_pct),
        },
        "combinacion": {
            "total": _f(total_combinacion),
            "ahorro_adicional": _f(total_unica - total_combinacion),
            "asignacion": asignacion,
        },
        "pendientes": {
            "ambiguos": sorted(i.indice for i in pendientes if i.estado == "ambiguo"),
            "no_encontrados": sorted(i.indice for i in pendientes if i.estado == "no_encontrado"),
        },
    }


# --- Orquestación ----------------------------------------------------------------------------


def validar_cadenas(conn: Connection, excluir: list[str]) -> list[str]:
    """Cadenas a cotizar. 422 si se excluye una desconocida o todas."""
    todas = [c["id"] for c in catalogo.listar_cadenas(conn)]
    desconocidas = sorted(set(excluir) - set(todas))
    if desconocidas:
        raise SolicitudInvalida(f"excluir_cadenas: cadena desconocida {', '.join(desconocidas)}")
    restantes = sorted(set(todas) - set(excluir))
    if not restantes:
        raise SolicitudInvalida("excluir_cadenas: no puede excluir todas las cadenas")
    return restantes


def cotizar_items(conn: Connection, items: list[dict], cadenas: list[str]) -> dict:
    """Cotización sin modelo: los grupos ya vienen identificados (recotizar, canastas)."""
    ids = [i["grupo_id"] for i in items]
    grupos = catalogo.grupos_por_id(conn, ids)
    faltan = [str(g) for g in ids if g not in grupos]
    if faltan:
        raise SolicitudInvalida(f"items: no existe el producto {', '.join(faltan)}")
    precios = catalogo.precios_por_grupo(conn, ids)
    resueltos = [
        resolver_item(n, grupos[i["grupo_id"]]["nombre"], [i["grupo_id"]], grupos, precios, cadenas, i["cantidad"])
        for n, i in enumerate(items)
    ]
    return calcular(resueltos, cadenas, hoy())


def _palabras(texto: str) -> list[str]:
    """Minúsculas, sin acentos, solo letras y números."""
    sin_acentos = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z0-9]+", sin_acentos)


def es_fragmento(texto: str, lista: str) -> bool:
    """True si el ítem que devolvió el modelo sale de la lista: todas sus palabras están en ella.

    Defensa ante prompt injection: el modelo debe devolver el fragmento literal (PROMPT_EXTRAER);
    si devuelve un ítem que la persona no escribió (por una instrucción escondida en la lista o
    por alucinar), el código lo descarta. Tolera mayúsculas, acentos, puntuación y orden.
    """
    literal = " ".join(texto.split()).lower()
    if literal and literal in " ".join(lista.split()).lower():
        return True  # también cubre ítems sin palabras, como un emoji
    palabras = _palabras(texto)
    return bool(palabras) and set(palabras) <= set(_palabras(lista))


def nombres_posibles(texto: str) -> list[tuple[str, str | None]]:
    """(nombre, presentación) que puede ser el texto: con y sin la cantidad delante y, si termina
    en una medida, también el nombre sin ella ("Aceite Canola Mazola 946 ml" -> "946 ml")."""
    limpio = " ".join(texto.split())
    sin_cantidad = re.sub(r"^\d+\s*(?:x\s+)?", "", limpio, flags=re.IGNORECASE)
    salida: list[tuple[str, str | None]] = []
    for nombre in dict.fromkeys(n for n in (limpio, sin_cantidad) if n):
        salida.append((nombre, None))
        medida = re.match(r"^(.*\S)\s+(\d+(?:[.,]\d+)?\s*[^\W\d]+)$", nombre)
        if medida:
            salida.append((medida.group(1), medida.group(2).replace(",", ".")))
    return salida


def grupo_por_nombre(texto: str, por_nombre: dict[str, list[dict]]) -> int | None:
    """El grupo que nombra el texto (lo que escribe la web al elegir una opción), o None.

    Solo si identifica un grupo: nombre exacto único, o nombre repetido desempatado por la
    presentación del final del texto. Si no, decide el modelo como siempre.
    """
    for nombre, presentacion in nombres_posibles(texto):
        grupos = por_nombre.get(catalogo.clave_nombre(nombre), [])
        if presentacion is not None:
            clave = catalogo.clave_nombre(presentacion).replace(" ", "")
            grupos = [g for g in grupos if (g["presentacion"] or "").lower().replace(" ", "") == clave]
        if len(grupos) == 1:
            return grupos[0]["id"]
    return None


def _medida_texto(item) -> str | None:
    if item.medida_valor is None or item.medida_unidad is None:
        return None
    return f"{item.medida_valor:g} {item.medida_unidad}"


def cotizar_lista(
    conn: Connection, embedder: Embedder, interprete: Interprete, lista: str, cadenas: list[str], modelo: str
) -> tuple[dict, Uso]:
    """Lista en lenguaje natural: extraer → candidatos → elegir → calcular."""
    extraccion, uso = interprete.extraer(lista, modelo)
    extraidos = [i for i in extraccion.items if es_fragmento(i.texto, lista)][:50]
    if len(extraidos) < min(len(extraccion.items), 50):
        log.warning("Ítems descartados por no salir de la lista: %d", len(extraccion.items) - len(extraidos))

    candidatos: dict[int, list[int]] = {}
    for indice, item in enumerate(extraidos):
        consulta = f"{item.producto} {item.marca or ''}".strip()
        if len(consulta) >= 2:
            candidatos[indice] = catalogo.buscar_ids(conn, consulta, embedder.consulta(consulta),
                                                     CANDIDATOS_POR_ITEM)
    todos = sorted({g for ids in candidatos.values() for g in ids})
    grupos = catalogo.grupos_por_id(conn, todos)

    entradas = [
        {
            "indice": indice,
            "texto": extraidos[indice].texto,
            "producto": extraidos[indice].producto,
            "marca": extraidos[indice].marca,
            "medida": _medida_texto(extraidos[indice]),
            "candidatos": [
                {"id": g, "nombre": grupos[g]["nombre"], "marca": grupos[g]["marca"],
                 "presentacion": grupos[g]["presentacion"]}
                for g in ids
            ],
        }
        for indice, ids in candidatos.items()
        if ids
    ]
    elecciones: dict[int, Eleccion] = {}
    if entradas:
        respuesta, uso_eleccion = interprete.elegir(entradas, modelo)
        uso = uso + uso_eleccion
        for eleccion in respuesta.items:
            elecciones.setdefault(eleccion.indice, eleccion)

    # Garantía: solo ids que estaban entre los candidatos de ESE ítem
    validos: dict[int, list[int]] = {}
    for indice, eleccion in elecciones.items():
        permitidos = candidatos.get(indice, [])
        validos[indice] = [g for g in dict.fromkeys(eleccion.grupo_ids) if g in permitidos]

    # Texto que es exactamente el nombre de un producto del catálogo (lo que escribe la web al
    # elegir una opción de un ambiguo): se toma ese producto y no vuelve a quedar ambiguo.
    por_nombre = catalogo.grupos_por_nombre(
        conn, [nombre for i in extraidos for nombre, _ in nombres_posibles(i.texto)]
    )
    elegidos: dict[int, int] = {}
    for indice, extraido in enumerate(extraidos):
        grupo_id = grupo_por_nombre(extraido.texto, por_nombre)
        if grupo_id is not None:
            elegidos[indice] = grupo_id
    faltan = sorted(set(elegidos.values()) - set(grupos))
    if faltan:
        grupos.update(catalogo.grupos_por_id(conn, faltan))

    precios = catalogo.precios_por_grupo(
        conn, sorted({g for ids in validos.values() for g in ids} | set(elegidos.values()))
    )
    items: list[ItemResuelto | ItemPendiente] = []
    for indice, extraido in enumerate(extraidos):
        cantidad = unidades_pedidas(extraido.texto, extraido.cantidad, extraido.medida_valor)
        eleccion = elecciones.get(indice)
        ids = validos.get(indice, [])
        decision = eleccion.decision if eleccion else "no_encontrado"
        medida = a_unidad_base(extraido.medida_valor, extraido.medida_unidad)
        total = (medida[0] * cantidad, medida[1]) if medida else None
        if indice in elegidos:
            ids, decision = [elegidos[indice]], "marca"

        if not ids or decision == "no_encontrado":
            items.append(ItemPendiente(indice, extraido.texto, "no_encontrado", cantidad))
        elif decision == "ambiguo" or (decision == "marca" and len(ids) > 1 and total is None):
            if len(ids) == 1:
                items.append(resolver_item(indice, extraido.texto, ids, grupos, precios, cadenas, cantidad, total))
            else:
                opciones = catalogo.resumenes_de_grupos(conn, ids)
                items.append(ItemPendiente(indice, extraido.texto, "ambiguo", cantidad, opciones))
        elif decision == "generico":
            nombre = eleccion.nombre_generico or extraido.producto.capitalize()
            items.append(resolver_item(indice, extraido.texto, ids, grupos, precios, cadenas, cantidad, total, nombre))
        else:  # marca
            items.append(resolver_item(indice, extraido.texto, ids, grupos, precios, cadenas, cantidad, total))

    return calcular(items, cadenas, hoy()), uso
