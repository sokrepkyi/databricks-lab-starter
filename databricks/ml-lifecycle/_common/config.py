# Databricks notebook source
# MAGIC %md
# MAGIC # Shared config for the ML lifecycle
# MAGIC
# MAGIC Every stage notebook pulls these settings with `%run ./_common/config` so names
# MAGIC are defined once. Edit here, not in each notebook.
# MAGIC
# MAGIC Keys off the Unity Catalog objects created by the Terraform stack in `../../azure`.

# COMMAND ----------

# ---- Catalog & schemas -----------------------------------------------------
CATALOG = "lakehouse_sbx"          # {workload}_{environment} from the Terraform stack
SOURCE_SCHEMA = "curated"          # gold layer the DE side produces — ML reads from here
ML_SCHEMA = "ml"                   # everything ML writes lives here

# ---- Tables ----------------------------------------------------------------
TRAINING_TABLE = f"{CATALOG}.{ML_SCHEMA}.training_set"
FEATURE_TABLE = f"{CATALOG}.{ML_SCHEMA}.features"
PREDICTIONS_TABLE = f"{CATALOG}.{ML_SCHEMA}.predictions"

# ---- ML assets -------------------------------------------------------------
EXPERIMENT = "/Shared/ml-lifecycle/experiment"
MODEL_NAME = f"{CATALOG}.{ML_SCHEMA}.model"          # three-level UC model name
SERVING_ENDPOINT = "ml-lifecycle"

# ---- Target column (single running project) --------------------------------
# TODO: set this once you've chosen your source table / prediction target.
TARGET_COL = "target"

# COMMAND ----------

# Ensure the ML schema exists so later stages can write to it.
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CATALOG}.{ML_SCHEMA}")

print(f"catalog          : {CATALOG}")
print(f"source schema    : {SOURCE_SCHEMA}")
print(f"ml schema        : {CATALOG}.{ML_SCHEMA}")
print(f"model name       : {MODEL_NAME}")
print(f"experiment       : {EXPERIMENT}")
