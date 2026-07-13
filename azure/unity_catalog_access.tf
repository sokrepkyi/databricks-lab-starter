# ============================================================================
# Unity Catalog External Access Configuration
# ============================================================================
# This file creates the chain:
#
#   Azure Side: (@see main.tf)
#     Access Connector (with System-Assigned Managed Identity)
#       → Role Assignment (Storage Blob Data Contributor on our Storage Account)
#
#   Databricks Side:
#     Storage Credential (references the Access Connector)
#       → External Location (maps abfss:// path to the credential)
#         → Grants (permissions for users to read/write files)
#
# After applying, you can query files directly in SQL:
#   SELECT * FROM parquet.`abfss://landing@<storage>.dfs.core.windows.net/sample_data/`
# ============================================================================

# ---- Databricks provider (workspace-level) ---------------------------------
# This provider talks to the Databricks workspace APIs (not Azure ARM).
# It uses your Azure CLI credentials to authenticate to the workspace.
# ----------------------------------------------------------------------------

provider "databricks" {
  host                        = azurerm_databricks_workspace.this.workspace_url
  azure_workspace_resource_id = azurerm_databricks_workspace.this.id
}

# ============================================================================
# DATABRICKS SIDE (Unity Catalog objects)
# ============================================================================

# ----------------------------------------------------------------------------
# Storage Credential
# ----------------------------------------------------------------------------
# This Unity Catalog object registers the Access Connector's Managed Identity
# as a credential that Databricks can use to access storage.
#
# It's the bridge between Azure IAM and Unity Catalog governance.
# Once created, Unity Catalog knows: "when I need to access storage,
# I can use this Managed Identity."
# ----------------------------------------------------------------------------

resource "databricks_storage_credential" "this" {
  name    = "${local.name_prefix}-storage-cred"
  comment = "Managed identity credential for ${azurerm_storage_account.this.name} - managed by Terraform"

  azure_managed_identity {
    access_connector_id = azurerm_databricks_access_connector.this.id
  }

  depends_on = [azurerm_role_assignment.storage_blob_contributor]
}

# ----------------------------------------------------------------------------
# External Location - Landing container
# ----------------------------------------------------------------------------
# An External Location maps a cloud storage path (abfss://...) to a
# Storage Credential. This tells Unity Catalog:
# "This path exists, and here's how to authenticate to it."
#
# After this, any user with the right grants can read/write files at
# this path using SQL, Python, or Scala.
# ----------------------------------------------------------------------------

resource "databricks_external_location" "landing" {
  name    = "landing"
  comment = "Landing zone for raw data ingestion - managed by Terraform"

  url = format("abfss://%s@%s.dfs.core.windows.net/",
    azurerm_storage_container.landing.name,
    azurerm_storage_account.this.name
  )

  credential_name = databricks_storage_credential.this.id

  depends_on = [databricks_storage_credential.this]
}

# ----------------------------------------------------------------------------
# External Location - Unity Catalog managed storage
# ----------------------------------------------------------------------------
# This location is used as the MANAGED LOCATION for the catalog.
# Unity Catalog stores managed table data, schema data, etc. here.
# ----------------------------------------------------------------------------

resource "databricks_external_location" "unity_catalog" {
  name    = "unity-catalog-managed"
  comment = "Managed storage for Unity Catalog - managed by Terraform"

  url = format("abfss://%s@%s.dfs.core.windows.net/",
    azurerm_storage_container.unity_catalog.name,
    azurerm_storage_account.this.name
  )

  credential_name = databricks_storage_credential.this.id

  depends_on = [databricks_storage_credential.this]
}

# ----------------------------------------------------------------------------
# Grants - Allow all workspace users to read files from external locations
# ----------------------------------------------------------------------------
# For a sandbox environment, we grant broad access.
# In production, you'd grant to specific groups instead of
# "account users".
# ----------------------------------------------------------------------------
# resource "databricks_grants" "landing" {
#   external_location = databricks_external_location.landing.id
#
#   grant {
#     principal  = "account users"
#     privileges = ["READ_FILES", "WRITE_FILES", "CREATE_EXTERNAL_TABLE"]
#   }
# }
#
# resource "databricks_grants" "raw" {
#   external_location = databricks_external_location.raw.id
#
#   grant {
#     principal  = "account users"
#     privileges = ["READ_FILES", "WRITE_FILES", "CREATE_EXTERNAL_TABLE"]
#   }
# }
