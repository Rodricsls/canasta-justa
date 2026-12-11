# ADR-010 · Seguridad de la API, evaluación y pruebas

- **Fecha:** 2026-12-07 · **Estado:** aceptada (ronda 2)
- **Contexto:** La demo expone una API pública con un LLM de costo por uso.
- **Opciones:** Distintos niveles de protección, evaluación y CI.
- **Decisión:** Límite de solicitudes por IP, CORS restringido, límites de tamaño, Pydantic, UUID aleatorio para canastas. Evaluación con ~40 listas y ~100 pares etiquetados, scorers de código y mlflow.genai.evaluate. CI con pytest sin LLM, integración con Postgres, lint, gitleaks, Trivy y terraform validate/plan.
- **Por qué:** Protege el costo y la demo; la evaluación da la evidencia para elegir el modelo; gitleaks impide que una clave llegue al repositorio.
- **Consecuencias:** La evaluación queda en el carril de Frontend (P2) y corre contra la API por HTTP.
