"""InterpreteOpenRouter con un cliente falso: reintento, 503, uso y salida estructurada."""

from types import SimpleNamespace

import pytest
from openai import APITimeoutError

from app.ia import Elecciones, Extraccion, IANoDisponible, InterpreteOpenRouter, ItemExtraido


class Completions:
    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.llamadas: list[dict] = []

    def parse(self, **kwargs):
        self.llamadas.append(kwargs)
        respuesta = self.respuestas.pop(0)
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta


def cliente_falso(*respuestas):
    completions = Completions(respuestas)
    return SimpleNamespace(chat=SimpleNamespace(completions=completions)), completions


def respuesta(parsed, prompt=10, completion=5, cost=0.00012):
    usage = SimpleNamespace(prompt_tokens=prompt, completion_tokens=completion, cost=cost)
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(parsed=parsed))], usage=usage)


EXTRACCION = Extraccion(items=[ItemExtraido(texto="leche", producto="leche", marca=None, cantidad=1,
                                            medida_valor=None, medida_unidad=None)])


def timeout():
    import httpx2 as httpx

    return APITimeoutError(request=httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions"))


def test_extrae_con_salida_estructurada_y_uso():
    cliente, completions = cliente_falso(respuesta(EXTRACCION))
    resultado, uso = InterpreteOpenRouter(cliente).extraer("leche", "google/gemini-2.5-flash-lite")
    assert resultado == EXTRACCION
    assert (uso.tokens_entrada, uso.tokens_salida, uso.costo_usd) == (10, 5, 0.00012)
    llamada = completions.llamadas[0]
    assert llamada["response_format"] is Extraccion
    assert llamada["temperature"] == 0
    assert llamada["extra_body"]["provider"] == {"require_parameters": True}
    assert llamada["messages"][1] == {"role": "user", "content": "leche"}  # la lista va aparte del sistema


def test_reintenta_una_vez():
    cliente, completions = cliente_falso(timeout(), respuesta(EXTRACCION))
    resultado, _ = InterpreteOpenRouter(cliente).extraer("leche", "m")
    assert resultado == EXTRACCION and len(completions.llamadas) == 2


def test_dos_fallas_es_ia_no_disponible():
    cliente, completions = cliente_falso(timeout(), timeout())
    with pytest.raises(IANoDisponible):
        InterpreteOpenRouter(cliente).extraer("leche", "m")
    assert len(completions.llamadas) == 2


def test_salida_vacia_cuenta_como_falla():
    cliente, _ = cliente_falso(respuesta(None), respuesta(None))
    with pytest.raises(IANoDisponible):
        InterpreteOpenRouter(cliente).elegir([{"indice": 0}], "m")


def test_sin_clave_no_llama(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(IANoDisponible):
        InterpreteOpenRouter().extraer("leche", "m")


def test_elegir_envia_json_y_suma_uso_sin_costo():
    cliente, completions = cliente_falso(respuesta(Elecciones(items=[]), cost=None))
    _, uso = InterpreteOpenRouter(cliente).elegir([{"indice": 0, "producto": "pan"}], "m")
    assert uso.costo_usd == 0.0
    assert completions.llamadas[0]["messages"][1]["content"] == '[{"indice": 0, "producto": "pan"}]'
