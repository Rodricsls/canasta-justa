import json
from datetime import date
from pathlib import Path

import httpx

from worker.__main__ import recolectar
from worker.config import CADENAS, cadenas_activas
from worker.vtex import ClienteVtex

DATOS = Path(__file__).parent / "datos"
FECHA = date(2026, 12, 9)


def test_cadenas_activas(monkeypatch):
    monkeypatch.setenv("CADENAS_ACTIVAS", "walmart, latorre,")
    assert cadenas_activas() == ["walmart", "latorre"]


def cliente_falso(cadena):
    """Responde con los productos guardados a cualquier término (sin red)."""
    productos = json.loads((DATOS / "latorre_aceite.json").read_text(encoding="utf-8"))
    return ClienteVtex(
        cadena.url, "PruebaBot/1.0", pausa=0,
        transporte=httpx.MockTransport(lambda r: httpx.Response(206, json=productos)),
        dormir=lambda s: None,
    )


class ConexionFalsa:
    def close(self):
        pass


class Guardado:
    def __init__(self):
        self.llamadas = []

    def __call__(self, conn, cadena, productos, fecha):
        self.llamadas.append((cadena.id, productos, fecha))
        unicos = {p.sku_cadena for p in productos}
        return len(unicos), len(unicos)


def test_recolectar_filtra_deduplica_y_resume(capsys):
    guardar = Guardado()
    codigo, [resumen] = recolectar(["latorre"], ConexionFalsa, cliente_falso, guardar, FECHA)
    assert codigo == 0
    [(cadena_id, productos, fecha)] = guardar.llamadas
    assert (cadena_id, fecha) == ("latorre", FECHA)
    # El limpiador Pledge solo entra con los términos de limpieza, nunca como abarrotes
    pledge = [p for p in productos if "Pledge" in p.nombre]
    assert pledge and all(p.categoria == "limpieza" for p in pledge)
    assert all(p.categoria == "abarrotes" for p in productos if "Presa" in p.nombre)
    assert resumen.productos == 3 and resumen.errores == 0
    assert "[latorre] términos=" in capsys.readouterr().out


def test_falla_una_cadena_no_detiene_las_demas(monkeypatch):
    monkeypatch.setitem(CADENAS, "rota", CADENAS["latorre"].__class__("rota", "Rota", "Grupo", "https://rota.example"))

    def crear(cadena):
        if cadena.id == "rota":
            raise httpx.ConnectError("sin red")
        return cliente_falso(cadena)

    guardar = Guardado()
    codigo, resumenes = recolectar(["rota", "desconocida", "latorre"], ConexionFalsa, crear, guardar, FECHA)
    assert codigo == 0
    assert [r.fallo is None for r in resumenes] == [False, False, True]
    assert "cadena desconocida" in resumenes[1].fallo
    assert [c[0] for c in guardar.llamadas] == ["latorre"]


def test_todas_fallan_sale_con_1():
    def guardar(*_):
        raise RuntimeError("base caída")

    codigo, [resumen] = recolectar(["latorre"], ConexionFalsa, cliente_falso, guardar, FECHA)
    assert codigo == 1
    assert "base caída" in resumen.fallo
