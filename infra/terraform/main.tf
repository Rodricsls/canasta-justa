data "azurerm_client_config" "actual" {}

data "azurerm_resource_group" "producto" {
  name = var.grupo_recursos
}

data "azurerm_container_registry" "acr" {
  name                = var.acr_nombre
  resource_group_name = var.grupo_recursos
}

locals {
  ubicacion = data.azurerm_resource_group.producto.location
  grupo     = data.azurerm_resource_group.producto.name
  registro  = data.azurerm_container_registry.acr.login_server
  imagenes = {
    api    = "${local.registro}/canasta-api:${var.imagen_tag}"
    web    = "${local.registro}/canasta-web:${var.imagen_tag}"
    worker = "${local.registro}/canasta-worker:${var.imagen_tag}"
  }
  # Los nombres de las apps fijan su URL pública: https://<nombre>.<dominio del entorno>
  nombre_api = "ca-canasta-api"
  nombre_web = "ca-canasta-web"
  url_api    = "https://${local.nombre_api}.${azurerm_container_app_environment.entorno.default_domain}"
  url_web    = "https://${local.nombre_web}.${azurerm_container_app_environment.entorno.default_domain}"
  etiquetas = {
    proyecto   = "canasta-justa"
    gestionado = "terraform"
  }
}

# Identidades de las apps (mínimo privilegio): la web solo descarga su imagen; la api y los
# jobs además leen secretos de Key Vault.
resource "azurerm_user_assigned_identity" "apps" {
  name                = "id-canasta-apps"
  resource_group_name = local.grupo
  location            = local.ubicacion
  tags                = local.etiquetas
}

resource "azurerm_user_assigned_identity" "web" {
  name                = "id-canasta-web"
  resource_group_name = local.grupo
  location            = local.ubicacion
  tags                = local.etiquetas
}

resource "azurerm_role_assignment" "apps_acr" {
  scope                = data.azurerm_container_registry.acr.id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_user_assigned_identity.apps.principal_id
}

resource "azurerm_role_assignment" "web_acr" {
  scope                = data.azurerm_container_registry.acr.id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_user_assigned_identity.web.principal_id
}

# Las asignaciones de roles tardan en propagarse; sin esta pausa el primer apply puede fallar.
resource "time_sleep" "propagacion_roles" {
  create_duration = "60s"
  depends_on = [
    azurerm_role_assignment.apps_acr,
    azurerm_role_assignment.web_acr,
    azurerm_role_assignment.apps_secretos,
    azurerm_role_assignment.pipeline_secretos,
  ]
}
