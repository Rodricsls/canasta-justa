"""F01: GET /cadenas, GET /productos/buscar y GET /productos/{grupo_id}."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg import Connection

from app import catalogo
from app.db import obtener_conexion
from app.embeddings import Embedder, obtener_embedder
from app.esquemas import Cadena, Error, GrupoDetalle, GrupoResumen

router = APIRouter()

Conexion = Annotated[Connection, Depends(obtener_conexion)]


@router.get("/cadenas", response_model=list[Cadena], summary="Cadenas disponibles")
def cadenas(conn: Conexion) -> list[dict]:
    return catalogo.listar_cadenas(conn)


@router.get(
    "/productos/buscar",
    response_model=list[GrupoResumen],
    responses={422: {"model": Error}},
    summary="Busca productos por nombre (semántica + texto)",
)
def buscar(
    conn: Conexion,
    embedder: Annotated[Embedder, Depends(obtener_embedder)],
    q: Annotated[str, Query(min_length=2, max_length=100)],
    limite: Annotated[int, Query(ge=1, le=30)] = 10,
) -> list[dict]:
    texto = q.strip()
    if len(texto) < 2:
        raise HTTPException(status_code=422, detail="Solicitud inválida. q: debe tener al menos 2 caracteres")
    return catalogo.buscar(conn, texto, embedder.consulta(texto), limite)


@router.get(
    "/productos/{grupo_id}",
    response_model=GrupoDetalle,
    responses={404: {"model": Error}, 422: {"model": Error}},
    summary="Detalle de un producto (grupo) con precios por cadena e historial",
)
def detalle(conn: Conexion, grupo_id: int) -> dict:
    resultado = catalogo.detalle(conn, grupo_id)
    if resultado is None:
        raise HTTPException(status_code=404, detail=f"No existe el producto {grupo_id}")
    return resultado
