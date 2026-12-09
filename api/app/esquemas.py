"""Modelos de respuesta, idénticos a contratos/openapi.yaml (components/schemas)."""

from datetime import date
from typing import Literal

from pydantic import BaseModel


class Error(BaseModel):
    detail: str


class Salud(BaseModel):
    estado: Literal["ok", "degradado"]
    motivo: str | None = None
    dependencias: dict[str, bool]


class Cadena(BaseModel):
    id: str
    nombre: str
    grupo_empresarial: str


class PrecioCadena(BaseModel):
    cadena_id: str
    producto_id: int
    nombre_en_cadena: str
    precio: float | None
    precio_regular: float | None = None
    precio_unitario: float | None = None
    unidad_referencia: str | None = None
    disponible: bool
    url: str | None = None
    fecha: date


class GrupoResumen(BaseModel):
    grupo_id: int
    nombre: str
    marca: str | None = None
    categoria: Literal["abarrotes", "limpieza", "cuidado_personal"]
    presentacion: str | None = None
    imagen_url: str | None = None
    precios: list[PrecioCadena]


class PrecioHistorial(BaseModel):
    cadena_id: str
    fecha: date
    precio: float
    precio_regular: float | None = None


class GrupoDetalle(GrupoResumen):
    historial: list[PrecioHistorial]
