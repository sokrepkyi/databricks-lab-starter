# ============================================================================
# Outputs
# ============================================================================

output "resource_group_name" {
  description = "Name of the created resource group"
  value       = azurerm_resource_group.this.name
}

output "databricks_workspace_name" {
  description = "Name of the Databricks workspace"
  value       = azurerm_databricks_workspace.this.name
}

output "databricks_workspace_url" {
  description = "URL to access the Databricks workspace"
  value       = "https://${azurerm_databricks_workspace.this.workspace_url}"
}

output "databricks_workspace_id" {
  description = "Azure resource ID of the Databricks workspace"
  value       = azurerm_databricks_workspace.this.id
}

output "storage_account_name" {
  description = "Name of the storage account"
  value       = azurerm_storage_account.this.name
}

output "storage_account_dfs_endpoint" {
  description = "Data Lake Storage Gen2 (DFS) endpoint for Spark access"
  value       = azurerm_storage_account.this.primary_dfs_endpoint
}

output "naming_summary" {
  description = "Summary of all resource names created"
  value = {
    resource_group  = azurerm_resource_group.this.name
    databricks      = azurerm_databricks_workspace.this.name
    managed_rg      = "${azurerm_databricks_workspace.this.name}-managed-rg"
    storage_account = azurerm_storage_account.this.name
    containers      = ["landing", "raw"]
  }
}

output "external_locations" {
  description = "External location paths registered in Unity Catalog"
  value = {
    unity_catalog = databricks_external_location.unity_catalog.url
    landing = databricks_external_location.landing.url
    # raw     = databricks_external_location.raw.url
  }
}

# output "test_query" {
#   description = "SQL query to test external location access"
#   value       = "SELECT * FROM parquet.`abfss://landing@${azurerm_storage_account.this.name}.dfs.core.windows.net/sample_data/taxi_trip/`"
# }

# output "volume_path" {
#   description = "Volume path for accessing taxi data files"
#   value       = databricks_volume.sample_data.volume_path
# }
#
# output "test_query_via_volume" {
#   description = "SQL query to test Volume access"
#   value       = "SELECT * FROM parquet.`${databricks_volume.sample_data.volume_path}/sample_data/taxi_trip/`"
# }