---
name: revision
description: Revisión de un Pull Request del repo de código contra su guía técnica, el contrato, los límites del carril, la seguridad y los mínimos del hackathon. Usar cuando el equipo pida revisar un PR o antes de cualquier merge.
---

# Revisión de PR

## Entradas
- El PR (número o rama) en el repo de código: leer el diff con `gh pr diff` y la
  descripción con `gh pr view`.
- La guía técnica y la spec del feature que el PR dice implementar (`03-features/F0X-*/` del repo de documentación (`canasta-justa-docs`, privado)).
- `contratos/` y los ADRs relacionados.

## Qué revisar, en este orden
1. **Límites del carril:** el PR solo toca carpetas de su carril (tabla en `CLAUDE.md`).
   Si toca otras, es bloqueante salvo que el dueño lo haya aceptado.
2. **Secretos:** ninguna clave, contraseña, token o URL con credenciales en el diff (también
   en tests, ejemplos y notebooks). Bloqueante. Recordar el incidente del repo anterior.
3. **Contrato:** endpoints, campos, tipos y códigos de error iguales a `openapi.yaml`;
   tablas iguales a `esquema.sql`; variables iguales a `variables.md`.
4. **Corrección:** cumple los criterios de aceptación de la spec; casos de error y bordes.
5. **Reglas de IA:** el LLM no calcula montos; salida estructurada; ante la duda, pendiente;
   ningún texto del usuario altera reglas o precios.
6. **Pruebas:** existen, pasan y no dependen del modelo ni de servicios externos.
7. **Mínimos del hackathon:** el PR no rompe `docker compose up`, ni la documentación de la
   API, ni el `.env.example`.
8. **Claridad:** código que cada integrante pueda explicar en la defensa.

## Salida
Una lista de hallazgos, cada uno con severidad (**bloqueante**, **importante**, **sugerencia**),
archivo y línea, el problema y la corrección propuesta. Termina con un veredicto: aprobar,
aprobar con cambios menores o pedir cambios. Si el PR es correcto, decirlo sin inventar
hallazgos.
