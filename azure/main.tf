# ============================================================================
# Azure Databricks Workspace - Terraform Configuration
# ============================================================================
# This configuration creates:
#   - Resource Group
#   - Azure Databricks Workspace (Premium SKU)
#   - Storage Account (for external data / Unity Catalog)
#   - Storage Containers (landing, raw, etc.)
#
# Prerequisites:
#   - Azure CLI installed and logged in (az login)
#   - Terraform >= 1.5.0
#   - Contributor role on the target Azure subscription
# ============================================================================

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
    databricks = {
      source  = "databricks/databricks"
      version = "~> 1.90"
    }
  }
}

# ----------------------------------------------------------------------------
# Provider configuration
# ----------------------------------------------------------------------------
# Authentication: uses Azure CLI credentials by default (az login).
# For CI/CD, set ARM_CLIENT_ID, ARM_CLIENT_SECRET, ARM_TENANT_ID,
# ARM_SUBSCRIPTION_ID environment variables instead.
# ----------------------------------------------------------------------------

provider "azurerm" {
  features {}
  subscription_id = var.subscription_id
}

# ----------------------------------------------------------------------------
# Data sources
# ----------------------------------------------------------------------------

data "azurerm_client_config" "current" {}

# ----------------------------------------------------------------------------
# Local values - naming convention
# ----------------------------------------------------------------------------
# Pattern: {workload}-{env}-{resource_abbrev}-{region}-{instance}
# Storage accounts: no hyphens, lowercase only
# ----------------------------------------------------------------------------

locals {
  name_prefix = "${var.workload}-${var.environment}"

  # Identity enumeration who get "Storage Blob Contributor" role
  # 1) current_user - gives current user azure identity permissions on storage level to write to it
  # 2) access_connector - gives the Databricks Access Connector to read/write to ADLS
  storage_blob_contributors = {
    access_connector = azurerm_databricks_access_connector.this.identity[0].principal_id
    current_user     = data.azurerm_client_config.current.object_id
  }

  tags = {
    Environment = var.environment
    Workload    = var.workload
    ManagedBy   = "terraform"
    Project     = "databricks-demos"
  }
}

# ----------------------------------------------------------------------------
# Resource Group
# ----------------------------------------------------------------------------

resource "azurerm_resource_group" "this" {
  name     = "${local.name_prefix}-rg-${var.region_code}"
  location = var.location
  tags     = local.tags
}

# ----------------------------------------------------------------------------
# Azure Databricks Workspace
# ----------------------------------------------------------------------------

resource "azurerm_databricks_workspace" "this" {
  name                          = "${local.name_prefix}-dbw-${var.region_code}"
  resource_group_name           = azurerm_resource_group.this.name
  location                      = azurerm_resource_group.this.location
  sku                           = var.databricks_sku
  managed_resource_group_name   = "${local.name_prefix}-dbw-${var.region_code}-managed-rg"
  public_network_access_enabled = true

  tags = local.tags
}

# ----------------------------------------------------------------------------
# Access Connector for Azure Databricks
# ----------------------------------------------------------------------------
# This is an Azure resource that gives Databricks a Managed Identity.
# Think of it as a "service account" that Databricks uses to talk to
# your Storage Account on behalf of Unity Catalog.
#
# The System-Assigned Managed Identity is created automatically by Azure
# when the Access Connector is provisioned — you don't need to create
# a Service Principal or manage any secrets.
# ----------------------------------------------------------------------------

resource "azurerm_databricks_access_connector" "this" {
  name                = "${local.name_prefix}-dbac-${var.region_code}"
  resource_group_name = azurerm_resource_group.this.name
  location            = azurerm_resource_group.this.location

  identity {
    type = "SystemAssigned"
  }

  tags = local.tags
}

# ----------------------------------------------------------------------------
# Storage Account (for uploading parquet files, external locations, etc.)
# ----------------------------------------------------------------------------
# Naming: no hyphens, no special chars, lowercase + numbers only, 3-24 chars
# Pattern: {workload}{env}st{region}{instance}
# ----------------------------------------------------------------------------

resource "azurerm_storage_account" "this" {
  name                     = "${var.workload}${var.environment}st${var.region_code}"
  resource_group_name      = azurerm_resource_group.this.name
  location                 = azurerm_resource_group.this.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
  account_kind             = "StorageV2"
  is_hns_enabled           = true # Enable hierarchical namespace (Data Lake Storage Gen2)

  tags = local.tags
}

# ----------------------------------------------------------------------------
# RBAC: Grant current user data access to the storage account
# ----------------------------------------------------------------------------

resource "azurerm_role_assignment" "storage_blob_contributor" {
  for_each = local.storage_blob_contributors

  scope                = azurerm_storage_account.this.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = each.value
}

# ----------------------------------------------------------------------------
# Storage containers for landing and raw data (landing zone for parquet files)
# ----------------------------------------------------------------------------

resource "azurerm_storage_container" "landing" {
  name                  = "landing"
  storage_account_id    = azurerm_storage_account.this.id
  container_access_type = "private"
}

resource "azurerm_storage_container" "raw" {
  name                  = "raw"
  storage_account_id    = azurerm_storage_account.this.id
  container_access_type = "private"
}

# ----------------------------------------------------------------------------
# Container for Unity Catalog managed storage (catalog-managed tables, etc.)
# ----------------------------------------------------------------------------

resource "azurerm_storage_container" "unity_catalog" {
  name                  = "unity-catalog"
  storage_account_id    = azurerm_storage_account.this.id
  container_access_type = "private"
}