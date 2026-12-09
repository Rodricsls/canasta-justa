"""Modelos de respuesta, idénticos a contratos/openapi.yaml (components/schemas)."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator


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


# --- F02: cotización -------------------------------------------------------------------------


class ItemEntrada(BaseModel):
    grupo_id: int
    cantidad: int = Field(ge=1, le=99)


class SolicitudCotizacion(BaseModel):
    lista: str | None = Field(None, min_length=2, max_length=1000, description="Lista en lenguaje natural")
    items: list[ItemEntrada] | None = Field(None, max_length=50)
    excluir_cadenas: list[str] = Field(default_factory=list)
    modelo: str | None = Field(None, description="Solo si EVALUACION_HABILITADA=true (evaluación local)")

    @model_validator(mode="after")
    def _lista_o_items(self) -> "SolicitudCotizacion":
        if self.lista is not None and self.items is not None:
            raise ValueError("envía lista o items, no ambos")
        if self.lista is None and not self.items:
            raise ValueError("envía lista o items")
        return self


class PrecioItemCadena(BaseModel):
    cadena_id: str
    disponible: bool
    producto_id: int | None = None
    nombre_en_cadena: str | None = None
    precio: float | None = None
    subtotal: float | None = None


class ItemCotizado(BaseModel):
    indice: int
    texto: str
    estado: Literal["resuelto", "ambiguo", "no_encontrado"]
    cantidad: int
    grupo_id: int | None = None
    nombre: str | None = None
    equivalente: bool = False
    presentacion_por_confirmar: str | None = None
    opciones: list[GrupoResumen] = Field(default_factory=list)
    por_cadena: list[PrecioItemCadena] = Field(default_factory=list)


class TotalCadena(BaseModel):
    cadena_id: str
    total_comparable: float
    total_disponible: float
    faltantes: list[int]


class TiendaUnica(BaseModel):
    cadena_id: str
    total_comparable: float
    ahorro_vs_mas_cara: float
    ahorro_pct: float


class Asignacion(BaseModel):
    indice: int
    cadena_id: str


class Combinacion(BaseModel):
    total: float
    ahorro_adicional: float
    asignacion: list[Asignacion]


class Pendientes(BaseModel):
    ambiguos: list[int]
    no_encontrados: list[int]


class UsoIA(BaseModel):
    tokens_entrada: int
    tokens_salida: int
    costo_usd: float
    segundos_ia: float


class Cotizacion(BaseModel):
    fecha_precios: date
    modelo: str | None = None
    uso: UsoIA | None = None
    items: list[ItemCotizado]
    por_cadena: list[TotalCadena]
    tienda_unica: TiendaUnica
    combinacion: Combinacion
    pendientes: Pendientes
