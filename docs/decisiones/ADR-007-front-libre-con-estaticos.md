# ADR-007 · Front: framework a elección del carril, estáticos con nginx

- **Fecha:** 2026-12-07 · **Estado:** aceptada (ronda 2)
- **Contexto:** La persona del front aún no está asignada y el equipo quiere libertad para mejorar la presentación.
- **Opciones:** React, Vue/Nuxt o Angular.
- **Decisión:** Lo decide la persona del front, con libertad para cambiar la interfaz. Condiciones fijas: consumir exactamente contratos/openapi.yaml y generar estáticos servidos con nginx en el puerto del contrato.
- **Por qué:** En 4 días manda lo que la persona domina; las condiciones mantienen intacto el contrato con los otros carriles.
- **Consecuencias:** La URL de la API se inyecta en tiempo de ejecución (config.js generado al arrancar el contenedor).
