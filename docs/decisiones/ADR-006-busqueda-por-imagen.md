# ADR-006 · Búsqueda por imagen con modelo multimodal

- **Fecha:** 2026-12-07 · **Estado:** aceptada (ronda 2)
- **Contexto:** El usuario a veces no sabe cómo se llama el producto.
- **Opciones:** A) Multimodal por OpenRouter. B) CLIP local + pgvector. C) Dejarla fuera.
- **Decisión:** A: la foto se convierte en una descripción estructurada y se busca con el mismo mecanismo; top 3 para elegir.
- **Por qué:** Medio día de trabajo frente a 1–1.5 días de B; reutiliza la búsqueda existente.
- **Consecuencias:** Opcional: es lo primero que se recorta.
