"""F06: identificación por foto con un modelo falso (sin red)."""

from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator, FormatChecker

from app.ia import CandidatoFoto, CandidatosFoto, Descripcion, IANoDisponible, Uso, obtener_interprete
from app.main import app

CONTRATO = Path(__file__).resolve().parents[2] / "contratos" / "openapi.yaml"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64


class VisionFalsa:
    def __init__(self, descripcion, elegidos=(), falla=False):
        self.descripcion = descripcion
        self.elegidos = elegidos
        self.falla = falla
        self.llamadas = []

    def describir(self, imagen, mime, modelo):
        self.llamadas.append(("describir", mime))
        if self.falla:
            raise IANoDisponible("caído")
        return self.descripcion, Uso()

    def elegir_foto(self, entrada, modelo):
        self.llamadas.append(("elegir", entrada))
        assert all("precio" not in c for c in entrada["candidatos"])  # el modelo no ve precios
        return CandidatosFoto(items=[CandidatoFoto(grupo_id=g, confianza=c) for g, c in self.elegidos]), Uso()


ACEITE = Descripcion(es_producto=True, descripcion="Botella de aceite de girasol Dorado, 750 ml",
                     nombre="Aceite de girasol", marca="Dorado", presentacion="750 ml",
                     consulta="aceite girasol Dorado 750 ml")


@pytest.fixture
def con_vision(cliente):
    def usar(vision):
        app.dependency_overrides[obtener_interprete] = lambda: vision
        return vision
    return usar


def subir(cliente, datos, nombre="foto.png", tipo="image/png"):
    return cliente.post("/imagen/identificar", files={"foto": (nombre, datos, tipo)})


def validar(instancia):
    componentes = yaml.safe_load(CONTRATO.read_text(encoding="utf-8"))["components"]
    esquema = {"$ref": "#/components/schemas/ResultadoImagen", "components": componentes}
    Draft202012Validator(esquema, format_checker=FormatChecker()).validate(instancia)


def test_reconoce_producto(cliente, con_vision):
    vision = con_vision(VisionFalsa(ACEITE, [(9004, 0.92), (999999, 0.99), (9001, 0.3)]))
    r = subir(cliente, PNG)
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    validar(cuerpo)
    assert cuerpo["descripcion"] == ACEITE.descripcion
    assert [(c["grupo_id"], c["confianza"]) for c in cuerpo["candidatos"]] == [(9004, 0.92)]  # ajeno y baja fuera
    assert {p["cadena_id"] for p in cuerpo["candidatos"][0]["precios"]} == {"walmart", "latorre"}
    assert vision.llamadas[0] == ("describir", "image/png")
    assert any(c["grupo_id"] == 9004 for c in vision.llamadas[1][1]["candidatos"])


def test_jpeg_y_maximo_tres_ordenados(cliente, con_vision):
    arroz = Descripcion(es_producto=True, descripcion="Bolsa de arroz", consulta="arroz")
    con_vision(VisionFalsa(arroz, [(9006, 0.6), (9007, 0.8)]))
    r = subir(cliente, JPEG, "foto.jpg", "image/jpeg")
    assert [c["grupo_id"] for c in r.json()["candidatos"]] == [9007, 9006]


def test_no_es_producto(cliente, con_vision):
    taza = Descripcion(es_producto=False, descripcion="Una taza de café sobre una mesa")
    vision = con_vision(VisionFalsa(taza))
    r = subir(cliente, PNG).json()
    assert r == {"descripcion": "Una taza de café sobre una mesa", "candidatos": []}
    assert [n for n, _ in vision.llamadas] == ["describir"]  # sin paso 2


def test_ningun_candidato_coincide(cliente, con_vision):
    con_vision(VisionFalsa(ACEITE, []))
    r = subir(cliente, PNG).json()
    validar(r)
    assert r["candidatos"] == [] and r["descripcion"] == ACEITE.descripcion


@pytest.mark.parametrize(
    ("datos", "tipo", "fragmento"),
    [
        (b"GIF89a" + b"\x00" * 10, "image/gif", "JPEG o PNG"),
        (b"no soy una imagen", "image/png", "JPEG o PNG"),  # el Content-Type no basta
        (b"", "image/png", "vacío"),
        (PNG + b"\x00" * (5 * 1024 * 1024), "image/png", "máximo 5 MB"),
    ],
    ids=["gif", "texto-con-tipo-png", "vacio", "mas-de-5mb"],
)
def test_formato_o_tamano_invalido(cliente, con_vision, datos, tipo, fragmento):
    vision = con_vision(VisionFalsa(ACEITE))
    r = subir(cliente, datos, tipo=tipo)
    assert r.status_code == 422 and fragmento in r.json()["detail"]
    assert vision.llamadas == []


def test_sin_archivo_422(cliente):
    assert cliente.post("/imagen/identificar").status_code == 422


def test_modelo_caido_503(cliente, con_vision):
    con_vision(VisionFalsa(ACEITE, falla=True))
    r = subir(cliente, PNG)
    assert r.status_code == 503 and "no está disponible" in r.json()["detail"]
