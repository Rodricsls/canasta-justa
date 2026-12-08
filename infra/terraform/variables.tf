variable "grupo_recursos" {
  description = "Grupo de recursos del producto (lo crea infra/bootstrap)."
  type        = string
  default     = "rg-canasta-justa"
}

variable "acr_nombre" {
  description = "Nombre del Container Registry (salida de infra/bootstrap)."
  type        = string
}

variable "sufijo" {
  description = "Sufijo aleatorio para nombres globales (salida de infra/bootstrap)."
  type        = string
}

variable "imagen_tag" {
  description = "Etiqueta de las imágenes a desplegar: el SHA del commit."
  type        = string
}

variable "correo_alertas" {
  description = "Correo para la alerta de presupuesto. Vacío = sin alerta."
  type        = string
  default     = ""
}

variable "presupuesto_mensual_usd" {
  description = "Monto de la alerta de presupuesto mensual."
  type        = number
  default     = 20
}

variable "postgres_version" {
  description = "Versión de PostgreSQL Flexible Server."
  type        = string
  default     = "17" # igual que en local (pgvector/pgvector:*-pg17)
}
