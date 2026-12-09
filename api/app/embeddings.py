"""Embeddings locales con multilingual-e5-small (ADR-005), 384 dimensiones.

e5 exige prefijos: "query: " para lo que escribe el usuario y "passage: " para los nombres de
productos. F04 debe usar `pasajes()` al calcular grupos.embedding para que ambos lados coincidan.

El modelo viene dentro de la imagen de la api. Si no carga (p. ej. en CI, donde no se instala
PyTorch), `consulta()` devuelve None y la búsqueda sigue solo con texto: nunca da 500.
"""

import logging
import threading
from typing import Protocol

from app import config

log = logging.getLogger(__name__)


class Embedder(Protocol):
    def consulta(self, texto: str) -> list[float] | None: ...

    def pasajes(self, textos: list[str]) -> list[list[float]]: ...


class EmbedderE5:
    def __init__(self, modelo: str) -> None:
        self.modelo = modelo
        self._st = None
        self._fallo = False
        self._lock = threading.Lock()

    def _cargar(self):
        if self._st is not None or self._fallo:
            return self._st
        with self._lock:
            if self._st is None and not self._fallo:
                try:
                    from sentence_transformers import SentenceTransformer

                    self._st = SentenceTransformer(self.modelo, device="cpu")
                    log.info("Modelo de embeddings cargado: %s", self.modelo)
                except Exception:  # cualquier falla deja la búsqueda solo con texto
                    self._fallo = True
                    log.warning("No se pudo cargar %s: búsqueda solo por texto", self.modelo, exc_info=True)
        return self._st

    def precargar(self) -> None:
        self._cargar()

    def consulta(self, texto: str) -> list[float] | None:
        st = self._cargar()
        if st is None:
            return None
        return st.encode("query: " + texto, normalize_embeddings=True).tolist()

    def pasajes(self, textos: list[str]) -> list[list[float]]:
        st = self._cargar()
        if st is None:
            raise RuntimeError(f"Modelo de embeddings no disponible: {self.modelo}")
        return st.encode(["passage: " + t for t in textos], normalize_embeddings=True).tolist()


_embedder: EmbedderE5 | None = None


def embedder_global() -> EmbedderE5:
    global _embedder
    if _embedder is None:
        _embedder = EmbedderE5(config.embeddings_model())
    return _embedder


def obtener_embedder() -> Embedder:
    """Dependencia de FastAPI (las pruebas la reemplazan por un embedder falso)."""
    return embedder_global()


def como_vector(valores: list[float] | None) -> str | None:
    """Formato de texto de pgvector ('[0.1,0.2,...]') para usar con ::vector sin paquete extra."""
    if valores is None:
        return None
    return "[" + ",".join(f"{v:.6f}" for v in valores) + "]"
