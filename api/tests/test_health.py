from fastapi.testclient import TestClient

from app.main import app


def test_health_responde_con_el_esquema_del_contrato(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    cuerpo = TestClient(app).get("/health").json()
    assert cuerpo["estado"] in {"ok", "degradado"}
    assert set(cuerpo["dependencias"]) >= {"base_datos", "llm"}


def test_comandos_conocidos():
    from app.comandos import main

    assert main(["emparejar"]) == 0
    assert main(["desconocido"]) == 2


def test_migrar_sin_base_de_datos_falla_con_mensaje(monkeypatch):
    from app.comandos import main

    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert main(["migrar"]) == 1
