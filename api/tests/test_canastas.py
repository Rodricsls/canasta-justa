"""F03: canastas guardadas contra la base de prueba (transacción revertida)."""

import uuid
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator, FormatChecker
from psycopg.types.json import Jsonb

CONTRATO = Path(__file__).resolve().parents[2] / "contratos" / "openapi.yaml"


@pytest.fixture(scope="module")
def componentes():
    return yaml.safe_load(CONTRATO.read_text(encoding="utf-8"))["components"]


def validar(componentes, instancia, esquema, lista=False):
    ref = {"$ref": f"#/components/schemas/{esquema}"}
    schema = {"type": "array", "items": ref} if lista else ref
    Draft202012Validator({**schema, "components": componentes}, format_checker=FormatChecker()).validate(instancia)


def crear(cliente, **cuerpo):
    cuerpo.setdefault("nombre", "Compra de la semana")
    return cliente.post("/canastas", json=cuerpo)


def test_crear(cliente, componentes):
    r = crear(cliente, items=[{"grupo_id": 9001, "cantidad": 2}, {"grupo_id": 9006, "cantidad": 1},
                              {"grupo_id": 9001, "cantidad": 1}])
    assert r.status_code == 201, r.text
    c = r.json()
    validar(componentes, c, "Canasta")
    assert uuid.UUID(c["id"]).version == 4
    assert [(i["grupo_id"], i["cantidad"]) for i in c["items"]] == [(9001, 3), (9006, 1)]  # repetidos se suman
    assert c["items"][0]["nombre"] == "Leche entera La Vaquita 1 L"
    assert c["avisos_no_leidos"] == 0 and c["excluir_cadenas"] == []


@pytest.mark.parametrize(
    ("cuerpo", "fragmento"),
    [
        ({"items": [{"grupo_id": 999999, "cantidad": 1}]}, "no existe el producto 999999"),
        ({"excluir_cadenas": ["superx"]}, "cadena desconocida superx"),
        ({"nombre": ""}, "nombre"),
        ({"items": [{"grupo_id": 9001, "cantidad": 60}, {"grupo_id": 9001, "cantidad": 60}]}, "como máximo 99"),
    ],
)
def test_crear_invalida(cliente, cuerpo, fragmento):
    r = crear(cliente, **cuerpo)
    assert r.status_code == 422 and fragmento in r.json()["detail"]


def test_obtener_cambiar_borrar(cliente):
    c = crear(cliente).json()
    assert cliente.get(f"/canastas/{c['id']}").json()["nombre"] == "Compra de la semana"
    cambiada = cliente.patch(f"/canastas/{c['id']}", json={"nombre": "Mensual", "excluir_cadenas": ["walmart"]}).json()
    assert cambiada["nombre"] == "Mensual" and cambiada["excluir_cadenas"] == ["walmart"]
    assert cliente.patch(f"/canastas/{c['id']}", json={"nombre": "Solo nombre"}).json()["excluir_cadenas"] == ["walmart"]
    assert cliente.delete(f"/canastas/{c['id']}").status_code == 204
    assert cliente.get(f"/canastas/{c['id']}").status_code == 404


def test_inexistente_404_y_mal_formado_422(cliente):
    otro = uuid.uuid4()
    for respuesta in (cliente.get(f"/canastas/{otro}"), cliente.delete(f"/canastas/{otro}"),
                      cliente.get(f"/canastas/{otro}/cotizacion"), cliente.get(f"/canastas/{otro}/avisos")):
        assert respuesta.status_code == 404
        assert respuesta.json() == {"detail": "No existe la canasta"}
    assert cliente.get("/canastas/abc").status_code == 422


def test_items(cliente):
    c = crear(cliente, items=[{"grupo_id": 9001, "cantidad": 1}]).json()
    base = f"/canastas/{c['id']}/items"
    c = cliente.post(base, json={"grupo_id": 9001, "cantidad": 2}).json()
    assert c["items"][0]["cantidad"] == 3  # ya estaba: suma
    c = cliente.post(base, json={"grupo_id": 9008, "cantidad": 1}).json()
    assert len(c["items"]) == 2
    item_id = c["items"][1]["id"]
    assert cliente.patch(f"{base}/{item_id}", json={"cantidad": 5}).json()["items"][1]["cantidad"] == 5
    assert cliente.patch(f"{base}/{item_id}", json={"cantidad": 0}).status_code == 422
    assert cliente.patch(f"{base}/{item_id}", json={"cantidad": 100}).status_code == 422
    r = cliente.post(base, json={"grupo_id": 9001, "cantidad": 97})
    assert r.status_code == 422 and "como máximo 99" in r.json()["detail"]
    assert len(cliente.delete(f"{base}/{item_id}").json()["items"]) == 1
    assert cliente.delete(f"{base}/{item_id}").status_code == 404


def test_item_de_otra_canasta_404(cliente):
    a = crear(cliente, items=[{"grupo_id": 9001, "cantidad": 1}]).json()
    b = crear(cliente).json()
    item_de_a = a["items"][0]["id"]
    r = cliente.patch(f"/canastas/{b['id']}/items/{item_de_a}", json={"cantidad": 2})
    assert r.status_code == 404 and r.json()["detail"] == "No existe el producto en la canasta"


def test_maximo_50_productos(cliente, conn):
    conn.execute(
        """INSERT INTO grupos (id, nombre, categoria) SELECT 95000 + n, 'Grupo ' || n, 'abarrotes'
           FROM generate_series(1, 51) n"""
    )
    c = crear(cliente, items=[{"grupo_id": 95000 + n, "cantidad": 1} for n in range(1, 51)]).json()
    r = cliente.post(f"/canastas/{c['id']}/items", json={"grupo_id": 95051, "cantidad": 1})
    assert r.status_code == 422 and "como máximo 50 productos" in r.json()["detail"]


def test_cotizacion_igual_a_items(cliente, componentes):
    items = [{"grupo_id": 9001, "cantidad": 2}, {"grupo_id": 9008, "cantidad": 1}]
    c = crear(cliente, items=items).json()
    de_canasta = cliente.get(f"/canastas/{c['id']}/cotizacion").json()
    directa = cliente.post("/cotizaciones", json={"items": items}).json()
    validar(componentes, de_canasta, "Cotizacion")
    assert de_canasta["por_cadena"] == directa["por_cadena"]
    assert de_canasta["tienda_unica"] == directa["tienda_unica"]


def test_cotizacion_respeta_excluir_y_canasta_vacia(cliente):
    c = crear(cliente, items=[{"grupo_id": 9001, "cantidad": 1}], excluir_cadenas=["walmart"]).json()
    r = cliente.get(f"/canastas/{c['id']}/cotizacion").json()
    assert [t["cadena_id"] for t in r["por_cadena"]] == ["latorre"]
    vacia = crear(cliente).json()
    r = cliente.get(f"/canastas/{vacia['id']}/cotizacion").json()
    assert r["items"] == [] and all(t["total_comparable"] == 0 for t in r["por_cadena"])
    todas = crear(cliente, excluir_cadenas=["walmart", "latorre"]).json()
    assert cliente.get(f"/canastas/{todas['id']}/cotizacion").status_code == 422


def test_historial_y_avisos(cliente, conn, componentes):
    c = crear(cliente, items=[{"grupo_id": 9001, "cantidad": 1}]).json()
    cid = c["id"]
    for fecha, unica, totales in [("2026-12-09", "walmart", {"walmart": 55.8, "latorre": 56.1}),
                                  ("2026-12-10", "latorre", {"walmart": 56.15, "latorre": 53.5})]:
        resultado = {"tienda_unica": {"cadena_id": unica, "total_comparable": totales[unica]},
                     "por_cadena": [{"cadena_id": k, "total_comparable": v} for k, v in totales.items()]}
        conn.execute("INSERT INTO cotizaciones_canasta (canasta_id, fecha, resultado) VALUES (%s, %s, %s)",
                     (cid, fecha, Jsonb(resultado)))
    ids = []
    for fecha, tipo, leido in [("2026-12-09", "no_disponible", True), ("2026-12-10", "cambio_tienda", False)]:
        fila = conn.execute(
            "INSERT INTO avisos (canasta_id, fecha, tipo, mensaje, datos, leido) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
            (cid, fecha, tipo, f"aviso {tipo}", Jsonb({"x": 1}), leido),
        ).fetchone()
        ids.append(fila["id"])

    historial = cliente.get(f"/canastas/{cid}/historial").json()
    validar(componentes, historial, "PuntoHistorial", lista=True)
    assert [p["fecha"] for p in historial] == ["2026-12-10", "2026-12-09"]
    assert historial[0]["tienda_unica"] == {"cadena_id": "latorre", "total_comparable": 53.5}

    avisos = cliente.get(f"/canastas/{cid}/avisos").json()
    validar(componentes, avisos, "Aviso", lista=True)
    assert [a["tipo"] for a in avisos] == ["cambio_tienda", "no_disponible"]
    assert cliente.get(f"/canastas/{cid}").json()["avisos_no_leidos"] == 1
    marcado = cliente.patch(f"/canastas/{cid}/avisos/{ids[1]}", json={"leido": True}).json()
    assert marcado["leido"] is True
    assert cliente.get(f"/canastas/{cid}").json()["avisos_no_leidos"] == 0
    assert cliente.patch(f"/canastas/{cid}/avisos/999999", json={"leido": True}).status_code == 404


def test_reportes(cliente):
    assert cliente.post("/reportes", json={"tipo": "precio", "grupo_id": 9001, "cadena_id": "walmart",
                                           "comentario": "el precio cambió"}).status_code == 201
    r = cliente.post("/reportes", json={"tipo": "precio", "grupo_id": 999999})
    assert r.status_code == 422 and "no existe el producto" in r.json()["detail"]
    assert cliente.post("/reportes", json={"tipo": "otro", "grupo_id": 9001}).status_code == 422


def test_altas_simultaneas_del_mismo_producto_se_suman():
    """Dos conexiones agregan el mismo grupo a la vez: la segunda espera y suma (antes, 500)."""
    import os
    import threading

    import psycopg
    from psycopg.rows import dict_row

    from app import canastas

    url = os.environ.get("DATABASE_URL")
    if not url:
        pytest.skip("Sin DATABASE_URL")
    canasta_id = uuid.uuid4()
    with psycopg.connect(url, row_factory=dict_row, autocommit=True) as preparar:
        grupo_id = preparar.execute(
            "INSERT INTO grupos (nombre, categoria) VALUES ('Prueba concurrencia', 'abarrotes') RETURNING id"
        ).fetchone()["id"]
        preparar.execute("INSERT INTO canastas (id, nombre) VALUES (%s, 'Concurrencia')", (canasta_id,))
    try:
        a = psycopg.connect(url, row_factory=dict_row)
        b = psycopg.connect(url, row_factory=dict_row)
        errores = []

        def segunda():
            try:
                canastas.agregar_item(b, canasta_id, grupo_id, 3)
                b.commit()
            except Exception as error:  # noqa: BLE001 - se reporta en la aserción
                errores.append(error)
                b.rollback()

        canastas.agregar_item(a, canasta_id, grupo_id, 2)  # sin commit: tiene el bloqueo
        hilo = threading.Thread(target=segunda)
        hilo.start()
        hilo.join(timeout=1)
        assert hilo.is_alive(), "la segunda alta debía esperar a la primera"
        a.commit()
        hilo.join(timeout=10)
        assert not errores
        with psycopg.connect(url, row_factory=dict_row) as ver:
            filas = ver.execute(
                "SELECT cantidad FROM canasta_items WHERE canasta_id = %s", (canasta_id,)
            ).fetchall()
        assert [f["cantidad"] for f in filas] == [5]
    finally:
        a.close()
        b.close()
        with psycopg.connect(url, autocommit=True) as limpiar:
            limpiar.execute("DELETE FROM canastas WHERE id = %s", (canasta_id,))
            limpiar.execute("DELETE FROM grupos WHERE id = %s", (grupo_id,))
