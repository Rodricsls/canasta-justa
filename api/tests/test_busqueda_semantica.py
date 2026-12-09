"""Búsqueda con el modelo real de embeddings. Opcional: solo con RUN_MODEL_TESTS=1.

Requiere `pip install -r requirements-ia.txt` (PyTorch CPU + sentence-transformers) y baja
el modelo la primera vez. No corre en CI.
"""

import os

import pytest

from app.embeddings import EmbedderE5, como_vector

pytestmark = pytest.mark.skipif(os.environ.get("RUN_MODEL_TESTS") != "1", reason="RUN_MODEL_TESTS=1 para correrla")


@pytest.fixture(scope="module")
def modelo():
    from app import config

    return EmbedderE5(config.embeddings_model())


@pytest.fixture
def embedder(modelo):  # reemplaza al embedder falso del conftest
    return modelo


@pytest.fixture
def cliente_semantico(conn, modelo, cliente):
    grupos = conn.execute("SELECT id, nombre FROM grupos WHERE id BETWEEN 9001 AND 9004 ORDER BY id").fetchall()
    vectores = modelo.pasajes([g["nombre"] for g in grupos])
    for grupo, vector in zip(grupos, vectores, strict=True):
        conn.execute("UPDATE grupos SET embedding = %s::vector WHERE id = %s", (como_vector(vector), grupo["id"]))
    return cliente


def _ids(cliente, q):
    return [g["grupo_id"] for g in cliente.get("/productos/buscar", params={"q": q}).json()]


def test_papel_de_bano(cliente_semantico):
    assert 9002 in _ids(cliente_semantico, "papel de baño")[:3]


def test_aceite_para_cocinar(cliente_semantico):
    assert _ids(cliente_semantico, "aceite para cocinar")[0] == 9004


def test_sinonimo_sin_letras_en_comun(cliente_semantico):
    # "papel sanitario" no comparte "higiénico"; el embedding debe acercarlo igual
    assert 9002 in _ids(cliente_semantico, "papel sanitario")[:2]
