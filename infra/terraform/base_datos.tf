resource "random_password" "postgres" {
  length  = 32
  special = false # va dentro de una URL de conexión
}

resource "azurerm_postgresql_flexible_server" "db" {
  name                          = "psql-canasta-${var.sufijo}"
  resource_group_name           = local.grupo
  location                      = var.ubicacion_computo
  version                       = var.postgres_version
  sku_name                      = "B_Standard_B1ms"
  storage_mb                    = 32768
  backup_retention_days         = 7
  delegated_subnet_id           = azurerm_subnet.postgres.id
  private_dns_zone_id           = azurerm_private_dns_zone.postgres.id
  public_network_access_enabled = false
  administrator_login           = "canasta_admin"
  administrator_password        = random_password.postgres.result
  tags                          = local.etiquetas

  depends_on = [azurerm_private_dns_zone_virtual_network_link.postgres]

  lifecycle {
    ignore_changes = [zone]
  }
}

resource "azurerm_postgresql_flexible_server_database" "canasta" {
  name      = "canasta"
  server_id = azurerm_postgresql_flexible_server.db.id
  charset   = "UTF8"
  collation = "en_US.utf8"
}

# Extensiones permitidas por Azure que usa db/esquema.sql
resource "azurerm_postgresql_flexible_server_configuration" "extensiones" {
  name      = "azure.extensions"
  server_id = azurerm_postgresql_flexible_server.db.id
  value     = "VECTOR,PG_TRGM"
}
