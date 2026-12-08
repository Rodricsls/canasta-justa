# Bootstrap (se aplica una vez, con una cuenta Owner de la suscripción):
#  1. Grupo y cuenta de almacenamiento del estado remoto (sin claves compartidas, con versionado).
#  2. Grupo de recursos del producto y Container Registry (existen antes que las imágenes).
#  3. Identidad administrada para GitHub Actions con credenciales federadas (OIDC, sin secretos)
#     y permisos limitados al grupo del producto.

data "azurerm_client_config" "actual" {}

resource "random_string" "sufijo" {
  length  = 5
  upper   = false
  special = false
}

locals {
  sufijo = random_string.sufijo.result
  etiquetas = {
    proyecto   = "canasta-justa"
    gestionado = "terraform"
  }
}

# --- 1. Estado remoto ---

resource "azurerm_resource_group" "estado" {
  name     = "rg-canasta-tfstate"
  location = var.ubicacion
  tags     = local.etiquetas
}

resource "azurerm_storage_account" "estado" {
  name                            = "stcanastatf${local.sufijo}"
  resource_group_name             = azurerm_resource_group.estado.name
  location                        = azurerm_resource_group.estado.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  shared_access_key_enabled       = false
  allow_nested_items_to_be_public = false
  default_to_oauth_authentication = true
  tags                            = local.etiquetas

  blob_properties {
    versioning_enabled = true
    delete_retention_policy {
      days = 7
    }
  }
}

resource "azurerm_storage_container" "estado" {
  name                  = "tfstate"
  storage_account_id    = azurerm_storage_account.estado.id
  container_access_type = "private"
}

# Quien aplica el bootstrap también puede leer el estado (para correr Terraform a mano).
resource "azurerm_role_assignment" "estado_operador" {
  scope                = azurerm_storage_account.estado.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = data.azurerm_client_config.actual.object_id
}

# --- 2. Grupo del producto y registro de imágenes ---

resource "azurerm_resource_group" "producto" {
  name     = "rg-canasta-justa"
  location = var.ubicacion
  tags     = local.etiquetas
}

resource "azurerm_container_registry" "acr" {
  name                = "acrcanasta${local.sufijo}"
  resource_group_name = azurerm_resource_group.producto.name
  location            = azurerm_resource_group.producto.location
  sku                 = "Basic"
  admin_enabled       = false
  tags                = local.etiquetas
}

# --- 3. Identidad de GitHub Actions (OIDC) ---

resource "azurerm_user_assigned_identity" "github" {
  name                = "id-github-canasta"
  resource_group_name = azurerm_resource_group.estado.name
  location            = azurerm_resource_group.estado.location
  tags                = local.etiquetas
}

# Solo dos orígenes pueden pedir token: la rama main (construir imágenes y plan) y el ambiente
# con aprobación manual (apply). Los PR no reciben credenciales de Azure.
resource "azurerm_federated_identity_credential" "main" {
  name                = "github-rama-main"
  resource_group_name = azurerm_resource_group.estado.name
  parent_id           = azurerm_user_assigned_identity.github.id
  audience            = ["api://AzureADTokenExchange"]
  issuer              = "https://token.actions.githubusercontent.com"
  subject             = "repo:${var.repositorio_github}:ref:refs/heads/main"
}

resource "azurerm_federated_identity_credential" "ambiente" {
  name                = "github-ambiente-${var.ambiente_github}"
  resource_group_name = azurerm_resource_group.estado.name
  parent_id           = azurerm_user_assigned_identity.github.id
  audience            = ["api://AzureADTokenExchange"]
  issuer              = "https://token.actions.githubusercontent.com"
  subject             = "repo:${var.repositorio_github}:environment:${var.ambiente_github}"
}

# Owner solo sobre el grupo del producto (crea recursos y asigna roles a las identidades de
# las apps); nada a nivel de suscripción.
resource "azurerm_role_assignment" "github_producto" {
  scope                = azurerm_resource_group.producto.id
  role_definition_name = "Owner"
  principal_id         = azurerm_user_assigned_identity.github.principal_id
}

resource "azurerm_role_assignment" "github_estado" {
  scope                = azurerm_storage_account.estado.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_user_assigned_identity.github.principal_id
}
