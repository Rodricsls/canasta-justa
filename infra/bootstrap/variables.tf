variable "ubicacion" {
  description = "Región de Azure. Azure for Students solo permite canadacentral, francecentral, westus, chilecentral y brazilsouth; westus es la más cercana a Guatemala."
  type        = string
  default     = "westus"
}

variable "repositorio_github" {
  description = "Repositorio que podrá desplegar con OIDC, formato dueño/nombre."
  type        = string
  default     = "Rodricsls/canasta-justa"
}

variable "ambiente_github" {
  description = "Ambiente de GitHub con aprobación manual desde el que se aplica Terraform."
  type        = string
  default     = "produccion"
}
