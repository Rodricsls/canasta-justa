# Valores para configurar en GitHub (Settings → Secrets and variables → Actions → Variables).
# Ninguno es secreto: OIDC no usa contraseñas.

output "variables_github" {
  value = {
    AZURE_CLIENT_ID       = azurerm_user_assigned_identity.github.client_id
    AZURE_TENANT_ID       = data.azurerm_client_config.actual.tenant_id
    AZURE_SUBSCRIPTION_ID = data.azurerm_client_config.actual.subscription_id
    TFSTATE_GRUPO         = azurerm_resource_group.estado.name
    TFSTATE_CUENTA        = azurerm_storage_account.estado.name
    GRUPO_RECURSOS        = azurerm_resource_group.producto.name
    ACR_NOMBRE            = azurerm_container_registry.acr.name
    SUFIJO                = local.sufijo
  }
}
