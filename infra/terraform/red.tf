resource "azurerm_virtual_network" "red" {
  name                = "vnet-canasta"
  resource_group_name = local.grupo
  location            = var.ubicacion_computo
  address_space       = ["10.20.0.0/16"]
  tags                = local.etiquetas
}

# Entorno de Container Apps (perfiles de carga: basta una subred /27 delegada)
resource "azurerm_subnet" "apps" {
  name                 = "snet-apps"
  resource_group_name  = local.grupo
  virtual_network_name = azurerm_virtual_network.red.name
  address_prefixes     = ["10.20.0.0/27"]

  # Si la red se recrea (p. ej. cambio de región) el nombre no cambia: forzar la subred también.
  lifecycle {
    replace_triggered_by = [azurerm_virtual_network.red.id]
  }

  delegation {
    name = "container-apps"
    service_delegation {
      name    = "Microsoft.App/environments"
      actions = ["Microsoft.Network/virtualNetworks/subnets/join/action"]
    }
  }
}

# PostgreSQL privado: subred delegada, sin acceso público
resource "azurerm_subnet" "postgres" {
  name                 = "snet-postgres"
  resource_group_name  = local.grupo
  virtual_network_name = azurerm_virtual_network.red.name
  address_prefixes     = ["10.20.1.0/28"]

  lifecycle {
    replace_triggered_by = [azurerm_virtual_network.red.id]
  }

  delegation {
    name = "postgres"
    service_delegation {
      name    = "Microsoft.DBforPostgreSQL/flexibleServers"
      actions = ["Microsoft.Network/virtualNetworks/subnets/join/action"]
    }
  }
}

resource "azurerm_private_dns_zone" "postgres" {
  name                = "canasta.postgres.database.azure.com"
  resource_group_name = local.grupo
  tags                = local.etiquetas
}

resource "azurerm_private_dns_zone_virtual_network_link" "postgres" {
  name                  = "postgres-vnet"
  resource_group_name   = local.grupo
  private_dns_zone_name = azurerm_private_dns_zone.postgres.name
  virtual_network_id    = azurerm_virtual_network.red.id
  tags                  = local.etiquetas
}
