variable "ubicacion" {
  description = "Región de Azure. Azure for Students solo permite algunas: si una falla por política, cambiarla."
  type        = string
  default     = "eastus2"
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
