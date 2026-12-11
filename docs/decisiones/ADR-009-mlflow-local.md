# ADR-009 · MLflow solo en local

- **Fecha:** 2026-12-07 · **Estado:** aceptada (ronda 2)
- **Contexto:** MLflow sirve para la evaluación y la evidencia.
- **Opciones:** Local o también en Azure.
- **Decisión:** Solo local, como servicio del compose.
- **Por qué:** Desplegarlo agrega ~1 día y costo sin sumar a la demo.
- **Consecuencias:** En la nube la API no envía trazas.
