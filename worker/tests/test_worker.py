from worker.__main__ import cadenas_activas


def test_cadenas_activas(monkeypatch):
    monkeypatch.setenv("CADENAS_ACTIVAS", "walmart, latorre,")
    assert cadenas_activas() == ["walmart", "latorre"]
