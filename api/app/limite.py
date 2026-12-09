"""Límite de solicitudes por IP (ADR-010): protege el costo del LLM.

Ventana deslizante de 60 s en memoria. Con 1–2 réplicas basta para un hackathon; la IP sale
del primer valor de X-Forwarded-For (lo agrega el ingreso de Azure Container Apps).
"""

import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable

from fastapi import HTTPException, Request

from app import config

MENSAJE_429 = "Demasiadas solicitudes: intente de nuevo en un minuto."
VENTANA_SEGUNDOS = 60.0


class LimitePorIP:
    def __init__(self, maximo: Callable[[], int], reloj: Callable[[], float] = time.monotonic) -> None:
        self.maximo = maximo
        self.reloj = reloj
        self._marcas: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def permitir(self, ip: str) -> bool:
        ahora = self.reloj()
        with self._lock:
            marcas = self._marcas[ip]
            while marcas and ahora - marcas[0] >= VENTANA_SEGUNDOS:
                marcas.popleft()
            if len(marcas) >= self.maximo():
                return False
            marcas.append(ahora)
            return True

    def reiniciar(self) -> None:
        with self._lock:
            self._marcas.clear()


limite_global = LimitePorIP(config.rate_limit_por_minuto)


def ip_de(request: Request) -> str:
    """IP del cliente. El ingreso de Azure Container Apps agrega la IP real AL FINAL de
    X-Forwarded-For; los valores anteriores los escribe el cliente y se pueden falsear, así que
    se usa el último. En local (sin proxy) no hay cabecera y se usa la conexión."""
    reenviada = request.headers.get("x-forwarded-for", "")
    if reenviada:
        return reenviada.split(",")[-1].strip()
    return request.client.host if request.client else "desconocida"


def verificar_limite(request: Request) -> None:
    if not limite_global.permitir(ip_de(request)):
        raise HTTPException(status_code=429, detail=MENSAJE_429)
