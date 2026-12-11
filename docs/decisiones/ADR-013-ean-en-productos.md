# ADR-013 · Código de barras (`ean`) en `productos`

- **Fecha:** 2026-12-08 · **Estado:** aceptada (al escribir la guía de F10)
- **Contexto:** al revisar las fuentes para F10 se vio que Walmart y La Torre usan VTEX y que
  su API pública de catálogo trae el código de barras (EAN/GTIN) de cada artículo. El
  esquema v1 no tenía dónde guardarlo, y F04 emparejaba solo con embeddings + LLM (ADR-003).
- **Opciones:** A) columna opcional `productos.ean` y método `ean` en `producto_grupo`;
  B) no guardarlo y emparejar todo con embeddings + LLM; C) usar el EAN como `sku_cadena`
  (rompe la unicidad por cadena cuando una cadena no lo publica).
- **Decisión:** A. `ean text` (nulo si la cadena no lo publica), índice parcial, y `metodo`
  acepta `'ean'`. F04 agrupa primero por EAN idéntico (confianza 1.0, sin LLM) y usa
  embeddings + LLM solo para lo que queda.
- **Por qué:** el código de barras identifica el mismo producto y presentación en cualquier
  cadena: el emparejamiento de productos de marca pasa a ser exacto, más barato y fácil de
  explicar. Cambio compatible: nadie había escrito código sobre el esquema todavía.
- **Consecuencias:** contrato de esquema v1.2 (`openapi.yaml` no cambia: el EAN no se expone).
  `esquema.sql` agrega sentencias `ALTER ... IF NOT EXISTS` para que `migrar` actualice la
  base ya desplegada en Azure. Afecta a F10 (el worker escribe `ean`), F04 (empareja por
  `ean` primero) y F08 (los pares con el mismo EAN sirven de etiquetas verdaderas).
