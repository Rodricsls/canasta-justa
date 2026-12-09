"""F06: POST /imagen/identificar (la foto vive solo en memoria durante la solicitud)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from psycopg import Connection

from app import foto as identificacion
from app.cotizacion import SolicitudInvalida
from app.db import obtener_conexion
from app.embeddings import Embedder, obtener_embedder
from app.esquemas import Error, ResultadoImagen
from app.ia import MENSAJE_503, IANoDisponible, Vision, obtener_interprete
from app.limite import verificar_limite

router = APIRouter()


@router.post(
    "/imagen/identificar",
    response_model=ResultadoImagen,
    responses={422: {"model": Error}, 429: {"model": Error}, 503: {"model": Error}},
    dependencies=[Depends(verificar_limite)],
    summary="Identifica un producto por foto (top 3)",
)
def identificar(
    foto: UploadFile,
    conn: Annotated[Connection, Depends(obtener_conexion)],
    embedder: Annotated[Embedder, Depends(obtener_embedder)],
    vision: Annotated[Vision, Depends(obtener_interprete)],
) -> dict:
    datos = foto.file.read(identificacion.MAX_BYTES + 1)  # nunca más de 5 MB + 1 byte en memoria
    try:
        mime = identificacion.validar_imagen(datos)
        return identificacion.identificar(conn, embedder, vision, datos, mime)
    except SolicitudInvalida as error:
        raise HTTPException(status_code=422, detail=f"Solicitud inválida. {error}") from error
    except IANoDisponible as error:
        raise HTTPException(status_code=503, detail=MENSAJE_503) from error
