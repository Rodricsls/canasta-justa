from app.limite import LimitePorIP


class Reloj:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_limite_por_ip_con_ventana():
    reloj = Reloj()
    limite = LimitePorIP(lambda: 2, reloj)
    assert limite.permitir("1.1.1.1") and limite.permitir("1.1.1.1")
    assert not limite.permitir("1.1.1.1")
    assert limite.permitir("2.2.2.2")  # otra IP pasa
    reloj.t = 60.0
    assert limite.permitir("1.1.1.1")  # pasó la ventana


def test_endpoint_responde_429(cliente, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_POR_MINUTO", "2")
    cuerpo = {"items": [{"grupo_id": 9001, "cantidad": 1}]}
    cabeceras = {"X-Forwarded-For": "203.0.113.7, 10.0.0.1"}
    assert cliente.post("/cotizaciones", json=cuerpo, headers=cabeceras).status_code == 200
    assert cliente.post("/cotizaciones", json=cuerpo, headers=cabeceras).status_code == 200
    r = cliente.post("/cotizaciones", json=cuerpo, headers=cabeceras)
    assert r.status_code == 429
    assert r.json() == {"detail": "Demasiadas solicitudes: intente de nuevo en un minuto."}
    otra = cliente.post("/cotizaciones", json=cuerpo, headers={"X-Forwarded-For": "198.51.100.1"})
    assert otra.status_code == 200


def test_x_forwarded_for_falseado_no_evade_el_limite(cliente, monkeypatch):
    """El cliente puede inventar los primeros valores; el proxy agrega la IP real al final."""
    monkeypatch.setenv("RATE_LIMIT_POR_MINUTO", "2")
    cuerpo = {"items": [{"grupo_id": 9001, "cantidad": 1}]}
    codigos = [
        cliente.post("/cotizaciones", json=cuerpo, headers={"X-Forwarded-For": f"10.9.9.{n}, 203.0.113.7"}).status_code
        for n in range(3)
    ]
    assert codigos == [200, 200, 429]
