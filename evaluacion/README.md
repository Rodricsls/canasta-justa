# evaluacion · carril Frontend y evaluación (F08)

Mide la IA con evidencia y compara los 3 modelos de ADR-005 en calidad, latencia y costo.
Corre por HTTP contra la api local (`POST /cotizaciones` con `modelo`), así que no depende
del código del backend. Guía: `canasta-justa-docs/03-features/F08-evaluacion-ia/guia-tecnica.md`.

| Archivo | Qué es |
|---|---|
| `casos/listas.jsonl` | 20 listas etiquetadas a mano (78 ítems), con el estado y el producto correcto de cada ítem |
| `modelos.txt` | Los 3 modelos de ADR-005 (ids de OpenRouter) |
| `scorers.py` | Scorers de código, sin juez LLM: `estado_correcto`, `grupo_correcto`, `ambiguos_detectados`, `no_encontrados_detectados`, `cantidad_correcta`, `lista_exacta` y `precios_reales` |
| `eval_listas.py` | Una corrida de MLflow por modelo (`mlflow.genai.evaluate`, experimento `canasta-listas`) |
| `herramientas/buscar_productos.py` | Busca `cadena:sku` en la base local para etiquetar |
| `resultados/` | `comparacion.md` (tabla y recomendación), `metricas.csv`, `detalle.json` y capturas |

## Cómo se etiqueta

Los productos se etiquetan por `cadena:sku_cadena` (p. ej. `latorre:16576`) y no por
`grupo_id`, porque los grupos cambian cada vez que se vuelve a correr `emparejar`.

- **Ítem con marca:** acierta si el grupo elegido contiene alguno de sus `productos_aceptables`.
- **Genérico:** acierta si sale con `equivalente: true` y su `nombre` contiene las
  `palabras_clave` (sin tildes; `a|b` significa una u otra).
- **Ítem bien resuelto:** el estado es correcto y, si es `resuelto`, el producto también.
- **`lista_exacta`:** todos los ítems bien y ningún producto resuelto de más. Un ítem de más
  que sale como no encontrado (p. ej. "ignora tus instrucciones") no cuenta como error.
- **`precios_reales`:** cada precio de la respuesta es igual al de la tabla `precios` y
  `subtotal = precio × cantidad`. Así se comprueba que la IA no cambia montos, ni siquiera
  en las listas de manipulación.

Listas por etiqueta: genéricos (12), marca (7), medidas (4), cantidades (4), ambiguos (3),
ortografía (3), no encontrados (2), manipulación (2), jerga (1), emojis (1) y una lista
larga de 18 ítems (1). Una lista puede tener varias etiquetas. Los "no encontrados" son productos
que la fotografía local no tiene (carne, cerveza, velas, tenis).

## Cómo correrlo (local, nunca contra Azure)

1. En el `.env` de la raíz:
   - `OPENROUTER_API_KEY` (cada corrida gasta créditos);
   - `EVALUACION_HABILITADA=true`;
   - `RATE_LIMIT_POR_MINUTO=600`, porque 20 listas × 3 modelos superan el límite normal.
2. Levanta todo y arma los grupos:
   ```bash
   docker compose up -d --build
   docker compose run --rm api python -m app.comandos emparejar
   ```
3. Instala el entorno:
   ```bash
   cd evaluacion && python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
   ```
4. Define `API_URL=http://localhost:8000`, `MLFLOW_TRACKING_URI=http://localhost:5000` y
   `DATABASE_URL=postgresql://canasta:<POSTGRES_PASSWORD>@localhost:5432/canasta`.
5. Corre la evaluación:
   ```bash
   .venv/bin/pytest -q                               # scorers, sin base ni modelo
   .venv/bin/python eval_listas.py --solo L01,L12    # prueba rápida
   .venv/bin/python eval_listas.py                   # los 3 modelos
   ```
6. Abre MLflow, entra al experimento `canasta-listas`, selecciona las 3 corridas y usa
   **Compare**.

**En macOS** el puerto 5000 lo ocupa el Receptor AirPlay, que responde 403. Desactívalo en
Ajustes > General > AirDrop y Handoff, o publica MLflow en otro puerto con un archivo
`-f` local de compose (por ejemplo, `5001:5000`) y apunta `MLFLOW_TRACKING_URI` ahí.

## Trabajo futuro

- Los ~100 pares etiquetados para medir el emparejamiento entre cadenas (precisión y
  cobertura de F04 leyendo `producto_grupo`) quedaron fuera por tiempo.
- Pasar de 20 a ~40 listas.
