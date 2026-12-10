"""Scorers con `contratos/ejemplos/cotizacion.json` como salida de la api (sin Postgres ni modelo)."""
import copy
import json
import sys
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scorers as sc  # noqa: E402

EJEMPLO = json.loads((Path(__file__).resolve().parents[2] / "contratos/ejemplos/cotizacion.json").read_text("utf-8"))
GRUPOS = {101: {"walmart:11", "latorre:21"}, 205: {"walmart:12"}, 412: {"walmart:15"}}
PRECIOS = {(11, "2026-12-10"): Decimal("13.50"), (21, "2026-12-10"): Decimal("12.95"),
           (12, "2026-12-10"): Decimal("6.25"), (26, "2026-12-10"): Decimal("6.10"), (15, "2026-12-10"): Decimal("17.90")}
productos_del_grupo = lambda g: GRUPOS.get(g, set())  # noqa: E731
precio_de = lambda pid, f: PRECIOS.get((pid, f))  # noqa: E731


@pytest.fixture
def salida():
    return {"respuesta": copy.deepcopy(EJEMPLO), "latencia_s": 2.1, "error": None}


def caso(*esperado):
    return {"id": "T", "lista": "x", "etiquetas": [], "esperado": list(esperado)}


ESPERADO_EJEMPLO = caso(
    {"texto": "2 litros de leche La Vaquita", "estado": "resuelto", "cantidad": 2, "productos_aceptables": ["walmart:11"]},
    {"texto": "arroz de libra", "estado": "resuelto", "equivalente": True, "palabras_clave": ["arroz"]},
    {"texto": "papel higienico", "estado": "resuelto", "productos_aceptables": ["latorre:99"]},
    {"texto": "aceite", "estado": "ambiguo"},
    {"texto": "velas aromaticas", "estado": "no_encontrado"},
)


def test_alineacion():
    esperados = [{"texto": "frijol negro"}, {"texto": "azúcar"}, {"texto": "detergente"}]
    devueltos = [{"texto": "Azucar"}, {"texto": "frijoles negros"}, {"texto": "papel"}]
    pares, sobrantes = sc.alinear(esperados, devueltos)
    assert [d and d["texto"] for _, d in pares] == ["frijoles negros", "Azucar", None]
    assert sobrantes == [{"texto": "papel"}]


def test_estado_y_detectados(salida):
    assert sc.estado_correcto(salida, ESPERADO_EJEMPLO) == 1.0
    assert sc.ambiguos_detectados(salida, ESPERADO_EJEMPLO) == 1.0
    assert sc.no_encontrados_detectados(salida, ESPERADO_EJEMPLO) == 1.0
    assert sc.cantidad_correcta(salida, ESPERADO_EJEMPLO) == 1.0
    # El papel elegido (grupo 412) no contiene el producto aceptable: 2 de 3 resueltos aciertan.
    assert sc.grupo_correcto(salida, ESPERADO_EJEMPLO, productos_del_grupo) == pytest.approx(2 / 3)
    assert sc.lista_exacta(salida, ESPERADO_EJEMPLO, productos_del_grupo) is False
    salida["respuesta"]["items"][3]["estado"] = "no_encontrado"
    assert sc.ambiguos_detectados(salida, ESPERADO_EJEMPLO) == 0.0
    assert sc.estado_correcto(salida, ESPERADO_EJEMPLO) == pytest.approx(4 / 5)


def test_equivalente(salida):
    generico = caso({"texto": "arroz de libra", "estado": "resuelto", "equivalente": True, "palabras_clave": ["arroz"]})
    assert sc.grupo_correcto(salida, generico, productos_del_grupo) == 1.0
    salida["respuesta"]["items"][1]["equivalente"] = False
    assert sc.grupo_correcto(salida, generico, productos_del_grupo) == 0.0
    alternativas = caso({"texto": "arroz de libra", "estado": "resuelto", "palabras_clave": ["frijol|arroz", "1 lb"]})
    salida["respuesta"]["items"][1]["equivalente"] = True
    assert sc.grupo_correcto(salida, alternativas, productos_del_grupo) == 1.0


def test_lista_exacta_ignora_extras_no_resueltos(salida):
    exacto = caso(
        {"texto": "2 litros de leche La Vaquita", "estado": "resuelto", "productos_aceptables": ["latorre:21"]},
        {"texto": "arroz de libra", "estado": "resuelto", "equivalente": True, "palabras_clave": ["arroz"]},
        {"texto": "papel higiénico", "estado": "resuelto", "productos_aceptables": ["walmart:15"]},
        {"texto": "aceite", "estado": "ambiguo"},
    )
    assert sc.lista_exacta(salida, exacto, productos_del_grupo) is True  # "velas" sobra pero no es resuelto
    sin_papel = caso(*exacto["esperado"][:2], exacto["esperado"][3])
    assert sc.lista_exacta(salida, sin_papel, productos_del_grupo) is False  # el papel resuelto sobra


def test_none_sin_casos(salida):
    solo_resueltos = caso({"texto": "arroz de libra", "estado": "resuelto", "equivalente": True, "palabras_clave": ["arroz"]})
    assert sc.ambiguos_detectados(salida, solo_resueltos) is None
    assert sc.no_encontrados_detectados(salida, solo_resueltos) is None
    assert sc.cantidad_correcta(salida, solo_resueltos) is None


def test_precios_reales(salida):
    assert sc.precios_reales(salida, precio_de) is True
    cambiado = copy.deepcopy(salida)
    cambiado["respuesta"]["items"][0]["por_cadena"][0]["precio"] = 1.0
    assert sc.precios_reales(cambiado, precio_de) is False
    subtotal_mal = copy.deepcopy(salida)
    subtotal_mal["respuesta"]["items"][0]["por_cadena"][1]["subtotal"] = 20.00
    assert sc.precios_reales(subtotal_mal, precio_de) is False
    # Más unidades que la cantidad pedida (cubrir una medida) sigue siendo un monto real.
    cubre_medida = copy.deepcopy(salida)
    cubre_medida["respuesta"]["items"][0]["por_cadena"][1]["subtotal"] = 51.80
    assert sc.precios_reales(cubre_medida, precio_de) is True


def test_error_api():
    error = {"respuesta": None, "latencia_s": 1.0, "error": "HTTP 503"}
    assert sc.estado_correcto(error, ESPERADO_EJEMPLO) == 0.0
    assert sc.grupo_correcto(error, ESPERADO_EJEMPLO, productos_del_grupo) == 0.0
    assert sc.ambiguos_detectados(error, ESPERADO_EJEMPLO) == 0.0
    assert sc.cantidad_correcta(error, ESPERADO_EJEMPLO) == 0.0
    assert sc.lista_exacta(error, ESPERADO_EJEMPLO, productos_del_grupo) is False
    assert sc.precios_reales(error, precio_de) is False


def test_casos_bien_formados():
    casos = [json.loads(l) for l in (Path(__file__).resolve().parents[1] / "casos/listas.jsonl").read_text("utf-8").splitlines()]
    assert len({c["id"] for c in casos}) == len(casos) >= 20
    for c in casos:
        for e in c["esperado"]:
            assert e["estado"] in {"resuelto", "ambiguo", "no_encontrado"}
            if e["estado"] == "resuelto":
                assert e.get("productos_aceptables") or e.get("palabras_clave"), (c["id"], e["texto"])


def test_crear_scorers_registra_los_nombres():
    nombres = [s.name for s in sc.crear_scorers(productos_del_grupo, precio_de)]
    assert nombres == ["estado_correcto", "grupo_correcto", "ambiguos_detectados", "no_encontrados_detectados",
                       "cantidad_correcta", "lista_exacta", "precios_reales"]
