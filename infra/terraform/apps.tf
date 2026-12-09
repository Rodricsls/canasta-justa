resource "azurerm_container_app_environment" "entorno" {
  name                       = "cae-canasta"
  resource_group_name        = local.grupo
  location                   = var.ubicacion_computo
  log_analytics_workspace_id = azurerm_log_analytics_workspace.logs.id
  infrastructure_subnet_id   = azurerm_subnet.apps.id
  tags                       = local.etiquetas

  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }

  lifecycle {
    ignore_changes = [infrastructure_resource_group_name]
  }
}

resource "azurerm_container_app" "api" {
  name                         = local.nombre_api
  resource_group_name          = local.grupo
  container_app_environment_id = azurerm_container_app_environment.entorno.id
  revision_mode                = "Single"
  workload_profile_name        = "Consumption"
  tags                         = local.etiquetas

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.apps.id]
  }

  registry {
    server   = local.registro
    identity = azurerm_user_assigned_identity.apps.id
  }

  secret {
    name                = "database-url"
    key_vault_secret_id = azurerm_key_vault_secret.database_url.versionless_id
    identity            = azurerm_user_assigned_identity.apps.id
  }

  secret {
    name                = "openrouter-api-key"
    key_vault_secret_id = azurerm_key_vault_secret.openrouter.versionless_id
    identity            = azurerm_user_assigned_identity.apps.id
  }

  ingress {
    external_enabled = true
    target_port      = 8000
    transport        = "auto"
    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  template {
    min_replicas = 1 # el modelo de embeddings tarda en cargar: sin arranque en frío en la demo
    max_replicas = 2

    container {
      name   = "api"
      image  = local.imagenes.api
      cpu    = 1
      memory = "2Gi"

      env {
        name        = "DATABASE_URL"
        secret_name = "database-url"
      }
      env {
        name        = "OPENROUTER_API_KEY"
        secret_name = "openrouter-api-key"
      }
      env {
        name  = "CORS_ORIGINS"
        value = local.url_web
      }
      env {
        name  = "MLFLOW_TRACKING_URI"
        value = ""
      }
      env {
        name  = "EVALUACION_HABILITADA"
        value = "false"
      }

      liveness_probe {
        transport = "HTTP"
        port      = 8000
        path      = "/health"
      }
    }
  }

  depends_on = [time_sleep.propagacion_roles]
}

resource "azurerm_container_app" "web" {
  name                         = local.nombre_web
  resource_group_name          = local.grupo
  container_app_environment_id = azurerm_container_app_environment.entorno.id
  revision_mode                = "Single"
  workload_profile_name        = "Consumption"
  tags                         = local.etiquetas

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.web.id]
  }

  registry {
    server   = local.registro
    identity = azurerm_user_assigned_identity.web.id
  }

  ingress {
    external_enabled = true
    target_port      = 8080
    transport        = "auto"
    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  template {
    min_replicas = 0
    max_replicas = 2

    container {
      name   = "web"
      image  = local.imagenes.web
      cpu    = 0.25
      memory = "0.5Gi"

      env {
        name  = "API_URL"
        value = local.url_api
      }
      env {
        name  = "MODO_DATOS"
        value = "real"
      }
    }
  }

  depends_on = [time_sleep.propagacion_roles]
}
