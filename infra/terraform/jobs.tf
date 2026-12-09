# Proceso diario (ADR-002), dos jobs escalonados en UTC (Guatemala = UTC-6):
#   03:00 GT recolectar (imagen worker: scrapers)   04:00 GT procesar (imagen api: emparejar y recotizar)
# Y un job manual "migrar" que el pipeline ejecuta después de cada despliegue.

locals {
  secretos_jobs = {
    "database-url"       = azurerm_key_vault_secret.database_url.versionless_id
    "openrouter-api-key" = azurerm_key_vault_secret.openrouter.versionless_id
  }
  # Walmart: uso académico por decisión del equipo (ADR-014 en el repo de documentación)
  entorno_recolectar = {
    CADENAS_ACTIVAS        = "walmart,latorre"
    SCRAPER_USER_AGENT     = "CanastaJustaBot/1.0 (+https://github.com/Rodricsls/canasta-justa)"
    SCRAPER_PAUSA_SEGUNDOS = "2"
  }
  jobs = {
    recolectar = {
      imagen   = local.imagenes.worker
      cron     = "0 9 * * *"
      comando  = null
      cpu      = 0.5
      memoria  = "1Gi"
      secretos = ["database-url"]
    }
    procesar = {
      imagen   = local.imagenes.api
      cron     = "0 10 * * *"
      comando  = ["sh", "-c", "python -m app.comandos emparejar && python -m app.comandos recotizar"]
      cpu      = 1
      memoria  = "2Gi"
      secretos = ["database-url", "openrouter-api-key"]
    }
    migrar = {
      imagen   = local.imagenes.api
      cron     = null
      comando  = ["python", "-m", "app.comandos", "migrar"]
      cpu      = 0.5
      memoria  = "1Gi"
      secretos = ["database-url"]
    }
  }
}

resource "azurerm_container_app_job" "job" {
  for_each = local.jobs

  name                         = "job-canasta-${each.key}"
  resource_group_name          = local.grupo
  location                     = var.ubicacion_computo
  container_app_environment_id = azurerm_container_app_environment.entorno.id
  workload_profile_name        = "Consumption"
  replica_timeout_in_seconds   = 3600
  replica_retry_limit          = 1
  tags                         = local.etiquetas

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.apps.id]
  }

  registry {
    server   = local.registro
    identity = azurerm_user_assigned_identity.apps.id
  }

  dynamic "schedule_trigger_config" {
    for_each = each.value.cron == null ? [] : [each.value.cron]
    content {
      cron_expression          = schedule_trigger_config.value
      parallelism              = 1
      replica_completion_count = 1
    }
  }

  dynamic "manual_trigger_config" {
    for_each = each.value.cron == null ? [1] : []
    content {
      parallelism              = 1
      replica_completion_count = 1
    }
  }

  dynamic "secret" {
    for_each = toset(each.value.secretos)
    content {
      name                = secret.value
      key_vault_secret_id = local.secretos_jobs[secret.value]
      identity            = azurerm_user_assigned_identity.apps.id
    }
  }

  template {
    container {
      name    = each.key
      image   = each.value.imagen
      command = each.value.comando
      cpu     = each.value.cpu
      memory  = each.value.memoria

      env {
        name        = "DATABASE_URL"
        secret_name = "database-url"
      }

      dynamic "env" {
        for_each = contains(each.value.secretos, "openrouter-api-key") ? [1] : []
        content {
          name        = "OPENROUTER_API_KEY"
          secret_name = "openrouter-api-key"
        }
      }

      # Variables del scraper (F10): mismos valores que .env.example
      dynamic "env" {
        for_each = each.key == "recolectar" ? local.entorno_recolectar : {}
        content {
          name  = env.key
          value = env.value
        }
      }
    }
  }

  depends_on = [time_sleep.propagacion_roles]
}
