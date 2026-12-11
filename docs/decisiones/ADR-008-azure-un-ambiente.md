# ADR-008 · Nube: Azure con Postgres privado y un solo ambiente

- **Fecha:** 2026-12-07 · **Estado:** aceptada (ronda 2)
- **Contexto:** El producto debe estar "preparado para operar en un entorno productivo" con IaC y pipeline seguro.
- **Opciones:** Azure, AWS, DigitalOcean; Postgres privado o público con firewall; uno o dos ambientes.
- **Decisión:** Azure: Container Apps, Container Apps Job, PostgreSQL Flexible con pgvector en red privada, ACR, Key Vault, identidad administrada, Log Analytics y alerta de presupuesto, con Terraform y GitHub Actions + OIDC. Un solo ambiente (produccion) con aprobación manual.
- **Por qué:** Container Apps es lo más simple para contenedores, trae jobs con cron y la historia de seguridad es fuerte (sin claves guardadas). Azure for Students da crédito sin tarjeta.
- **Consecuencias:** terraform destroy después del hackathon. Costo estimado USD 20–25/mes.
