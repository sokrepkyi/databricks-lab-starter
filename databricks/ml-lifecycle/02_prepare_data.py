# Databricks notebook source
# /// script
# [tool.databricks.environment]
# base_environment = "databricks_ml_v5"
# environment_version = "5"
# ///
# MAGIC %md
# MAGIC # Handling Missing Values — Titanic (PySpark / Databricks)
# MAGIC
# MAGIC In this demo, you will work through a complete data preparation workflow for ML.
# MAGIC
# MAGIC Starting from a raw, noisy dataset, you will progressively clean and transform the data — fixing data types, handling invalid values, addressing missing data, encoding categorical features, and preparing training and test datasets with proper scaling and imputation.
# MAGIC
# MAGIC **Learning Objectives:**
# MAGIC
# MAGIC * Coerce columns to the correct data types based on feature and target requirements.
# MAGIC * Identify and remove invalid or erroneous values in numeric columns.
# MAGIC * Analyze missing data and drop columns or rows based on defined thresholds.
# MAGIC * Impute boolean and string missing values using appropriate default strategies.
# MAGIC * Understand how Spark ML handles categorical missing values using StringIndexer.
# MAGIC * Encode categorical features using a StringIndexer → OneHotEncoder → VectorAssembler pipeline.
# MAGIC * Apply ordered indexing for ordinal categorical features.
# MAGIC * Split the dataset into training and test sets for modeling.
# MAGIC * Standardize numeric features using a scaler fit on the training set only.
# MAGIC * Impute numeric missing values using a strategy fit on the training set to avoid data leakage.
# MAGIC

# COMMAND ----------

# MAGIC %md
# MAGIC **Stages: raw CSV → model-ready data**
# MAGIC
# MAGIC We take the Kaggle Titanic dataset through the full data-preparation pipeline, one
# MAGIC decision at a time. Each stage consumes the output of the stage before it.
# MAGIC
# MAGIC | # | Stage | What happens | Status |
# MAGIC |---|-------|--------------|:------:|
# MAGIC | 1 | Coerce data types | Cast columns to the right types for the features and target | ✅ Done |
# MAGIC | 2 | Explore distribution & outliers | Profile numeric columns; tell genuine errors from real extremes | ✅ Done |
# MAGIC | 3 | Analyze missing data | Drop columns and rows past defined thresholds | ✅ Done |
# MAGIC | 4 | Impute missing values | Triage what remains; route `Age`→8, `Embarked`→7 (nothing imputed eagerly) | ✅ Done |
# MAGIC | 5 | Transform & engineer | `Fare`→log, `FamilySize` bins, drop ID/free-text columns | 🚧 Next |
# MAGIC | 6 | Train/test split | The pivot — nothing data-derived may be fit before this point | ⬜ Planned |
# MAGIC | 7 | Encode categoricals | `StringIndexer` → `OneHotEncoder` (ordered index for ordinals) | ⬜ Planned |
# MAGIC | 8 | Impute & scale on train only | Median `Imputer`, `StandardScaler`, `VectorAssembler` fit on train | ⬜ Planned |
# MAGIC | 9 | Persist model-ready data | Write train/test + save the fitted pipeline for `03_train_and_track` | ⬜ Planned |
# MAGIC
# MAGIC > **The spine of this notebook is avoiding data leakage:** constant fills (stage 4)
# MAGIC > are safe before the split, but anything computed *from* the data — median age,
# MAGIC > scaler statistics — must be fit on the training set only, **after** stage 6.
# MAGIC
# MAGIC ---

# COMMAND ----------

# MAGIC %md
# MAGIC ### 1. Load & Coerce / Fix Data Types
# MAGIC
# MAGIC Even when Spark infers a schema, some columns may land in the wrong type. Correcting data types improves memory efficiency and ensures compatibility with Spark ML estimators.

# COMMAND ----------

# DBTITLE 1,Load Titanic Dataset
kaggle_titanic_file_path = "/Volumes/lakehouse_sbx/landing/ml_data/kaggle/titanic/train.csv"

titanic_df = spark.read.csv(
    kaggle_titanic_file_path, 
    header=True,
    inferSchema=True
)

display(titanic_df)

# COMMAND ----------

# DBTITLE 1,Col Survived to Boolean
from pyspark.sql.functions import col

binary_columns = ["Survived"]

for column in binary_columns:
    titanic_df = titanic_df.withColumn(column, col(column).cast("boolean"))

titanic_df.select(*binary_columns).printSchema()

# COMMAND ----------

# DBTITLE 1,Col PassengerId to Long
titanic_df = titanic_df.selectExpr("* except(PassengerId)", "cast(PassengerId as long) PassengerId")
titanic_df.select("PassengerId").printSchema()

# COMMAND ----------

# MAGIC %md
# MAGIC ### 2. Explore Data Distribution & Identify Outliers
# MAGIC
# MAGIC Outliers can distort model training and statistical summaries.
# MAGIC

# COMMAND ----------

def iqr_bounds(series, k=1.5):
    """
    Return the lower/upper fences for the classic 1.5*IQR rule.
    Robust to outliers because it uses quartiles, not the mean.
    """
    q1, q3 = series.quantile([0.25, 0.75])
    iqr = q3 - q1
    
    return q1 - (k * iqr), q3 + (k * iqr)


def zscore_outliers(series, thresh=3.0):
    """
    Flag points more than `thresh` std devs from the mean.
    WARNING: mean & std are themselves pulled by outliers, so this is
    less reliable than IQR on skewed data. Shown here for comparison.
    """
    z = (series - series.mean()) / series.std()
    return series[z.abs() > thresh]


def detect_report(frame, cols):
    for c in cols:
        s = frame[c].dropna()
        lo, hi = iqr_bounds(s)
        iqr_out = s[(s < lo) | (s > hi)]
        z_out = zscore_outliers(s)
        print(
            f"{c:6s} | skew={s.skew():5.2f} | "
            f"IQR flags {len(iqr_out):3d} ({len(iqr_out)/len(s)*100:4.1f}%) "
            f"bounds=[{lo:7.2f},{hi:7.2f}] | z>3 flags {len(z_out):3d}"
        )

# COMMAND ----------

titanic_df.printSchema()

# COMMAND ----------

# Collect once to the driver and reuse across the outlier cells below.
# toPandas() pulls the whole frame to the driver — fine for Titanic's ~900 rows,
# but on a large table you'd sample or aggregate in Spark instead.
NUM_COLS = ["Age", "SibSp", "Parch", "Fare"]
pdf = titanic_df.toPandas()

print("=== DETECTION ===")
detect_report(pdf, NUM_COLS)

# COMMAND ----------

# MAGIC %md
# MAGIC **Skewness Visual Representation**

# COMMAND ----------

# DBTITLE 1,Skew Distribution of Numeric Features
import matplotlib.pyplot as plt
import seaborn as sns

# Reuse NUM_COLS and the single `pdf` collected in the detection cell above.
fig, axes = plt.subplots(2, 2, figsize=(12, 8))
axes = axes.flatten()

for i, col in enumerate(NUM_COLS):
    ax = axes[i]
    series = pdf[col].dropna()
    skew_val = series.skew()

    sns.histplot(series, kde=True, ax=ax, color="steelblue", edgecolor="white", stat="density")
    ax.axvline(series.mean(), color="red", linestyle="--", label=f"Mean = {series.mean():.2f}")
    ax.axvline(series.median(), color="green", linestyle="-", label=f"Median = {series.median():.2f}")
    ax.set_title(f"{col}  |  skew = {skew_val:.2f}", fontsize=12)
    ax.set_xlabel(col)
    ax.set_ylabel("Density")
    ax.legend(fontsize=9)

plt.suptitle("Skew & Distribution of Numeric Features", fontsize=14, y=1.01)
plt.tight_layout()
plt.show()

# COMMAND ----------

# MAGIC %md
# MAGIC
# MAGIC | Column | Skew | IQR Flags | What's Going On |
# MAGIC |--------|-----:|-------------:|-----------------|
# MAGIC | **Age** | 0.39 | 11 (1.5%) | Well-behaved distribution. The detected outliers are simply genuinely old passengers (maximum age = 80), not erroneous values. Leave as is. |
# MAGIC | **SibSp** | 3.70 | 46 (5.2%) | Discrete count feature where most passengers have a value of 0. The skew is expected due to the nature of the data. Leave as is. |
# MAGIC | **Parch** | 2.75 | 213 (23.9%) | High percentage of IQR outliers caused by a highly discrete distribution concentrated at 0 rather than true anomalies. Do not remove outliers. Treat as a discrete count feature. |
# MAGIC | **Fare** | 4.791 | 116 (13.0%) | Strong right-skewed distribution. A few passengers paid exceptionally high fares (maximum = 512) while the median fare is only about 14. Consider applying a log transformation if the model benefits from a more normalized distribution. |
# MAGIC
# MAGIC ---
# MAGIC The most valuable lessons here are the two counterintuitive ones:
# MAGIC
# MAGIC 1. **Outliers ≠ errors.** Those three passengers who paid £512 weren't data-entry mistakes — they were first-class passengers on a shared group ticket (all survived). On Titanic, essentially every extreme value is a real person. That's why **deleting** outliers is the wrong default here; you'd throw away 116 real passengers and bias your model. Removal is only for values you're confident are genuine errors.
# MAGIC
# MAGIC 2. **The IQR rule breaks on count columns.** Look at Parch: it flagged 24% of the data as outliers. That's because most passengers have Parch = 0, so Q1 = Q3 = 0 and the "fence" collapses to [0, 0] — meaning any nonzero value gets flagged. That's not 24% bad data; it's a sign IQR is the wrong tool for zero-inflated counts. For SibSp/Parch you'd bin them instead (e.g. `FamilySize = SibSp + Parch + 1`, then group into Alone / Small / Large). 
# MAGIC
# MAGIC
# MAGIC ---
# MAGIC For Fare, comparing the handling options shows the tradeoffs clearly. The skew of 4.79 drops to:
# MAGIC
# MAGIC * log transform → 0.39 (best — compresses the tail, keeps every row, log1p safely handles the 15 passengers who paid £0)
# MAGIC * cap at 1.5×IQR → 1.08 (touches 116 rows, fairly aggressive)
# MAGIC * cap at 99th percentile → 3.11 (gentle, only touches 9 rows)

# COMMAND ----------

# MAGIC %md
# MAGIC One thing that matters more than any of this: your model. Tree-based models (RandomForest, XGBoost) are insensitive to monotonic outliers, so you can often skip Fare handling entirely for them. Distance- and linear-based models (kNN, logistic regression, SVM) genuinely care — for those, log-transform or scale first. So "do I need to handle outliers?" partly depends on the algorithm, not just the data.
# MAGIC
# MAGIC The script runs top to bottom and pulls the data itself, so you can tweak thresholds (try changing k=1.5 to 3.0 in iqr_bounds, or the percentile cap) and watch the flagged counts and skew move.
# MAGIC
# MAGIC One more thing before we move on: Titanic's missing values (177 missing Ages, ~77% missing Cabin) will affect your models more than its outliers will — which is exactly where we head next.

# COMMAND ----------

# MAGIC %md
# MAGIC **Exploring `Fare` Distribution**

# COMMAND ----------

# ---------------------------------------------------------------------------
# 2. UNDERSTAND before you act  (reuse the `pdf` collected above)
# ---------------------------------------------------------------------------
print("\n=== CONTEXT CHECK: the extreme fares ===")
print(pdf.nlargest(5, "Fare")[["Name", "Pclass", "Fare", "Survived"]].to_string(index=False))

print(f"\nPassengers with Fare == 0: {(pdf['Fare'] == 0).sum()}")

# COMMAND ----------

# MAGIC %md
# MAGIC The 512.33 fares are three 1st-class passengers on the same ticket (a group booking split isn't applied) — real, not a typo. The 15 Fare==0 rows are likely crew / employees / free passage: arguably a *different* population, and a candidate to treat as missing rather than "cheap ticket".

# COMMAND ----------

# MAGIC %md
# MAGIC **Stage 2 takeaways**
# MAGIC
# MAGIC * **Fare** → `log1p` transform (skew 4.79 → ~0.39). The one column that really benefits from handling — done in Stage 5.
# MAGIC * **Age** → leave the outliers; they're genuinely old passengers. Fix the *missing* 177 values instead (Stage 8).
# MAGIC * **SibSp / Parch** → don't outlier-handle counts with IQR. Consider binning: `FamilySize = SibSp + Parch + 1` → Alone / Small / Large (Stage 5).
# MAGIC * **Model matters:** tree models (RandomForest, XGBoost) shrug off monotonic outliers, so you often skip Fare capping for them. Distance/linear models (kNN, logistic regression, SVM) care — log-transform or scale first.

# COMMAND ----------

# MAGIC %md
# MAGIC ### 3. Analyze missing data
# MAGIC
# MAGIC Missing data is one of the most common challenges in real-world ML datasets. Our approach:
# MAGIC 1. **Identify** which columns have missing values and how many. 
# MAGIC 2. **Drop columns** with more than 60% missing data - they carry too little signal to be useful. 
# MAGIC 3. **Drop rows** where more than 80% of fields are null - these rows add little to model training.   
# MAGIC 4. **Impute** remaining missing values with appropriate defaults.
# MAGIC
# MAGIC

# COMMAND ----------

from pyspark.sql.functions import (
    col,
    when, 
    count,
    concat_ws,
    collect_list,
    sum,
    length,
    trim,
    lower
)


def calculate_missing(input_df, show=True):
    """
    Helper function to calculate and display missing data per column.
    """
    missing_df_ = input_df.agg(
        *[
            sum(
                when(
                    col(c).isNull()
                    | (length(trim(col(c).cast("string"))) == 0)
                    | lower(trim(col(c).cast("string"))).isin(["none", "null"]), 1, 
                ).otherwise(0)
            ).alias(c)
            for c in input_df.columns
        ]
    )

    def TransposeDF(df, columns, pivotCol):
        """Helper function to transpose spark dataframe"""
        columnsValue = list(
            map(lambda x: str("'") + str(x) + str("',") + str(x), columns)
        )
        stackCols = ",".join(x for x in columnsValue)

        df_1 = df.selectExpr(
            pivotCol, "stack(" + str(len(columns)) + "," + stackCols + ")"
        ).select(pivotCol, "col0", "col1")

        final_df = (
            df_1.groupBy("col0")
            .pivot(pivotCol)
            .agg(concat_ws("", collect_list(col("col1"))))
            .withColumnRenamed("col0", pivotCol)
        )
        return final_df
     

    missing_df_out_T = TransposeDF(
        spark.createDataFrame([{"Column": "Number of Missing Values"}]).join(missing_df_),
        missing_df_.columns,
        "Column",
    ).withColumn(
        "Number of Missing Values", col("Number of Missing Values").cast("long")
    )

    if show:
        display(missing_df_out_T.orderBy("Number of Missing Values", ascending=False))
    
    return missing_df_out_T


missing_df = calculate_missing(titanic_df)

# COMMAND ----------

# MAGIC %md
# MAGIC **Drop columns with more than 60% missing data**

# COMMAND ----------

per_thresh = 0.6  # Drop a column if it is at least 60% missing

N = titanic_df.count()
to_drop_missing = [
    x.asDict()['Column']
    for x in missing_df.select("Column").where(col("Number of Missing Values") / N >= per_thresh).collect()
]

print(f"Dropping columns {to_drop_missing} for having >= {per_thresh * 100:.0f}% missing data")

# Apply the drop and confirm the resulting schema.
titanic_df = titanic_df.drop(*to_drop_missing)
print(f"Columns remaining ({len(titanic_df.columns)}): {titanic_df.columns}")
display(titanic_df.limit(10))

# COMMAND ----------

# MAGIC %md
# MAGIC **Drop rows where most fields are missing**
# MAGIC
# MAGIC Rows with more than 80% of their fields missing carry almost no signal, so we drop them with `.na.drop(thresh=...)`.
# MAGIC
# MAGIC On Titanic this removes essentially nothing — passengers have most of their fields populated — and that's the point: the rule is a cheap, defensive guard that matters far more on wide, sparse tables. Crucially, it **keeps** the 177 rows with a missing `Age`, which we impute in the next stage rather than throw away.

# COMMAND ----------

import math

# "Drop rows where MORE than 80% of fields are null" == keep any row that still has
# at least 20% of its columns populated. na.drop(thresh=k) keeps rows with >= k
# non-null values, so we translate the 80%-null rule into a minimum non-null count.
row_null_thresh = 0.80
n_cols = len(titanic_df.columns)
min_non_null = math.ceil(n_cols * (1 - row_null_thresh))

titanic_no_missing_df = titanic_df.na.drop(thresh=min_non_null)

print(f"Keeping rows with >= {min_non_null} of {n_cols} columns populated")
print(f"Count - Before row drop: {titanic_df.count()} / After: {titanic_no_missing_df.count()}")


# COMMAND ----------

# MAGIC %md
# MAGIC ### 4. Impute Missing Values
# MAGIC
# MAGIC Imputation fills the gaps that survived Stage 3. But *when* you fill matters as much
# MAGIC as *how*: anything computed **from the data** (a median, a most-frequent category) is
# MAGIC a statistic that can leak test information into training if you fit it before the
# MAGIC split. So Stage 4's real job here is **triage** — decide what to fill now, and what
# MAGIC to route to a later, leakage-safe stage.
# MAGIC
# MAGIC * **Safe now (deterministic):** constant/sentinel fills that don't look at the data.
# MAGIC * **Defer to Stage 8 (post-split):** statistic-based numeric fills (median/mean).
# MAGIC * **Defer to Stage 7 (encoding):** categorical nulls handled as their own category.

# COMMAND ----------

# What is STILL missing after the Stage 3 drops?
# (calculate_missing is dataset-agnostic — reuse it on the post-drop frame.)
_ = calculate_missing(titanic_no_missing_df)

# COMMAND ----------

# MAGIC %md
# MAGIC **Routing the remaining gaps**
# MAGIC
# MAGIC After dropping `Cabin`, only two columns still have nulls — and neither should be
# MAGIC filled here:
# MAGIC
# MAGIC | Column | Missing | Strategy | Handled in |
# MAGIC |--------|--------:|----------|:----------:|
# MAGIC | `Age` | 177 | median, fit on the **training split only** | Stage 8 |
# MAGIC | `Embarked` | 2 | keep null as its own category (`StringIndexer(handleInvalid="keep")`) | Stage 7 |
# MAGIC
# MAGIC `Age` is a statistic (median) → filling it now would leak. `Embarked` is cleaner to
# MAGIC handle as an encoder step than as an eager string fill. **So for Titanic, Stage 4
# MAGIC imputes nothing** — it just documents the plan and passes the data through.

# COMMAND ----------

# MAGIC %md
# MAGIC #### Reference: imputation techniques (not needed for Titanic)
# MAGIC
# MAGIC "Impute nothing" is the right call *for this dataset* — but it helps to see the
# MAGIC toolbox you're choosing not to use, and why each option loses here. The next cell
# MAGIC runs each technique on a **throwaway copy** so the real pipeline stays untouched.
# MAGIC
# MAGIC | Technique | What it does | Why Titanic doesn't need it |
# MAGIC |-----------|--------------|-----------------------------|
# MAGIC | **Constant / sentinel** | Fill nulls with a fixed value (`"Unknown"`, `-1`) | Works for `Embarked`, but `StringIndexer` expresses the same idea as a real category (Stage 7) |
# MAGIC | **Mode (most frequent)** | Fill categoricals with the top value | It's a statistic → belongs after the split; only 2 `Embarked` nulls, not worth the leakage risk |
# MAGIC | **Median / mean** (`Imputer`) | Fill numerics with a fitted statistic | Correct for `Age` — but must be fit on train only, so it lives in Stage 8 |
# MAGIC | **Model-based** (kNN / iterative) | Predict the missing value from other columns | Overkill for 2 columns; adds fragility and compute for no measurable gain |
# MAGIC
# MAGIC The categorical null-handling that used to be described here (treating null as its own
# MAGIC category via `StringIndexer(handleInvalid="keep")`) is exactly the `Embarked` route —
# MAGIC and it now lives where it belongs, in **Stage 7**.

# COMMAND ----------

# ---------------------------------------------------------------------------
# TECHNIQUE DEMO — runs on a THROWAWAY copy, never fed into the pipeline.
# Shows how each fill *would* look; the real pipeline defers these (Stages 7 & 8).
# ---------------------------------------------------------------------------
from pyspark.sql import functions as F
from pyspark.ml.feature import Imputer

demo_df = titanic_no_missing_df  # a reference for illustration only

# 1) Constant / sentinel — deterministic, leakage-safe, but StringIndexer does this better
demo_const = demo_df.na.fill({"Embarked": "Unknown"})

# 2) Mode — the most frequent port. NOTE: this reads the data, so doing it pre-split leaks.
mode_row = (
    demo_df.where(F.col("Embarked").isNotNull())
    .groupBy("Embarked").count()
    .orderBy(F.desc("count"))
    .first()
)
embarked_mode = mode_row["Embarked"] if mode_row else None
demo_mode = demo_df.na.fill({"Embarked": embarked_mode})

# 3) Median via Spark ML Imputer — the CORRECT tool for Age, shown here fit on the whole
#    frame for illustration. The real one is fit on the TRAINING split in Stage 8.
demo_imputer = Imputer(strategy="median", inputCols=["Age"], outputCols=["Age_imputed"])
demo_age = demo_imputer.fit(demo_df).transform(demo_df)

print(f"Embarked mode = {embarked_mode!r}")
print("Constant-fill nulls left in Embarked:", demo_const.where(F.col("Embarked").isNull()).count())
print("Median-imputed nulls left in Age    :", demo_age.where(F.col("Age_imputed").isNull()).count())
print("\nDemo frames above are discarded — the pipeline frame is untouched.")

# COMMAND ----------

# MAGIC %md
# MAGIC **Stage 4 output**
# MAGIC
# MAGIC Nothing was imputed, so Stage 4 is a pass-through: we simply carry the post-drop
# MAGIC frame forward under a clear name for the next stages.

# COMMAND ----------

# Stage 4 handoff: no eager imputation for Titanic — pass the data through unchanged.
titanic_imputed_df = titanic_no_missing_df
print(f"Stage 4 output rows: {titanic_imputed_df.count()}, cols: {len(titanic_imputed_df.columns)}")

# COMMAND ----------

# MAGIC %md
# MAGIC ### 5. Transform & Engineer Features  🚧 *Next branch*
# MAGIC
# MAGIC This is where the Stage 2 outlier analysis turns into features. Planned work:
# MAGIC
# MAGIC * **`Fare` → `log1p`** — tame the 4.79 skew (drops to ~0.39) without dropping rows.
# MAGIC * **`FamilySize = SibSp + Parch + 1`**, then bin into Alone / Small / Large.
# MAGIC * **Drop ID / free-text columns** with no learnable signal (`PassengerId`, `Name`, `Ticket`).
# MAGIC
# MAGIC The pandas/NumPy sketch that used to live in Stage 4 has been rewritten as the Spark
# MAGIC TODO below so it runs on the distributed frame.

# COMMAND ----------

# TODO (Stage 5): implement on titanic_imputed_df, in Spark (no toPandas / NumPy).
# from pyspark.sql import functions as F
#
# titanic_features_df = (
#     titanic_imputed_df
#     .withColumn("Fare_log", F.log1p(F.col("Fare")))            # skew 4.79 -> ~0.39
#     .withColumn("FamilySize", F.col("SibSp") + F.col("Parch") + F.lit(1))
#     # .withColumn("FamilyBucket", F.when(F.col("FamilySize") == 1, "Alone")...)
#     # .drop("PassengerId", "Name", "Ticket")
# )
