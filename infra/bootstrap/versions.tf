terraform {
  required_version = ">= 1.9"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
  # Estado local a propósito: el bootstrap se aplica una sola vez desde la computadora de
  # quien activó la suscripción. terraform.tfstate está en .gitignore.
}

provider "azurerm" {
  features {}
  # Los proveedores de recursos se registran con az (ver README), no desde Terraform.
  resource_provider_registrations = "none"
  storage_use_azuread             = true
}
