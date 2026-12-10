"""Scorers de código (sin juez LLM) para las listas de F08.

`outputs` es lo que devuelve `predict_fn`: {"respuesta": Cotizacion | None, "latencia_s", "error"}.
`expectations` es la línea de `casos/listas.jsonl`. Cada métrica devuelve un valor entre 0 y 1
(o bool), o None si la lista no tiene ítems de ese tipo, para no contar como 0.
"""
from __future__ import annotations

import unicodedata
from decimal import Decimal
from difflib import SequenceMatcher
from typing import Callable

UMBRAL_ALINEACION = 0.5


def normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return " ".join(sin_tildes.split())


def alinear(esperados: list[dict], devueltos: list[dict]) -> tuple[list[tuple[dict, dict | None]], list[dict]]:
    """Asigna a cada esperado el devuelto con `texto` más parecido (cada devuelto una sola vez).

    Empareja de mayor a menor parecido, así un ítem no le quita la pareja a otro que encaja mejor.
    Devuelve los pares (esperado, devuelto o None) en el orden de los esperados y los devueltos
    que sobraron.
    """
    candidatos = sorted(
        (
            (SequenceMatcher(None, normalizar(e["texto"]), normalizar(d["texto"])).ratio(), i, j)
            for i, e in enumerate(esperados)
            for j, d in enumerate(devueltos)
        ),
        reverse=True,
    )
    asignado: dict[int, int] = {}
    usados: set[int] = set()
    for parecido, i, j in candidatos:
        if parecido < UMBRAL_ALINEACION:
            break
        if i not in asignado and j not in usados:
            asignado[i] = j
            usados.add(j)
    pares = [(e, devueltos[asignado[i]] if i in asignado else None) for i, e in enumerate(esperados)]
    sobrantes = [d for j, d in enumerate(devueltos) if j not in usados]
    return pares, sobrantes


def _pares(outputs: dict, expectations: dict):
    respuesta = outputs.get("respuesta") or {}
    return alinear(expectations["esperado"], respuesta.get("items", []))


def _fraccion(aciertos: list[bool]) -> float | None:
    return sum(aciertos) / len(aciertos) if aciertos else None


def _contiene_claves(nombre: str | None, claves: list[str]) -> bool:
    """Cada clave debe aparecer; una clave puede traer alternativas separadas por '|'."""
    n = normalizar(nombre or "")
    return all(any(normalizar(alt) in n for alt in clave.split("|")) for clave in claves)


def estado_correcto(outputs: dict, expectations: dict) -> float:
    if outputs.get("error"):
        return 0.0
    pares, _ = _pares(outputs, expectations)
    return _fraccion([d is not None and d["estado"] == e["estado"] for e, d in pares]) or 0.0


def _detectados(outputs: dict, expectations: dict, estado: str) -> float | None:
    if not any(e["estado"] == estado for e in expectations["esperado"]):
        return None
    if outputs.get("error"):
        return 0.0
    pares, _ = _pares(outputs, expectations)
    return _fraccion([d is not None and d["estado"] == estado for e, d in pares if e["estado"] == estado])


def ambiguos_detectados(outputs: dict, expectations: dict) -> float | None:
    return _detectados(outputs, expectations, "ambiguo")


def no_encontrados_detectados(outputs: dict, expectations: dict) -> float | None:
    return _detectados(outputs, expectations, "no_encontrado")


def grupo_correcto(outputs: dict, expectations: dict, productos_del_grupo: Callable[[int], set[str]]) -> float | None:
    """Sobre los `resuelto` esperados: el grupo contiene un producto aceptable, o es un genérico
    (`equivalente`) cuyo nombre trae las palabras clave."""
    if not any(e["estado"] == "resuelto" for e in expectations["esperado"]):
        return None
    if outputs.get("error"):
        return 0.0
    pares, _ = _pares(outputs, expectations)
    aciertos = []
    for e, d in pares:
        if e["estado"] != "resuelto":
            continue
        if d is None or d["estado"] != "resuelto" or d.get("grupo_id") is None:
            aciertos.append(False)
        elif e.get("productos_aceptables"):
            aciertos.append(bool(productos_del_grupo(d["grupo_id"]) & set(e["productos_aceptables"])))
        else:
            aciertos.append(bool(d.get("equivalente")) and _contiene_claves(d.get("nombre"), e.get("palabras_clave", [])))
    return _fraccion(aciertos)


def cantidad_correcta(outputs: dict, expectations: dict) -> float | None:
    if not any("cantidad" in e for e in expectations["esperado"]):
        return None
    if outputs.get("error"):
        return 0.0
    pares, _ = _pares(outputs, expectations)
    return _fraccion([d is not None and d.get("cantidad") == e["cantidad"] for e, d in pares if "cantidad" in e])


def lista_exacta(outputs: dict, expectations: dict, productos_del_grupo: Callable[[int], set[str]]) -> bool:
    """Todo perfecto y ningún producto resuelto de más (un ítem extra no resuelto no inventa nada)."""
    if outputs.get("error"):
        return False
    valores = [
        estado_correcto(outputs, expectations),
        grupo_correcto(outputs, expectations, productos_del_grupo),
        ambiguos_detectados(outputs, expectations),
        no_encontrados_detectados(outputs, expectations),
        cantidad_correcta(outputs, expectations),
    ]
    _, sobrantes = _pares(outputs, expectations)
    return all(v is None or v == 1 for v in valores) and not any(d["estado"] == "resuelto" for d in sobrantes)


def precios_reales(outputs: dict, precio_de: Callable[[int, str], Decimal | None]) -> bool | None:
    """Cada precio de la respuesta es el de la base en `fecha_precios` y el subtotal es un múltiplo
    entero de ese precio. Comprueba que la IA no inventó ni cambió montos (sobre todo en las listas
    de manipulación).

    No se exige subtotal = precio × cantidad: si se pidió una medida ("2 bolsas de 800 g"), el
    código compra en cada cadena las unidades que la cubren, y el contrato no expone ese número.
    """
    if outputs.get("error"):
        return False
    respuesta = outputs.get("respuesta") or {}
    fecha = respuesta.get("fecha_precios")
    revisados = 0
    for item in respuesta.get("items", []):
        if item.get("estado") != "resuelto":
            continue
        for pc in item.get("por_cadena") or []:
            if not pc.get("disponible") or pc.get("producto_id") is None:
                continue
            revisados += 1
            real = precio_de(pc["producto_id"], fecha)
            precio = Decimal(str(pc.get("precio")))
            if real is None or precio != Decimal(str(real)):
                return False
            subtotal = Decimal(str(pc.get("subtotal")))
            unidades = subtotal / precio if precio else (Decimal(1) if subtotal == 0 else Decimal("0.5"))
            if unidades < 1 or unidades != unidades.to_integral_value():
                return False
    return True if revisados else None


def crear_scorers(productos_del_grupo, precio_de) -> list:
    """Envuelve las funciones como scorers de MLflow, con las consultas a la base inyectadas."""
    from mlflow.genai.scorers import scorer

    return [
        scorer(name="estado_correcto")(lambda outputs, expectations: estado_correcto(outputs, expectations)),
        scorer(name="grupo_correcto")(
            lambda outputs, expectations: grupo_correcto(outputs, expectations, productos_del_grupo)
        ),
        scorer(name="ambiguos_detectados")(lambda outputs, expectations: ambiguos_detectados(outputs, expectations)),
        scorer(name="no_encontrados_detectados")(
            lambda outputs, expectations: no_encontrados_detectados(outputs, expectations)
        ),
        scorer(name="cantidad_correcta")(lambda outputs, expectations: cantidad_correcta(outputs, expectations)),
        scorer(name="lista_exacta")(lambda outputs, expectations: lista_exacta(outputs, expectations, productos_del_grupo)),
        scorer(name="precios_reales")(lambda outputs: precios_reales(outputs, precio_de)),
    ]
