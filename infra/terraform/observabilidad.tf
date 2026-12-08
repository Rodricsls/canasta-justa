resource "azurerm_log_analytics_workspace" "logs" {
  name                = "log-canasta"
  resource_group_name = local.grupo
  location            = local.ubicacion
  sku                 = "PerGB2018"
  retention_in_days   = 30
  tags                = local.etiquetas
}

resource "azurerm_consumption_budget_resource_group" "presupuesto" {
  count             = var.correo_alertas == "" ? 0 : 1
  name              = "presupuesto-canasta"
  resource_group_id = data.azurerm_resource_group.producto.id
  amount            = var.presupuesto_mensual_usd
  time_grain        = "Monthly"

  time_period {
    start_date = "2026-12-01T00:00:00Z"
  }

  notification {
    enabled        = true
    threshold      = 50
    operator       = "GreaterThan"
    contact_emails = [var.correo_alertas]
  }

  notification {
    enabled        = true
    threshold      = 90
    operator       = "GreaterThan"
    contact_emails = [var.correo_alertas]
  }
}
