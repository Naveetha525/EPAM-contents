terraform {
  backend "azurerm" {
    resource_group_name  = "SPARKBasics"
    storage_account_name = "sparkbasicstorage"
    container_name       = "tfstate"
    key                  = "terraform.tfstate"
    use_azuread_auth     = true
  }
}

provider "azurerm" {
  features {}
  subscription_id = "15c098cd-29f0-4f7e-8b7e-ea2ee94bb956"
}
