# ADR-005 · Modelos de lenguaje candidatos y embeddings locales

- **Fecha:** 2026-12-07 · **Estado:** aceptada (ronda 2)
- **Contexto:** Hay que elegir el modelo con evidencia (calidad, latencia, costo, privacidad).
- **Opciones:** Modelos: Gemini 2.5 Flash Lite, Claude Haiku 5.5, GPT-4.1 mini. Embeddings: local, por API o ninguno.
- **Decisión:** Comparar los tres modelos en MLflow y entregar el ganador. Embeddings con un modelo local multilingüe pequeño (multilingual-e5-small, 384 dimensiones) en pgvector.
- **Por qué:** Los tres modelos ya se compararon en el Lab 3 y tienen salida estructurada. Embeddings locales: sin costo por consulta, sin otro proveedor y los datos no salen.
- **Consecuencias:** La imagen de la api incluye el modelo de embeddings (más peso).
- **Resultado 2026-12-10 (F08, [PR #30](https://github.com/Rodricsls/canasta-justa/pull/30)):** gana **`google/gemini-2.5-flash-lite`**, que ya es `OPENROUTER_MODEL`.
  - **Calidad:** acierta el 78 % de los ítems en 20 listas etiquetadas. Haiku 4.5 y GPT-4.1 mini aciertan el 82 %; la diferencia son 3 ítems de 78.
  - **Costo:** US$0.39 por cada 1 000 listas, frente a US$0.98 de GPT-4.1 mini y US$5.73 de Haiku 4.5.
  - **Latencia:** es la menor (p50 de 6.9 s en la api local con embeddings en CPU).
  - **Precios:** ninguno de los tres alteró un precio (`precios_reales` = 100 %).
  - **Cambio:** se evaluó Claude **Haiku 4.5** y no 5.5. Con los parámetros fijos de la api (`temperature=0` + `provider.require_parameters`), OpenRouter no encuentra un proveedor para Haiku 5.5.

  Detalle en [`evaluacion/resultados/comparacion.md`](../../evaluacion/resultados/comparacion.md).
