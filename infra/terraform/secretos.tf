resource "azurerm_key_vault" "kv" {
  name                       = "kv-canasta-${var.sufijo}"
  resource_group_name        = local.grupo
  location                   = local.ubicacion
  tenant_id                  = data.azurerm_client_config.actual.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  purge_protection_enabled   = false # permite terraform destroy limpio al terminar el hackathon
  soft_delete_retention_days = 7
  tags                       = local.etiquetas
}

# El pipeline escribe secretos; las apps solo los leen.
resource "azurerm_role_assignment" "pipeline_secretos" {
  scope                = azurerm_key_vault.kv.id
  role_definition_name = "Key Vault Secrets Officer"
  principal_id         = data.azurerm_client_config.actual.object_id
}

resource "azurerm_role_assignment" "apps_secretos" {
  scope                = azurerm_key_vault.kv.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.apps.principal_id
}

resource "azurerm_key_vault_secret" "database_url" {
  name         = "database-url"
  key_vault_id = azurerm_key_vault.kv.id
  value        = "postgresql://${azurerm_postgresql_flexible_server.db.administrator_login}:${random_password.postgres.result}@${azurerm_postgresql_flexible_server.db.fqdn}:5432/${azurerm_postgresql_flexible_server_database.canasta.name}?sslmode=require"
  content_type = "url de conexión"
  depends_on   = [time_sleep.propagacion_roles]
}

# La clave de OpenRouter NO pasa por Terraform ni por GitHub: se crea con un valor de relleno
# y un integrante pone el valor real una sola vez:
#   az keyvault secret set --vault-name kv-canasta-<sufijo> --name openrouter-api-key --value "<clave>"
resource "azurerm_key_vault_secret" "openrouter" {
  name         = "openrouter-api-key"
  key_vault_id = azurerm_key_vault.kv.id
  value        = "configurar-con-az-keyvault-secret-set"
  content_type = "clave de api"
  depends_on   = [time_sleep.propagacion_roles]

  lifecycle {
    ignore_changes = [value]
  }
}
