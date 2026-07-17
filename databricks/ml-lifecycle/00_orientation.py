# Databricks notebook source
# MAGIC %md
# MAGIC # 00 · Orientation — from data pipelines to ML
# MAGIC
# MAGIC **Start here.** This notebook has no code to fill in — it's the map.
# MAGIC
# MAGIC ## The mental shift
# MAGIC As a data engineer you build **deterministic** pipelines: same input → same output,
# MAGIC and "correct" is well defined. ML adds three things that are new:
# MAGIC
# MAGIC | Data engineering | Machine learning |
# MAGIC |---|---|
# MAGIC | Transform data with known rules | **Learn** rules from data |
# MAGIC | Correctness = matches spec | Correctness = **metric** on held-out data |
# MAGIC | Deploy code | Deploy code **+ a trained model artifact** |
# MAGIC | Monitor data quality | Monitor data quality **+ model drift** |
# MAGIC
# MAGIC Most of the lifecycle, though, is data engineering you already do: reading tables,
# MAGIC writing Delta, running Spark jobs, orchestrating with Jobs.
# MAGIC
# MAGIC ## The running project
# MAGIC We take **one dataset** from the `curated` schema all the way to a monitored,
# MAGIC auto-retrained deployment. Each notebook consumes the previous one's output:
# MAGIC
# MAGIC ```
# MAGIC curated table → features → training set → model → registered model
# MAGIC              → batch predictions / serving endpoint → monitoring → retraining
# MAGIC ```
# MAGIC
# MAGIC ## Before you continue
# MAGIC - Pick your source table in `lakehouse_sbx.curated` and set `TARGET_COL` in
# MAGIC   `_common/config`. (No curated data yet? Any Delta table with a column worth
# MAGIC   predicting works — even a public sample loaded into `curated`.)
# MAGIC - Then run `01_explore_data`.

# COMMAND ----------

# MAGIC %run ./_common/config

# COMMAND ----------

# Confirm you can reach the source schema before starting.
display(spark.sql(f"SHOW TABLES IN {CATALOG}.{SOURCE_SCHEMA}"))
