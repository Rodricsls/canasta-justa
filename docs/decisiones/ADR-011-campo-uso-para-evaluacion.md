# ADR-011 · Campo `uso` en la cotización para medir el costo

- **Fecha:** 2026-12-07 · **Estado:** aceptada (al escribir la spec de F08)
- **Contexto:** la evaluación (F08, carril de Frontend) compara modelos por HTTP y necesita el
  costo y los tokens de cada cotización; el contrato v1 no los exponía.
- **Opciones:** A) campo opcional `uso` en `Cotizacion`; B) leer las trazas de MLflow del
  backend (acopla la evaluación a la implementación); C) estimar el costo por fuera.
- **Decisión:** A. `uso` (`tokens_entrada`, `tokens_salida`, `costo_usd`, `segundos_ia`) se
  incluye solo si `EVALUACION_HABILITADA=true`; en otro caso es `null`.
- **Por qué:** es un cambio compatible (campo opcional), mantiene la evaluación independiente
  del código del backend y no expone costos en producción.
- **Consecuencias:** contrato v1.1. Afecta a F02 (backend lo llena) y F08 (evaluación lo lee).
