# Databricks notebook source
# MAGIC %md
# MAGIC # 01 · Explore the data
# MAGIC
# MAGIC **DE lens:** you built the gold layer — now you consume it. This is EDA: the same
# MAGIC profiling you'd do to validate a curated table, but aimed at "is there signal to
# MAGIC predict the target?"
# MAGIC
# MAGIC **What ML adds:** you look at the *relationship between features and the target*,
# MAGIC not just data quality.
# MAGIC
# MAGIC **Objectives**
# MAGIC - Read the source table from `curated`
# MAGIC - Profile distributions, missing values, correlations
# MAGIC - Confirm the target column and note candidate features
# MAGIC
# MAGIC > **TODO:** point at your source table and explore.

# COMMAND ----------

# MAGIC %run ./_common/config

# COMMAND ----------

# TODO: set your source table (in the curated schema)
SOURCE_TABLE = f"{CATALOG}.{SOURCE_SCHEMA}.<your_table>"

df = spark.table(SOURCE_TABLE)
print(f"rows: {df.count():,}  cols: {len(df.columns)}")
display(df.limit(20))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Profile
# MAGIC `dbutils.data.summarize` gives distributions, null counts, and cardinality fast.

# COMMAND ----------

# TODO: profile the data and inspect the target
# dbutils.data.summarize(df)
