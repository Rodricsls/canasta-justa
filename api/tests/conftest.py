import os
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.rows import dict_row

from app.db import obtener_conexion
from app.embeddings import obtener_embedder
from app.main import app

DATOS = Path(__file__).parent / "datos_prueba.sql"


class EmbedderFalso:
    """Sin modelo: la búsqueda usa solo texto (como en CI)."""

    def consulta(self, texto: str) -> list[float] | None:
        return None

    def pasajes(self, textos: list[str]) -> list[list[float]]:
        raise RuntimeError("sin modelo en pruebas")


@pytest.fixture
def conn():
    url = os.environ.get("DATABASE_URL")
    if not url:
        pytest.skip("Sin DATABASE_URL: levanta postgres con docker compose (ver guía de F01)")
    conexion = psycopg.connect(url, row_factory=dict_row)
    try:
        conexion.execute(DATOS.read_text(encoding="utf-8"))
        yield conexion
    finally:
        conexion.rollback()  # nada de lo cargado queda en la base
        conexion.close()


@pytest.fixture
def embedder():
    return EmbedderFalso()


@pytest.fixture
def cliente(conn, embedder):
    app.dependency_overrides[obtener_conexion] = lambda: conn
    app.dependency_overrides[obtener_embedder] = lambda: embedder
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
