output "url_web" {
  value = local.url_web
}

output "url_api" {
  value = local.url_api
}

output "key_vault" {
  value = azurerm_key_vault.kv.name
}

output "job_migrar" {
  value = azurerm_container_app_job.job["migrar"].name
}
