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
    time = {
      source  = "hashicorp/time"
      version = "~> 0.12"
    }
  }
  # Estado remoto creado por infra/bootstrap. Se configura en terraform init:
  #   -backend-config="resource_group_name=..." -backend-config="storage_account_name=..."
  #   -backend-config="container_name=tfstate" -backend-config="key=canasta-justa.tfstate"
  #   -backend-config="use_azuread_auth=true"
  backend "azurerm" {}
}

provider "azurerm" {
  features {
    key_vault {
      purge_soft_delete_on_destroy = false
    }
  }
  # La identidad del pipeline solo tiene permisos sobre el grupo del producto.
  resource_provider_registrations = "none"
  storage_use_azuread             = true
}
