# ADR-001 · Fuente de precios: scrapers nuevos

- **Fecha:** 2026-12-07 · **Estado:** aceptada (ronda 2)
- **Contexto:** El producto necesita precios actuales de 2–3 cadenas de grupos distintos y su historial. Un proyecto anterior del equipo (HunterPrice) tenía scrapers de 2024 que ya no funcionaban del todo.
- **Opciones:** A) Scrapers nuevos. B) Volcado de la base vieja. C) Recolección manual.
- **Decisión:** A: scrapers nuevos para 2–3 cadenas de grupos distintos, solo en sitios cuyos términos de uso y robots.txt lo permitan, una vez al día, con User-Agent honesto.
- **Por qué:** Datos actuales y comparación entre cadenas distintas (Walmart y Paiz son del mismo grupo). Responde a "¿cómo se mantienen actualizados?".
- **Consecuencias:** El historial empieza con la primera ejecución: correr el scraper cuanto antes. Si un sitio no lo permite, se reemplaza por otra cadena. La demo usa datos guardados en db/datos/, no sitios en vivo.
