# ADR-004 · Rol del LLM y cotización síncrona

- **Fecha:** 2026-12-07 · **Estado:** aceptada (ronda 2)
- **Contexto:** La cotización de una lista combina interpretación de lenguaje natural y cálculos de dinero.
- **Opciones:** A) LLM interpreta y elige entre candidatos. B) LLM solo interpreta. C) LLM con el catálogo completo. Asíncrona vs síncrona.
- **Decisión:** A, síncrona (objetivo < 5 s): el LLM convierte la lista en ítems y elige entre los 10 candidatos que devuelve la base, o marca ambiguo/no encontrado. El código calcula presentaciones, totales, total comparable, faltantes, tienda única y combinación más barata.
- **Por qué:** El modelo nunca ve el catálogo completo ni precios y no puede inventar un producto. Una sola cotización tarda segundos: no justifica una cola.
- **Consecuencias:** Re-cotizar tras elegir ambiguos y cotizar canastas usa items, sin LLM.
