"""F05: recotización diaria y avisos, con dos fotografías de precios de fechas distintas."""

from decimal import Decimal

from app import recotizar
from app.esquemas import Cotizacion

NOMBRES = {"walmart": "Walmart", "latorre": "La Torre"}
UMBRAL = Decimal("0.05")

# Día 2: Walmart baja precios y el jabón deja de estar disponible en La Torre.
DIA_2 = """
INSERT INTO precios (producto_id, fecha, precio, disponible) VALUES
    (90011, '2026-12-09', 12.00, true), (90012, '2026-12-09', 22.00, true), (90013, '2026-12-09', 8.00, true),
    (90021, '2026-12-09', 12.95, true), (90022, '2026-12-09', 23.50, true), (90023, '2026-12-09', 8.50, false)
"""


def resultado(tienda, totales, items=()):
    """Cotización guardada mínima para la función pura."""
    return {
        "tienda_unica": {"cadena_id": tienda, "total_comparable": totales.get(tienda, 0)},
        "por_cadena": [{"cadena_id": c, "total_comparable": t} for c, t in totales.items()],
        "items": [
            {"grupo_id": g, "nombre": n,
             "por_cadena": [{"cadena_id": c, "disponible": d, "precio": 1.0 if d else None} for c, d in disp.items()]}
            for g, n, disp in items
        ],
    }


def tipos(avisos):
    return sorted(a["tipo"] for a in avisos)


def test_sin_anterior_no_hay_avisos():
    assert recotizar.avisos_entre(None, resultado("walmart", {"walmart": 10, "latorre": 11}), NOMBRES, UMBRAL) == []


def test_cambio_de_tienda():
    antes = resultado("walmart", {"walmart": 55.80, "latorre": 56.10})
    hoy = resultado("latorre", {"walmart": 56.15, "latorre": 53.50})
    avisos = recotizar.avisos_entre(antes, hoy, NOMBRES, Decimal("0.5"))
    assert avisos == [{
        "tipo": "cambio_tienda",
        "mensaje": "Hoy tu canasta sale Q2.65 más barata en La Torre que en Walmart",
        "datos": {"antes": "walmart", "ahora": "latorre", "diferencia": 2.65},
    }]


def test_empate_no_es_cambio_de_tienda():
    antes = resultado("walmart", {"walmart": 50, "latorre": 51})
    hoy = resultado("latorre", {"walmart": 50, "latorre": 50})
    assert "cambio_tienda" not in tipos(recotizar.avisos_entre(antes, hoy, NOMBRES, UMBRAL))


def test_variacion_sobre_y_bajo_el_umbral():
    antes = resultado("latorre", {"walmart": 60, "latorre": 52.30})
    sube = recotizar.avisos_entre(antes, resultado("latorre", {"walmart": 60, "latorre": 55.50}), NOMBRES, UMBRAL)
    assert sube[0]["mensaje"] == "Tu canasta subió Q3.20 (6.1 %) en La Torre: hoy cuesta Q55.50"
    assert sube[0]["datos"] == {"cadena_id": "latorre", "antes": 52.3, "ahora": 55.5, "variacion_pct": 6.1}
    baja = recotizar.avisos_entre(antes, resultado("latorre", {"walmart": 60, "latorre": 48.00}), NOMBRES, UMBRAL)
    assert baja[0]["mensaje"].startswith("Tu canasta bajó Q4.30")
    poco = recotizar.avisos_entre(antes, resultado("latorre", {"walmart": 60, "latorre": 53.00}), NOMBRES, UMBRAL)
    assert poco == []



def test_sin_tienda_unica_no_avisa_cambio_ni_falla():
    """Una canasta sin productos en todas las cadenas tiene tienda única "" (sin ganadora)."""
    con_tienda = resultado("walmart", {"walmart": 10, "latorre": 11})
    sin_tienda = resultado("", {"walmart": 0, "latorre": 0})
    assert "cambio_tienda" not in tipos(recotizar.avisos_entre(con_tienda, sin_tienda, NOMBRES, UMBRAL))
    assert "cambio_tienda" not in tipos(recotizar.avisos_entre(sin_tienda, con_tienda, NOMBRES, UMBRAL))

def test_no_disponible_junta_productos():
    disp = {"walmart": True, "latorre": True}
    antes = resultado("walmart", {"walmart": 10, "latorre": 11},
                      [(1, "Papel higiénico Suave 4 rollos", disp), (2, "Jabón Protex", disp)])
    hoy = resultado("walmart", {"walmart": 10, "latorre": 11},
                    [(1, "Papel higiénico Suave 4 rollos", {"walmart": True, "latorre": False}),
                     (2, "Jabón Protex", {"walmart": False, "latorre": True})])
    [aviso] = recotizar.avisos_entre(antes, hoy, NOMBRES, UMBRAL)
    assert aviso["tipo"] == "no_disponible"
    assert aviso["mensaje"] == ("Papel higiénico Suave 4 rollos no está disponible en La Torre; "
                                "Jabón Protex no está disponible en Walmart")
    assert aviso["datos"]["grupo_id"] == 1 and len(aviso["datos"]["productos"]) == 2


def crear_canasta(cliente, **cuerpo):
    cuerpo.setdefault("nombre", "Semana")
    return cliente.post("/canastas", json=cuerpo).json()["id"]


def test_dos_fotografias_de_punta_a_punta(conn, cliente):
    cid = crear_canasta(cliente, items=[{"grupo_id": 9001, "cantidad": 2}, {"grupo_id": 9002, "cantidad": 1},
                                        {"grupo_id": 9003, "cantidad": 1}])
    dia1 = recotizar.ejecutar(conn, UMBRAL)
    assert str(dia1.fecha) == "2026-12-08" and dia1.cotizadas == 1 and dia1.avisos == 0
    guardado = conn.execute("SELECT resultado FROM cotizaciones_canasta WHERE canasta_id = %s", (cid,)).fetchone()
    Cotizacion.model_validate(guardado["resultado"])  # mismo esquema que el contrato
    assert guardado["resultado"]["tienda_unica"]["cadena_id"] == "latorre"

    conn.execute(DIA_2)
    dia2 = recotizar.ejecutar(conn, UMBRAL)
    assert str(dia2.fecha) == "2026-12-09" and dia2.avisos == 3
    avisos = cliente.get(f"/canastas/{cid}/avisos").json()
    por_tipo = {a["tipo"]: a for a in avisos}
    assert por_tipo["cambio_tienda"]["mensaje"] == "Hoy tu canasta sale Q3.40 más barata en Walmart que en La Torre"
    assert por_tipo["variacion_total"]["mensaje"].startswith("Tu canasta bajó Q")
    assert por_tipo["no_disponible"]["mensaje"] == "Jabón de baño Protex 110 g no está disponible en La Torre"
    assert [p["fecha"] for p in cliente.get(f"/canastas/{cid}/historial").json()] == ["2026-12-09", "2026-12-08"]

    # Idempotente: otra corrida el mismo día no duplica y conserva lo leído.
    cliente.patch(f"/canastas/{cid}/avisos/{por_tipo['cambio_tienda']['id']}", json={"leido": True})
    otra = recotizar.ejecutar(conn, UMBRAL)
    assert otra.avisos == 0
    assert conn.execute("SELECT count(*) AS n FROM cotizaciones_canasta WHERE canasta_id = %s", (cid,)).fetchone()["n"] == 2
    assert cliente.get(f"/canastas/{cid}").json()["avisos_no_leidos"] == 2


def test_omite_vacias_y_todas_excluidas(conn, cliente):
    crear_canasta(cliente)
    crear_canasta(cliente, items=[{"grupo_id": 9001, "cantidad": 1}], excluir_cadenas=["walmart", "latorre"])
    resumen = recotizar.ejecutar(conn, UMBRAL)
    assert resumen.omitidas == 2 and resumen.cotizadas == 0
    assert "omitidas=2" in resumen.linea()
