variable "ubicacion" {
  description = "Región de Azure. Azure for Students solo permite canadacentral, francecentral, westus, chilecentral y brazilsouth; westus es la más cercana a Guatemala."
  type        = string
  default     = "westus"
}

variable "sujeto_repositorio" {
  description = <<-EOT
    Prefijo del "sub" del token OIDC de GitHub. GitHub usa el formato inmutable con IDs
    (dueño@id/repo@id), que no se puede suplantar renombrando un repo. Se consulta con:
    gh api repos/<dueño>/<repo>/actions/oidc/customization/sub
  EOT
  type        = string
  default     = "repo:Rodricsls@95668952/canasta-justa@1488050045"
}

variable "ambiente_github" {
  description = "Ambiente de GitHub con aprobación manual desde el que se aplica Terraform."
  type        = string
  default     = "produccion"
}
