# ADR-012 · Preparación del repo de código y detalles del despliegue

- **Fecha:** 2026-12-08 · **Estado:** aceptada (al preparar el repo de código antes de repartir)
- **Contexto:** el equipo decidió dejar listos el esqueleto, la IaC y los pipelines antes de
  repartir el trabajo. Al escribirlos aparecieron detalles que la arquitectura no fijaba:
  quién crea lo que debe existir antes del pipeline, cómo se autentica GitHub en una
  suscripción de Azure for Students, cómo se crea el esquema en una base privada y cómo
  entra la clave de OpenRouter sin pasar por GitHub.
- **Opciones y decisión (una por punto):**
  1. **Bootstrap aparte** (`infra/bootstrap`, estado local, se aplica una vez con la cuenta
     Owner): estado remoto, grupo de recursos del producto, Container Registry e identidad de
     GitHub. Así las imágenes existen antes del primer `apply` y el pipeline solo necesita
     permisos sobre el grupo del producto.
  2. **OIDC con identidad administrada** (no registro de aplicación en Entra ID): las cuentas
     universitarias suelen no permitir registrar aplicaciones; la identidad administrada solo
     requiere permisos de Azure. Credenciales federadas solo para la rama `main` y el ambiente
     `produccion`.
  3. **`terraform plan` corre en `main`, no en los PR**: darle credenciales de Azure al código
     de un PR no revisado es un riesgo. En los PR: `fmt` y `validate`. El plan se muestra en
     el log antes de aprobar el `apply` y no se guarda como artefacto (contiene secretos y el
     repo es público).
  4. **Comando `migrar` en la imagen de la api** (`python -m app.comandos migrar`, idempotente)
     y un Container Apps Job manual que el pipeline ejecuta tras cada `apply`. La imagen de la
     api se construye desde la raíz del repo para incluir `db/esquema.sql`.
  5. **Clave de OpenRouter fuera de Terraform y de GitHub**: Terraform crea el secreto en Key
     Vault con un valor de relleno (`ignore_changes`) y un integrante pone el valor real una
     vez con `az keyvault secret set`. La contraseña de la base sí la genera Terraform
     (`random_password`) y queda en Key Vault.
- **Por qué:** mínimo privilegio, ningún secreto en GitHub y un primer despliegue que no
  depende de pasos manuales en el orden equivocado.
- **Consecuencias:** cambia la línea "PR: `terraform plan`" de la arquitectura (ahora en
  `main`). `infra/local/` y `.dockerignore` son del carril de Nube; `migrar` es del carril de
  Backend. Pendiente: verificar en la suscripción real la región permitida y si los
  presupuestos están disponibles en Azure for Students (la alerta es opcional por variable).

## Ajustes del primer despliegue (2026-12-08)

- **Sujeto OIDC inmutable:** GitHub firma el token con `repo:dueño@id/repo@id:...`; las
  credenciales federadas usan ese formato (no se puede suplantar renombrando un repo).
- **Regiones:** la suscripción solo permite canadacentral, francecentral, westus,
  chilecentral y brazilsouth. En `westus` no hay capacidad para PostgreSQL B1ms
  (`SkuNotAvailable`), así que red, Postgres, Container Apps y jobs van en `canadacentral`
  (`ubicacion_computo`); Key Vault, identidades, logs y registro quedan en `westus`.
- **Terraform del producto solo se aplica desde el pipeline:** el rol de escritura de Key
  Vault se asigna a quien ejecuta Terraform; a mano solo se corre `plan`.
