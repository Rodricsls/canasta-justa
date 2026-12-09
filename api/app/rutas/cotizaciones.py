"""F02: POST /cotizaciones (lista en lenguaje natural o items ya identificados)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from psycopg import Connection

from app import config, cotizacion
from app.db import obtener_conexion
from app.embeddings import Embedder, obtener_embedder
from app.esquemas import Cotizacion, Error, SolicitudCotizacion
from app.ia import MENSAJE_503, IANoDisponible, Interprete, obtener_interprete
from app.limite import verificar_limite

router = APIRouter()


def _invalida(mensaje: str) -> HTTPException:
    return HTTPException(status_code=422, detail=f"Solicitud inválida. {mensaje}")


@router.post(
    "/cotizaciones",
    response_model=Cotizacion,
    responses={422: {"model": Error}, 429: {"model": Error}, 503: {"model": Error}},
    dependencies=[Depends(verificar_limite)],
    summary="Cotiza una lista en lenguaje natural o una lista de productos (sin guardar)",
)
def cotizar(
    solicitud: SolicitudCotizacion,
    conn: Annotated[Connection, Depends(obtener_conexion)],
    embedder: Annotated[Embedder, Depends(obtener_embedder)],
    interprete: Annotated[Interprete, Depends(obtener_interprete)],
) -> dict:
    if solicitud.modelo is not None and not config.evaluacion_habilitada():
        raise _invalida("modelo: solo disponible con EVALUACION_HABILITADA=true")
    try:
        cadenas = cotizacion.validar_cadenas(conn, solicitud.excluir_cadenas)
        if solicitud.items is not None:
            resultado = cotizacion.cotizar_items(conn, [i.model_dump() for i in solicitud.items], cadenas)
            resultado["modelo"] = None
            uso = None
        else:
            modelo = solicitud.modelo or config.openrouter_model()
            resultado, uso = cotizacion.cotizar_lista(conn, embedder, interprete, solicitud.lista, cadenas, modelo)
            resultado["modelo"] = modelo
    except cotizacion.SolicitudInvalida as error:
        raise _invalida(str(error)) from error
    except IANoDisponible as error:
        raise HTTPException(status_code=503, detail=MENSAJE_503) from error
    resultado["uso"] = uso.como_dict() if (uso is not None and config.evaluacion_habilitada()) else None
    return resultado
