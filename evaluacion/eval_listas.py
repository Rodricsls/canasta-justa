"""F08 · Evalúa las listas etiquetadas contra la api local, una corrida de MLflow por modelo.

    python eval_listas.py                  # los 3 modelos de modelos.txt
    python eval_listas.py --solo L01,L07   # pocos casos, para probar
    python eval_listas.py --modelos google/gemini-2.5-flash-lite

Variables: API_URL (http://localhost:8000), MLFLOW_TRACKING_URI (http://localhost:5000) y
DATABASE_URL (Postgres local, solo lectura). Necesita EVALUACION_HABILITADA=true en la api.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import time
from datetime import datetime, timezone

import httpx
import mlflow

import scorers as sc
from comun import RAIZ, conectar, consultas_bd, leer_jsonl, leer_modelos

API_URL = os.environ.get("API_URL", "http://localhost:8000").rstrip("/")
# MLflow llama a predict_fn una vez de prueba antes de evaluar: sería una cotización (y un costo) de más.
os.environ.setdefault("MLFLOW_GENAI_EVAL_SKIP_TRACE_VALIDATION", "True")
RESULTADOS = RAIZ / "resultados"


def crear_predict_fn(modelo: str, registro: dict):
    cliente = httpx.Client(timeout=60)

    def predict_fn(lista: str) -> dict:
        for intento in range(2):
            inicio = time.perf_counter()
            try:
                r = cliente.post(f"{API_URL}/cotizaciones", json={"lista": lista, "modelo": modelo})
            except httpx.HTTPError as e:
                salida = {"respuesta": None, "latencia_s": time.perf_counter() - inicio, "error": type(e).__name__}
                break
            latencia = time.perf_counter() - inicio
            if r.status_code == 429 and intento == 0:
                time.sleep(10)
                continue
            if r.status_code == 200:
                salida = {"respuesta": r.json(), "latencia_s": round(latencia, 3), "error": None}
            else:
                salida = {"respuesta": None, "latencia_s": round(latencia, 3), "error": f"HTTP {r.status_code}"}
            break
        registro[lista] = salida
        return salida

    return predict_fn


def percentil(valores: list[float], p: float) -> float | None:
    if not valores:
        return None
    ordenados = sorted(valores)
    k = (len(ordenados) - 1) * p
    i, j = int(k), min(int(k) + 1, len(ordenados) - 1)
    return ordenados[i] + (ordenados[j] - ordenados[i]) * (k - i)


def media(valores):
    valores = [v for v in valores if v is not None]
    return statistics.fmean(valores) if valores else None


def detalle_por_caso(casos, registro, productos_del_grupo, precio_de) -> list[dict]:
    filas = []
    for c in casos:
        o = registro.get(c["lista"], {"respuesta": None, "error": "sin respuesta"})
        uso = (o.get("respuesta") or {}).get("uso") or {}
        filas.append(
            {
                "id": c["id"],
                "etiquetas": c["etiquetas"],
                "error": o.get("error"),
                "latencia_s": o.get("latencia_s"),
                "segundos_ia": uso.get("segundos_ia"),
                "costo_usd": uso.get("costo_usd"),
                "tokens_entrada": uso.get("tokens_entrada"),
                "tokens_salida": uso.get("tokens_salida"),
                "estado_correcto": sc.estado_correcto(o, c),
                "grupo_correcto": sc.grupo_correcto(o, c, productos_del_grupo),
                "ambiguos_detectados": sc.ambiguos_detectados(o, c),
                "no_encontrados_detectados": sc.no_encontrados_detectados(o, c),
                "cantidad_correcta": sc.cantidad_correcta(o, c),
                "lista_exacta": sc.lista_exacta(o, c, productos_del_grupo),
                "precios_reales": sc.precios_reales(o, precio_de),
                "items_bien": _items_bien(o, c, productos_del_grupo),
                "items_esperados": len(c["esperado"]),
                "devueltos": [
                    {k: i.get(k) for k in ("texto", "estado", "cantidad", "nombre", "equivalente", "grupo_id")}
                    for i in (o.get("respuesta") or {}).get("items", [])
                ],
            }
        )
    return filas


def _items_bien(o, c, productos_del_grupo) -> int:
    """Ítems con el estado correcto y, si es resuelto, con el grupo correcto: la métrica de calidad."""
    if o.get("error"):
        return 0
    bien = 0
    for e in c["esperado"]:
        uno = {**c, "esperado": [e]}
        estado_ok = sc.estado_correcto(o, uno) == 1
        grupo = sc.grupo_correcto(o, uno, productos_del_grupo)
        bien += estado_ok and grupo in (None, 1)
    return bien


def resumen(modelo: str, filas: list[dict]) -> dict:
    ok = [f for f in filas if not f["error"]]
    costos = [f["costo_usd"] for f in ok if f["costo_usd"] is not None]
    return {
        "modelo": modelo,
        "casos": len(filas),
        "errores": len(filas) - len(ok),
        "items_bien_pct": 100 * sum(f["items_bien"] for f in filas) / sum(f["items_esperados"] for f in filas),
        "lista_exacta_pct": 100 * media([float(f["lista_exacta"]) for f in filas]),
        **{
            m: media([f[m] for f in filas])
            for m in ("estado_correcto", "grupo_correcto", "ambiguos_detectados", "no_encontrados_detectados", "cantidad_correcta")
        },
        "precios_reales": media([float(f["precios_reales"]) for f in filas if f["precios_reales"] is not None]),
        "latencia_p50_s": percentil([f["latencia_s"] for f in ok], 0.5),
        "latencia_p95_s": percentil([f["latencia_s"] for f in ok], 0.95),
        "segundos_ia_p50": percentil([f["segundos_ia"] for f in ok if f["segundos_ia"] is not None], 0.5),
        "costo_usd_por_1000_listas": (media(costos) * 1000) if costos else None,
    }


def por_etiqueta(filas: list[dict]) -> dict[str, float]:
    etiquetas = sorted({e for f in filas for e in f["etiquetas"]})
    out = {}
    for et in etiquetas:
        sub = [f for f in filas if et in f["etiquetas"]]
        out[et] = 100 * sum(f["items_bien"] for f in sub) / sum(f["items_esperados"] for f in sub)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo", help="ids separados por coma (L01,L07)")
    ap.add_argument("--modelos", help="ids separados por coma; por defecto modelos.txt")
    args = ap.parse_args()

    casos = leer_jsonl(RAIZ / "casos" / "listas.jsonl")
    if args.solo:
        ids = set(args.solo.split(","))
        casos = [c for c in casos if c["id"] in ids]
    modelos = args.modelos.split(",") if args.modelos else leer_modelos()
    datos = [{"inputs": {"lista": c["lista"]}, "expectations": c} for c in casos]

    productos_del_grupo, precio_de = consultas_bd(conectar())
    lista_scorers = sc.crear_scorers(productos_del_grupo, precio_de)
    mlflow.set_experiment("canasta-listas")
    RESULTADOS.mkdir(exist_ok=True)

    resumenes, detalle = [], {}
    for modelo in modelos:
        registro: dict = {}
        with mlflow.start_run(run_name=modelo):
            mlflow.genai.evaluate(data=datos, predict_fn=crear_predict_fn(modelo, registro), scorers=lista_scorers)
            filas = detalle_por_caso(casos, registro, productos_del_grupo, precio_de)
            r = resumen(modelo, filas)
            fechas = {(o.get("respuesta") or {}).get("fecha_precios") for o in registro.values()} - {None}
            mlflow.log_params({"modelo": modelo, "casos": len(casos), "fecha_precios": ",".join(sorted(fechas))})
            mlflow.log_metrics({k: v for k, v in r.items() if isinstance(v, (int, float)) and k != "casos"})
            mlflow.log_metrics({f"items_bien_pct_{k}": v for k, v in por_etiqueta(filas).items()})
        resumenes.append(r)
        detalle[modelo] = {"resumen": r, "por_etiqueta": por_etiqueta(filas), "casos": filas}
        print(json.dumps(r, ensure_ascii=False, indent=1))

    if not args.solo:
        sello = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        (RESULTADOS / "detalle.json").write_text(
            json.dumps({"fecha": sello, "modelos": detalle}, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        with open(RESULTADOS / "metricas.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(resumenes[0]))
            w.writeheader()
            w.writerows(resumenes)


if __name__ == "__main__":
    main()
