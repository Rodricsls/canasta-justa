# infra/bootstrap · se aplica una sola vez

Crea lo que debe existir **antes** del pipeline: estado remoto de Terraform, grupo de recursos
del producto, Container Registry e identidad de GitHub Actions con OIDC (sin secretos guardados).

## Requisitos
- Suscripción de Azure activa (Azure for Students) y rol Owner en ella.
- [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) y Terraform ≥ 1.9.

## Pasos
```bash
az login
az account set --subscription "<id de la suscripción>"

# Proveedores de recursos que usa el proyecto (idempotente)
for p in Microsoft.Storage Microsoft.ManagedIdentity Microsoft.ContainerRegistry Microsoft.App \
         Microsoft.DBforPostgreSQL Microsoft.OperationalInsights Microsoft.KeyVault \
         Microsoft.Network Microsoft.Consumption; do az provider register --namespace "$p"; done

export ARM_SUBSCRIPTION_ID="<id de la suscripción>"
cd infra/bootstrap
terraform init
terraform apply
terraform output variables_github
```

Copia cada valor de `variables_github` como **variable** (no secreto) del repositorio en
GitHub. Después crea el ambiente `produccion` (Settings → Environments) con *required
reviewers* y limita sus ramas a `main`.

El estado de este bootstrap queda local (`terraform.tfstate`, ignorado por git). Guárdalo en
un lugar seguro del equipo; si se pierde, los recursos se pueden importar o recrear.

Región por defecto: `westus` (Azure for Students solo permite canadacentral, francecentral,
westus, chilecentral y brazilsouth). Otra: `terraform apply -var ubicacion=<región>`.
