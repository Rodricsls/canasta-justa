"""Errores 422 con `detail` en texto, como pide el contrato (FastAPI lo devuelve como lista).

Ejemplo: "Solicitud inválida. q: debe tener al menos 2 caracteres".
"""

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def _mensaje(error: dict) -> str:
    tipo = error.get("type", "")
    ctx = error.get("ctx") or {}
    if tipo == "string_too_short":
        return f"debe tener al menos {ctx.get('min_length')} caracteres"
    if tipo == "string_too_long":
        return f"debe tener como máximo {ctx.get('max_length')} caracteres"
    if tipo == "missing":
        return "es obligatorio"
    if tipo == "int_parsing":
        return "debe ser un número entero"
    if tipo == "greater_than_equal":
        return f"debe ser como mínimo {ctx.get('ge')}"
    if tipo == "less_than_equal":
        return f"debe ser como máximo {ctx.get('le')}"
    if tipo == "value_error":
        return str(ctx.get("error") or error.get("msg", "valor inválido")).removeprefix("Value error, ")
    if tipo == "too_long":
        return f"admite como máximo {ctx.get('max_length')} elementos"
    return error.get("msg", "valor inválido")


def describir(errores: list[dict]) -> str:
    partes = []
    for error in errores:
        loc = [str(p) for p in error.get("loc", ()) if p not in ("body", "query", "path")]
        campo = loc[-1] if loc else "solicitud"
        partes.append(f"{campo}: {_mensaje(error)}")
    return "Solicitud inválida. " + "; ".join(partes)


async def manejar_validacion(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": describir(exc.errors())})
