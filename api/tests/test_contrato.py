"""Las respuestas validan contra contratos/openapi.yaml (JSON Schema 2020-12 de OpenAPI 3.1)."""

from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator, FormatChecker

CONTRATO = Path(__file__).resolve().parents[2] / "contratos" / "openapi.yaml"


@pytest.fixture(scope="module")
def componentes() -> dict:
    return yaml.safe_load(CONTRATO.read_text(encoding="utf-8"))["components"]


def validar(componentes: dict, instancia, esquema: str, lista: bool = False) -> None:
    ref = {"$ref": f"#/components/schemas/{esquema}"}
    schema = {"type": "array", "items": ref} if lista else ref
    Draft202012Validator({**schema, "components": componentes}, format_checker=FormatChecker()).validate(instancia)


def test_cadenas(cliente, componentes):
    validar(componentes, cliente.get("/cadenas").json(), "Cadena", lista=True)


def test_buscar(cliente, componentes):
    cuerpo = cliente.get("/productos/buscar", params={"q": "leche"}).json()
    assert cuerpo
    validar(componentes, cuerpo, "GrupoResumen", lista=True)


def test_detalle(cliente, componentes):
    validar(componentes, cliente.get("/productos/9004").json(), "GrupoDetalle")


def test_errores(cliente, componentes):
    validar(componentes, cliente.get("/productos/buscar", params={"q": "a"}).json(), "Error")
    validar(componentes, cliente.get("/productos/999999").json(), "Error")


def test_health(componentes, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app

    monkeypatch.delenv("MLFLOW_TRACKING_URI", raising=False)
    validar(componentes, TestClient(app).get("/health").json(), "Salud")
