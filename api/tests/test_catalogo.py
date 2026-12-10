def _por_cadena(grupo: dict) -> dict:
    return {p["cadena_id"]: p for p in grupo["precios"]}


def test_cadenas(cliente):
    cuerpo = cliente.get("/cadenas").json()
    ids = {c["id"] for c in cuerpo}
    assert {"walmart", "latorre"} <= ids
    assert set(cuerpo[0]) == {"id", "nombre", "grupo_empresarial"}


def test_papel_de_bano_entre_los_3_primeros(cliente):
    cuerpo = cliente.get("/productos/buscar", params={"q": "papel de baño"}).json()
    assert 9002 in [g["grupo_id"] for g in cuerpo[:3]]


def test_limite(cliente):
    assert len(cliente.get("/productos/buscar", params={"q": "leche", "limite": 1}).json()) == 1
    respuesta = cliente.get("/productos/buscar", params={"q": "leche", "limite": 31})
    assert respuesta.status_code == 422
    assert "limite" in respuesta.json()["detail"]


def test_q_corta_responde_422_con_detail_en_texto(cliente):
    respuesta = cliente.get("/productos/buscar", params={"q": "a"})
    assert respuesta.status_code == 422
    detail = respuesta.json()["detail"]
    assert isinstance(detail, str)
    assert detail == "Solicitud inválida. q: debe tener al menos 2 caracteres"


def test_q_solo_espacios_responde_422(cliente):
    assert cliente.get("/productos/buscar", params={"q": "   "}).status_code == 422


def test_sin_resultados_devuelve_lista_vacia(cliente):
    assert cliente.get("/productos/buscar", params={"q": "zzxxqq"}).json() == []


def test_precios_por_cadena(cliente):
    leche = next(g for g in cliente.get("/productos/buscar", params={"q": "leche vaquita"}).json() if g["grupo_id"] == 9001)
    assert leche["presentacion"] == "1 L"
    assert leche["imagen_url"] == "https://ejemplo.invalid/90011.jpg"
    precios = _por_cadena(leche)
    assert set(precios) == {"walmart", "latorre"}  # una entrada por cadena
    walmart = precios["walmart"]
    assert walmart["producto_id"] == 90011  # el inactivo (90019, más barato) no aparece
    assert walmart["precio"] == 13.50
    assert walmart["precio_regular"] == 13.95
    assert walmart["fecha"] == "2026-12-08"
    assert walmart["precio_unitario"] == 13.50
    assert walmart["unidad_referencia"] == "litro"


def test_no_disponible_sin_precio(cliente):
    aceite = cliente.get("/productos/9004").json()
    latorre = _por_cadena(aceite)["latorre"]
    assert latorre["disponible"] is False
    assert latorre["precio"] is None
    assert latorre["precio_unitario"] is None
    walmart = _por_cadena(aceite)["walmart"]
    assert walmart["precio_unitario"] == 30.53


def test_detalle_historial_ordenado(cliente):
    cuerpo = cliente.get("/productos/9001").json()
    historial = [(h["cadena_id"], h["fecha"], h["precio"]) for h in cuerpo["historial"]]
    assert historial == [
        ("latorre", "2026-12-07", 12.95),
        ("latorre", "2026-12-08", 12.95),
        ("walmart", "2026-12-07", 13.95),
        ("walmart", "2026-12-08", 13.50),
    ]


def test_detalle_404(cliente):
    respuesta = cliente.get("/productos/999999")
    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "No existe el producto 999999"}


def test_detalle_id_no_entero_422(cliente):
    respuesta = cliente.get("/productos/abc")
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"] == "Solicitud inválida. grupo_id: debe ser un número entero"


def test_patron_inicio_limpia_el_texto():
    from app.catalogo import patron_inicio

    assert patron_inicio("Azúcar") == "^azucar(s|es)?( |$)"
    assert patron_inicio("  pasta   dental ") == "^pasta dental(s|es)?( |$)"
    assert patron_inicio("aceite (de) cocina.*") == "^aceite de cocina(s|es)?( |$)"  # nunca regex del usuario
    assert patron_inicio("¿?") == ""


def test_nombre_que_empieza_con_la_consulta_sale_primero(conn, cliente):
    """"azúcar" no debe traer primero "Bebida … Sin Azúcar" (hallazgo de la evaluación F08)."""
    for gid, nombre in [(98001, "Bebida Almendra Sin Azúcar"), (98002, "Yogurt Griego Sin Azúcar"),
                        (98003, "Azúcar Blanca Caña Real")]:
        conn.execute("INSERT INTO grupos (id, nombre, categoria) VALUES (%s, %s, 'abarrotes')", (gid, nombre))
        conn.execute(
            """INSERT INTO productos (id, cadena_id, sku_cadena, nombre, categoria)
               VALUES (%s, 'walmart', %s, %s, 'abarrotes')""",
            (gid, f"sku-{gid}", nombre),
        )
        conn.execute("INSERT INTO producto_grupo (producto_id, grupo_id, confianza, metodo) VALUES (%s, %s, 1, 'texto')",
                     (gid, gid))
    r = cliente.get("/productos/buscar", params={"q": "azúcar"}).json()
    assert r[0]["nombre"] == "Azúcar Blanca Caña Real"
