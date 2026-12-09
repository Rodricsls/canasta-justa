"""F03: canastas guardadas (enlace privado = UUID) y POST /reportes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from psycopg import Connection

from app import canastas
from app.cotizacion import SolicitudInvalida
from app.db import obtener_conexion
from app.esquemas import (
    Aviso,
    CambioCantidad,
    CambioLeido,
    Canasta,
    CanastaCambios,
    CanastaNueva,
    Cotizacion,
    Error,
    ItemEntrada,
    PuntoHistorial,
    ReporteNuevo,
)

router = APIRouter()

Conexion = Annotated[Connection, Depends(obtener_conexion)]
NO_EXISTE = {404: {"model": Error}}
INVALIDA = {422: {"model": Error}}


def _ejecutar(funcion, *args):
    """Traduce los errores de dominio a 404 y 422 con `detail` en texto."""
    try:
        return funcion(*args)
    except canastas.NoEncontrado as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except SolicitudInvalida as error:
        raise HTTPException(status_code=422, detail=f"Solicitud inválida. {error}") from error


@router.post("/canastas", status_code=201, response_model=Canasta, responses=INVALIDA,
             summary="Crea una canasta guardada (devuelve su id = enlace privado)")
def crear(cuerpo: CanastaNueva, conn: Conexion) -> dict:
    items = [i.model_dump() for i in cuerpo.items]
    return _ejecutar(canastas.crear, conn, cuerpo.nombre, items, cuerpo.excluir_cadenas)


@router.get("/canastas/{canasta_id}", response_model=Canasta, responses=NO_EXISTE, summary="Obtiene una canasta")
def obtener(canasta_id: UUID, conn: Conexion) -> dict:
    return _ejecutar(canastas.obtener, conn, canasta_id)


@router.patch("/canastas/{canasta_id}", response_model=Canasta, responses={**NO_EXISTE, **INVALIDA},
              summary="Cambia nombre o cadenas excluidas")
def cambiar(canasta_id: UUID, cuerpo: CanastaCambios, conn: Conexion) -> dict:
    return _ejecutar(canastas.cambiar, conn, canasta_id, cuerpo.model_dump(exclude_unset=True))


@router.delete("/canastas/{canasta_id}", status_code=204, responses=NO_EXISTE, summary="Borra la canasta")
def borrar(canasta_id: UUID, conn: Conexion) -> Response:
    _ejecutar(canastas.borrar, conn, canasta_id)
    return Response(status_code=204)


@router.post("/canastas/{canasta_id}/items", response_model=Canasta, responses={**NO_EXISTE, **INVALIDA},
             summary="Agrega un producto (si ya está, suma la cantidad)")
def agregar_item(canasta_id: UUID, cuerpo: ItemEntrada, conn: Conexion) -> dict:
    return _ejecutar(canastas.agregar_item, conn, canasta_id, cuerpo.grupo_id, cuerpo.cantidad)


@router.patch("/canastas/{canasta_id}/items/{item_id}", response_model=Canasta, responses=NO_EXISTE,
              summary="Cambia la cantidad de un producto")
def cambiar_item(canasta_id: UUID, item_id: int, cuerpo: CambioCantidad, conn: Conexion) -> dict:
    return _ejecutar(canastas.cambiar_item, conn, canasta_id, item_id, cuerpo.cantidad)


@router.delete("/canastas/{canasta_id}/items/{item_id}", response_model=Canasta, responses=NO_EXISTE,
               summary="Quita un producto")
def quitar_item(canasta_id: UUID, item_id: int, conn: Conexion) -> dict:
    return _ejecutar(canastas.quitar_item, conn, canasta_id, item_id)


@router.get("/canastas/{canasta_id}/cotizacion", response_model=Cotizacion, responses={**NO_EXISTE, **INVALIDA},
            summary="Cotiza la canasta con los precios más recientes")
def cotizar(canasta_id: UUID, conn: Conexion) -> dict:
    return _ejecutar(canastas.cotizar, conn, canasta_id)


@router.get("/canastas/{canasta_id}/historial", response_model=list[PuntoHistorial], responses=NO_EXISTE,
            summary="Cotizaciones diarias guardadas de la canasta (más reciente primero)")
def historial(canasta_id: UUID, conn: Conexion) -> list[dict]:
    return _ejecutar(canastas.historial, conn, canasta_id)


@router.get("/canastas/{canasta_id}/avisos", response_model=list[Aviso], responses=NO_EXISTE,
            summary="Avisos de la recotización diaria (más reciente primero)")
def avisos(canasta_id: UUID, conn: Conexion) -> list[dict]:
    return _ejecutar(canastas.avisos, conn, canasta_id)


@router.patch("/canastas/{canasta_id}/avisos/{aviso_id}", response_model=Aviso, responses=NO_EXISTE,
              summary="Marca un aviso como leído o no leído")
def marcar_aviso(canasta_id: UUID, aviso_id: int, cuerpo: CambioLeido, conn: Conexion) -> dict:
    return _ejecutar(canastas.marcar_aviso, conn, canasta_id, aviso_id, cuerpo.leido)


@router.post("/reportes", status_code=201, responses=INVALIDA,
             summary="Reporta un precio o emparejamiento incorrecto (opcional)")
def reportar(cuerpo: ReporteNuevo, conn: Conexion) -> dict:
    _ejecutar(canastas.reportar, conn, cuerpo.tipo, cuerpo.grupo_id, cuerpo.cadena_id, cuerpo.comentario)
    return {}
