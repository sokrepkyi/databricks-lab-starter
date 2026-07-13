# ============================================================================
# Unity Catalog Objects: Catalog, Schema, and Volume
# ============================================================================
# This file creates the Unity Catalog hierarchy:
#
#   Catalog: lakehouse_sbx
#     └── Schema: landing
#           └── Volume (EXTERNAL): taxi_data  →  abfss://landing@<storage>.dfs.core.windows.net/
#
# After applying, you can access files via the governed Volume path:
#   SELECT * FROM parquet.`/Volumes/lakehouse_sbx/landing/sample_data/taxi_trip/`
#
# Or via abfss:// now that External Locations are configured:
#   SELECT * FROM parquet.`abfss://landing@<storage>.dfs.core.windows.net/sample_data`
# ============================================================================

# ----------------------------------------------------------------------------
# Catalog
# ----------------------------------------------------------------------------
# Top level of the Unity Catalog three-level namespace.
# Naming: underscores are conventional for UC objects (not hyphens),
# because catalog/schema/table names are SQL identifiers.
# ----------------------------------------------------------------------------

resource "databricks_catalog" "this" {
  name    = "${var.workload}_${var.environment}"
  comment = "Catalog for ${var.workload} ${var.environment} environment - managed by Terraform"

  storage_root = format("abfss://%s@%s.dfs.core.windows.net/",
    azurerm_storage_container.unity_catalog.name,
    azurerm_storage_account.this.name
  )

  properties = {
    environment = var.environment
    managed_by  = "terraform"
  }

  depends_on = [databricks_external_location.unity_catalog]
}

# ----------------------------------------------------------------------------
# Schemas (landing, raw)
# ----------------------------------------------------------------------------

resource "databricks_schema" "landing" {
  catalog_name = databricks_catalog.this.name
  name         = "landing"
  comment      = "Schema for landing zone data - managed by Terraform"

  properties = {
    managed_by = "terraform"
  }
}

resource "databricks_schema" "raw" {
  catalog_name = databricks_catalog.this.name
  name         = "raw"
  comment      = "Schema for raw ingested data (delta tables) - managed by Terraform"

  properties = {
    managed_by = "terraform"
  }
}

resource "databricks_schema" "refined" {
  catalog_name = databricks_catalog.this.name
  name         = "refined"
  comment      = "Schema for refined silver data (delta tables) - managed by Terraform"

  properties = {
    managed_by = "terraform"
  }
}

resource "databricks_schema" "curated" {
  catalog_name = databricks_catalog.this.name
  name         = "curated"
  comment      = "Schema for curated gold data (delta tables) - managed by Terraform"

  properties = {
    managed_by = "terraform"
  }
}

# ----------------------------------------------------------------------------
# External Volume - maps the landing container to a Volume path
# ----------------------------------------------------------------------------
# Volume type is EXTERNAL because we're pointing to an existing storage
# location (the landing container) managed by our External Location.
#
# After creation, files are accessible at:
#   /Volumes/lakehouse_sbx/landing/sample_data/<your-files>
#
# This path works everywhere: SQL, Python, serverless, classic clusters.
# ----------------------------------------------------------------------------

resource "databricks_volume" "sample_data" {
  name             = "sample_data"
  catalog_name     = databricks_catalog.this.name
  schema_name      = databricks_schema.landing.name
  volume_type      = "EXTERNAL"
  storage_location = databricks_external_location.landing.url
  comment          = "External volume for sample landing data files - managed by Terraform"

  # depends_on = [ databricks_grants.landing ]
}

# ----------------------------------------------------------------------------
# Grants on catalog and schema
# ----------------------------------------------------------------------------
# resource "databricks_grants" "catalog" {
#   catalog = databricks_catalog.this.name
#
#   grant {
#     principal  = "account users"
#     privileges = ["USE_CATALOG"]
#   }
# }
#
# resource "databricks_grants" "schema_landing" {
#   schema = "${databricks_catalog.this.name}.${databricks_schema.landing.name}"
#
#   grant {
#     principal  = "account users"
#     privileges = ["USE_SCHEMA"]
#   }
# }
#
# resource "databricks_grants" "volume_taxi_data" {
#   volume = "${databricks_catalog.this.name}.${databricks_schema.landing.name}.${databricks_volume.taxi_data.name}"
#
#   grant {
#     principal  = "account users"
#     privileges = ["READ_VOLUME", "WRITE_VOLUME"]
#   }
# }


