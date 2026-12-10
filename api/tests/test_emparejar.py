"""F04: emparejamiento entre cadenas con embedder y juez falsos (sin red ni modelo)."""

import hashlib
import math
import re

import pytest

from app import emparejar
from app.ia import Decision, Decisiones, IANoDisponible, Uso


@pytest.fixture(autouse=True)
def sin_esperas(monkeypatch):
    """La pausa antes de reintentar un lote no hace esperar a las pruebas."""
    pausas = []
    monkeypatch.setattr(emparejar.time, "sleep", pausas.append)
    return pausas


class EmbedderPalabras:
    """Bolsa de palabras normalizada a 384 dimensiones: mismo vocabulario → vectores cercanos."""

    def consulta(self, texto):
        return self._vector(texto)

    def pasajes(self, textos):
        return [self._vector(t) for t in textos]

    @staticmethod
    def _vector(texto):
        v = [0.0] * 384
        for palabra in re.findall(r"\w+", texto.lower()):
            v[int(hashlib.md5(palabra.encode()).hexdigest(), 16) % 384] += 1.0
        norma = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norma for x in v]


class JuezFalso:
    """Responde por producto_id según `respuestas` {producto_id: (grupo_id | "candidato", confianza)}."""

    def __init__(self, respuestas=None, falla=False, fallas=0):
        self.respuestas = respuestas or {}
        self.falla = falla  # siempre falla
        self.fallas = fallas  # falla solo las primeras N llamadas (p. ej. un 429 pasajero)
        self.llamadas = 0
        self.entradas = []

    def emparejar(self, entradas, modelo):
        self.llamadas += 1
        self.entradas.append(entradas)
        if self.falla or self.llamadas <= self.fallas:
            raise IANoDisponible("caído")
        items = []
        for e in entradas:
            grupo, confianza, *banderas = self.respuestas.get(e["producto_id"], (None, 0.0))
            if grupo == "candidato":
                grupo = e["candidatos"][0]["grupo_id"]
            marca, variedad, presentacion = banderas or (True, True, True)
            items.append(Decision(producto_id=e["producto_id"], grupo_id=grupo, misma_marca=marca,
                                  misma_variedad=variedad, misma_presentacion=presentacion, confianza=confianza))
        return Decisiones(items=items), Uso()


def producto(conn, id_, cadena, nombre, marca="La Vaquita", ean=None, categoria="abarrotes", medida=(1000, "ml")):
    conn.execute(
        """INSERT INTO productos (id, cadena_id, sku_cadena, ean, nombre, marca, categoria, cantidad_medida, unidad_medida)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (id_, cadena, f"sku-{id_}", ean, nombre, marca, categoria, *medida),
    )


def grupo_de(conn, producto_id):
    return conn.execute("SELECT grupo_id, confianza, metodo FROM producto_grupo WHERE producto_id = %s",
                        (producto_id,)).fetchone()


def correr(conn, juez):
    return emparejar.ejecutar(conn, EmbedderPalabras(), juez, "modelo-falso")


def test_calcula_embeddings_solo_donde_faltan(conn):
    producto(conn, 99001, "walmart", "Leche entera La Vaquita 1 L")
    resumen = correr(conn, JuezFalso())
    assert resumen.embeddings >= 1
    assert conn.execute("SELECT count(*) AS n FROM productos WHERE activo AND embedding IS NULL").fetchone()["n"] == 0
    assert correr(conn, JuezFalso()).embeddings == 0


def test_ean_identico_sin_llm(conn):
    producto(conn, 99001, "walmart", "Leche Entera La Vaquita 1000 ml", ean="7401234567890")
    producto(conn, 99002, "latorre", "LA VAQUITA LECHE 1L", ean="7401234567890")
    juez = JuezFalso()
    resumen = correr(conn, juez)
    a, b = grupo_de(conn, 99001), grupo_de(conn, 99002)
    assert a["grupo_id"] == b["grupo_id"]
    assert b["metodo"] == "ean" and float(b["confianza"]) == 1.0
    assert resumen.por_ean == 1 and juez.llamadas == 0


def test_ean_se_une_a_grupo_existente(conn):
    producto(conn, 99001, "walmart", "Leche Entera La Vaquita 1000 ml", ean="7401234567890")
    producto(conn, 99002, "latorre", "Leche La Vaquita 1L", ean="7401234567890")
    correr(conn, JuezFalso())
    producto(conn, 99003, "walmart", "Leche Vaquita 1 litro", ean="7401234567890")  # misma cadena que 99001
    correr(conn, JuezFalso())
    assert grupo_de(conn, 99003)["grupo_id"] != grupo_de(conn, 99001)["grupo_id"]  # nunca dos de la misma cadena


def test_llm_confirma_y_une(conn):
    producto(conn, 99001, "walmart", "Leche Entera La Vaquita 1L")
    correr(conn, JuezFalso())  # crea el grupo (sin candidatos)
    producto(conn, 99002, "latorre", "La Vaquita leche entera 1L")
    juez = JuezFalso({99002: ("candidato", 0.93)})
    resumen = correr(conn, juez)
    unido = grupo_de(conn, 99002)
    assert unido["grupo_id"] == grupo_de(conn, 99001)["grupo_id"]
    assert unido["metodo"] == "llm" and float(unido["confianza"]) == 0.93
    assert resumen.por_llm == 1 and juez.llamadas == 1
    candidato = juez.entradas[0][0]["candidatos"][0]
    assert candidato["presentacion"] == "1 L" and "precio" not in candidato  # el LLM no ve precios


@pytest.mark.parametrize("respuesta", [(None, 0.9), ("candidato", 0.5), (123456789, 0.99)])
def test_llm_dice_que_no_baja_confianza_o_id_ajeno_crea_grupo(conn, respuesta):
    producto(conn, 99001, "walmart", "Leche Entera La Vaquita 1L")
    correr(conn, JuezFalso())
    producto(conn, 99002, "latorre", "La Vaquita leche entera 2L", medida=(2000, "ml"))
    resumen = correr(conn, JuezFalso({99002: respuesta}))
    assert grupo_de(conn, 99002)["grupo_id"] != grupo_de(conn, 99001)["grupo_id"]
    assert grupo_de(conn, 99002)["metodo"] == "texto"
    assert resumen.grupos_nuevos == 1 and resumen.por_llm == 0


def test_nunca_dos_productos_de_la_misma_cadena(conn):
    producto(conn, 99001, "walmart", "Leche Entera La Vaquita 1L")
    correr(conn, JuezFalso())
    grupo = grupo_de(conn, 99001)["grupo_id"]
    producto(conn, 99002, "walmart", "Leche Entera La Vaquita 1L")  # misma cadena: no es candidato
    juez = JuezFalso({99002: (grupo, 0.99)})
    correr(conn, juez)
    assert grupo_de(conn, 99002)["grupo_id"] != grupo
    assert juez.llamadas == 0


def test_otra_categoria_no_es_candidato(conn):
    producto(conn, 99001, "walmart", "Vaquita 1L")
    correr(conn, JuezFalso())
    producto(conn, 99002, "latorre", "Vaquita 1L", categoria="limpieza")
    juez = JuezFalso()
    correr(conn, juez)
    assert juez.llamadas == 0 and grupo_de(conn, 99002)["grupo_id"] != grupo_de(conn, 99001)["grupo_id"]


def test_idempotente(conn):
    producto(conn, 99001, "walmart", "Leche Entera La Vaquita 1L")
    producto(conn, 99002, "latorre", "La Vaquita leche entera 1L")
    correr(conn, JuezFalso({99002: ("candidato", 0.9)}))
    antes = conn.execute("SELECT count(*) AS g FROM grupos").fetchone()["g"]
    juez = JuezFalso({99002: ("candidato", 0.9)})
    resumen = correr(conn, juez)
    assert resumen.productos == 0 and juez.llamadas == 0
    assert conn.execute("SELECT count(*) AS g FROM grupos").fetchone()["g"] == antes


def test_juez_caido_deja_sin_decidir(conn):
    producto(conn, 99001, "walmart", "Leche Entera La Vaquita 1L")
    correr(conn, JuezFalso())
    producto(conn, 99002, "latorre", "La Vaquita leche entera 1L")
    juez = JuezFalso(falla=True)
    resumen = correr(conn, juez)
    assert juez.llamadas == 2 and resumen.llamadas_llm == 2  # un reintento con pausa
    assert resumen.sin_decidir == 1 and grupo_de(conn, 99002) is None
    assert correr(conn, JuezFalso({99002: ("candidato", 0.9)})).por_llm == 1  # se reintenta después


def test_rechazo_pasajero_se_reintenta_tras_una_pausa(conn, sin_esperas):
    producto(conn, 99001, "walmart", "Leche Entera La Vaquita 1L")
    correr(conn, JuezFalso())
    producto(conn, 99002, "latorre", "La Vaquita leche entera 1L")
    juez = JuezFalso({99002: ("candidato", 0.9)}, fallas=1)
    resumen = correr(conn, juez)
    assert sin_esperas == [emparejar.PAUSA_REINTENTO]
    assert resumen.por_llm == 1 and resumen.sin_decidir == 0 and resumen.llamadas_llm == 2


def test_sin_juez_crea_grupos_sin_candidatos(conn):
    producto(conn, 99001, "walmart", "Leche Entera La Vaquita 1L")
    producto(conn, 99002, "latorre", "La Vaquita leche entera 1L")
    resumen = correr(conn, None)
    # se procesa una cadena a la vez (latorre antes que walmart): la primera crea el grupo
    assert grupo_de(conn, 99002) is not None and grupo_de(conn, 99001) is None
    assert resumen.sin_decidir == 1 and "sin_decidir=1" in resumen.linea()


def test_grupo_nuevo_aparece_en_la_busqueda(conn, cliente):
    producto(conn, 99001, "walmart", "Yogur griego Montaña Azul 500 g", marca="Montaña Azul", medida=(500, "g"))
    conn.execute("INSERT INTO precios (producto_id, fecha, precio) VALUES (99001, CURRENT_DATE, 18.50)")
    correr(conn, JuezFalso())
    r = cliente.get("/productos/buscar", params={"q": "yogur griego"}).json()
    assert any(p["nombre"] == "Yogur griego Montaña Azul 500 g" for p in r)


def test_marca_distinta_no_es_candidato(conn):
    """Con datos reales el modelo unía marcas distintas: el código las filtra antes."""
    producto(conn, 99001, "walmart", "Consomé de pollo Malher doypack", marca="Malher", medida=(450, "g"))
    correr(conn, JuezFalso())
    producto(conn, 99002, "latorre", "Consomé de pollo Carol doypack", marca="Carol", medida=(450, "g"))
    juez = JuezFalso({99002: ("candidato", 0.99)})
    correr(conn, juez)
    assert juez.llamadas == 0 and grupo_de(conn, 99002)["grupo_id"] != grupo_de(conn, 99001)["grupo_id"]


def test_medida_distinta_no_es_candidato_pero_tolera_redondeo(conn):
    producto(conn, 99001, "walmart", "Pan Bimbo blanco", marca="Bimbo", medida=(550, "g"))
    producto(conn, 99002, "walmart", "Arroz Campo Verde libra", marca="Campo Verde", medida=(454, "g"))
    correr(conn, JuezFalso())
    producto(conn, 99003, "latorre", "Pan Bimbo blanco", marca="Bimbo", medida=(210, "g"))
    producto(conn, 99004, "latorre", "Arroz Campo Verde libra", marca="CAMPO-VERDE", medida=(453.6, "g"))
    juez = JuezFalso({99004: ("candidato", 0.95)})
    correr(conn, juez)
    assert grupo_de(conn, 99003)["grupo_id"] != grupo_de(conn, 99001)["grupo_id"]
    assert grupo_de(conn, 99004)["grupo_id"] == grupo_de(conn, 99002)["grupo_id"]  # 454 ≈ 453.6, marca normalizada
    assert [e["producto_id"] for e in juez.entradas[0]] == [99004]


def test_llm_debe_confirmar_marca_variedad_y_presentacion(conn):
    producto(conn, 99001, "walmart", "Pasta dental Colgate Total encías 150 ml", marca="Colgate", medida=(150, "ml"))
    correr(conn, JuezFalso())
    producto(conn, 99002, "latorre", "Pasta dental Colgate Total limpieza interdental 150 ml", marca="Colgate",
             medida=(150, "ml"))
    correr(conn, JuezFalso({99002: ("candidato", 0.95, True, False, True)}))  # otra variedad
    assert grupo_de(conn, 99002)["grupo_id"] != grupo_de(conn, 99001)["grupo_id"]


@pytest.mark.parametrize(
    ("nombre", "esperado"),
    [
        ("Leche Dos Pinos Entera Pinito 6 Pack - 1 L c/u", 6),
        ("Atún La Sirena en trocitos vegetal 3 pack - 142 g", 3),
        ("Galleta Gamesa Mamut Pack 8 Unidades", 8),
        ("Cerveza Gallo Six Pack lata", 6),
        ("Agua Pura Salvavidas 6 x 600 ml", 6),
        ("Leche UHT Entera Dos Pinos", 1),
        ("Jabón Olimpo Líquido Antibacterial Doypack- 2000ml", 1),  # doypack es una bolsa
        ("Frijoles Volteados La Chula Doy Pack 800 g", 1),  # el 800 es la medida
        ("Papel Higiénico Charmin Ultra Strong - 12 Uds", 1),  # contenido de un artículo
        ("Pañales Huggies Etapa 2/M - 56 Unidades", 1),
    ],
)
def test_unidades_paquete(nombre, esperado):
    assert emparejar.unidades_paquete(nombre) == esperado


@pytest.mark.parametrize(
    ("nombre", "esperado"),
    [
        ("Shampoo y Acondicionador Herbal Essences Argan Oil", True),
        ("Kit dental Equate Avengers crema y cepillo", True),
        ("Duo Pack Shampoo 370 ml + Acondicionador 190 ml", True),
        ("Kit Kat Chocolate Dark", False),
        ("Acondicionador Argán Oil Of Morocco Herbal Essences", False),
    ],
)
def test_es_combo(nombre, esperado):
    assert emparejar.es_combo(nombre) is esperado


def test_paquete_no_es_candidato_de_la_unidad(conn):
    producto(conn, 99001, "latorre", "Leche UHT Entera Dos Pinos", marca="Dos Pinos")
    correr(conn, JuezFalso())
    producto(conn, 99002, "walmart", "Leche Dos Pinos Entera 6 Pack - 1 L c/u", marca="Dos Pinos")
    juez = JuezFalso({99002: ("candidato", 0.95)})
    resumen = correr(conn, juez)
    assert juez.llamadas == 0 and resumen.por_llm == 0  # el código lo descarta antes del LLM
    assert grupo_de(conn, 99002)["grupo_id"] != grupo_de(conn, 99001)["grupo_id"]


def test_revisa_uniones_llm_anteriores_y_las_corrige(conn):
    """Una unión hecha antes de la regla (paquete de 6 con una unidad) se suelta y se reprocesa."""
    producto(conn, 99001, "latorre", "Leche UHT Entera Dos Pinos", marca="Dos Pinos")
    correr(conn, JuezFalso())
    producto(conn, 99002, "walmart", "Leche Dos Pinos Entera 6 Pack - 1 L c/u", marca="Dos Pinos")
    grupo = grupo_de(conn, 99001)["grupo_id"]
    conn.execute("INSERT INTO producto_grupo (producto_id, grupo_id, confianza, metodo) VALUES (99002, %s, 0.9, 'llm')",
                 (grupo,))
    resumen = correr(conn, JuezFalso())
    assert resumen.separados == 1 and "separados=1" in resumen.linea()
    nuevo = grupo_de(conn, 99002)
    assert nuevo is not None and nuevo["grupo_id"] != grupo  # quedó en su propio grupo
    assert correr(conn, JuezFalso()).separados == 0  # idempotente
