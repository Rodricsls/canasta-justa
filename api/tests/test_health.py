from fastapi.testclient import TestClient

from app.main import app


def test_health_responde_con_el_esquema_del_contrato(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("MLFLOW_TRACKING_URI", raising=False)
    respuesta = TestClient(app).get("/health")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "degradado"
    assert set(cuerpo["dependencias"]) == {"base_datos", "llm"}  # sin MLflow configurado no aparece
    assert "base_datos" in cuerpo["motivo"]


def test_health_ok_sin_motivo(monkeypatch):
    monkeypatch.setattr("app.rutas.salud._base_datos_ok", lambda: True)
    monkeypatch.setenv("OPENROUTER_API_KEY", "clave-de-prueba")
    monkeypatch.delenv("MLFLOW_TRACKING_URI", raising=False)
    cuerpo = TestClient(app).get("/health").json()
    assert cuerpo == {"estado": "ok", "dependencias": {"base_datos": True, "llm": True}}


def test_health_mlflow_caido_degrada(monkeypatch):
    monkeypatch.setattr("app.rutas.salud._base_datos_ok", lambda: True)
    monkeypatch.setenv("OPENROUTER_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:9")
    respuesta = TestClient(app).get("/health")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["dependencias"]["mlflow"] is False
    assert cuerpo["estado"] == "degradado"
    assert "mlflow" in cuerpo["motivo"]


def test_comandos_conocidos(monkeypatch):
    from app.comandos import main

    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert main(["emparejar"]) == 1  # existe y pide la base (no toca nada)
    assert main(["recotizar"]) == 1
    assert main(["desconocido"]) == 2


def test_migrar_sin_base_de_datos_falla_con_mensaje(monkeypatch):
    from app.comandos import main

    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert main(["migrar"]) == 1
