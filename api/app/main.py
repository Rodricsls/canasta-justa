"""API de Canasta Justa. Contrato: contratos/openapi.yaml.

F01: /health, /cadenas, /productos/buscar, /productos/{grupo_id}.
F02: POST /cotizaciones.
F03: /canastas/... y POST /reportes.
F06: POST /imagen/identificar.
"""

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app import config, db
from app.embeddings import embedder_global
from app.errores import manejar_validacion
from app.rutas import canastas, catalogo, cotizaciones, imagen, salud

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.abrir_pool()
    # Precarga el modelo de embeddings en segundo plano: /health responde desde el inicio
    # y la primera búsqueda no espera la carga.
    threading.Thread(target=embedder_global().precargar, daemon=True).start()
    yield
    db.cerrar_pool()


app = FastAPI(
    title="Canasta Justa API",
    version="1.1.0",
    description="Contrato: contratos/openapi.yaml. Montos en quetzales; la IA interpreta, el código calcula.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins(),
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(RequestValidationError, manejar_validacion)

app.include_router(salud.router)
app.include_router(catalogo.router)
app.include_router(cotizaciones.router)
app.include_router(canastas.router)
app.include_router(imagen.router)
