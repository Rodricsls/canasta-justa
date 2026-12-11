# ADR-003 · Emparejamiento entre cadenas con embeddings + LLM en lote

- **Fecha:** 2026-12-07 · **Estado:** aceptada (ronda 2)
- **Contexto:** Las cadenas nombran distinto el mismo producto y no comparten códigos.
- **Opciones:** A) Embeddings + LLM en lote. B) Solo texto (pg_trgm). C) Emparejar en cada consulta.
- **Decisión:** A: los embeddings proponen candidatos y un LLM con salida estructurada confirma si son el mismo producto; se guarda en grupos/producto_grupo con confianza y método.
- **Por qué:** La coincidencia de texto falla entre cadenas; emparejar en cada consulta sería lento y caro. En lote, solo para productos nuevos, el costo es mínimo.
- **Consecuencias:** Se mide con ~100 pares etiquetados (ADR-010).
- **Actualización 2026-12-09 (implementación, [PR #24](https://github.com/Rodricsls/canasta-justa/pull/24)):** la decisión se mantiene,
  con dos ajustes:
  1. Antes de los embeddings se une por código de barras cuando las dos cadenas lo publican
     (ADR-013).
  2. Con datos reales, el LLM solo unía marcas y tamaños distintos. Ahora el código descarta
     antes a los candidatos de otra marca o de otra medida, y el LLM confirma marca, variedad y
     presentación por separado.

  Implementación en [`api/app/emparejar.py`](../../api/app/emparejar.py).
