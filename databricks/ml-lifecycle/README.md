# ML Lifecycle — a Data Engineer's Hands-On Path into ML

A hands-on space for **data engineers who want to learn machine learning** by running
the full ML lifecycle end-to-end on Databricks — not by reading about it.

If you're comfortable with Spark, Delta, Unity Catalog, and Jobs but ML feels like a
separate world, this is for you. Each stage is framed in terms you already know:
*batch inference is just a Spark job with a model UDF; retraining is just a scheduled job.*

## Philosophy

- **One continuous project, not isolated labs.** A single dataset flows through every
  notebook — each stage consumes what the previous one produced. You finish with one
  model taken from raw data all the way to a monitored, automatically-retrained
  deployment.
- **Lifecycle order = folder order.** Walk `00 → 09`. The path *is* the curriculum.
- **A DE lens on every step.** Each notebook opens with "you already do this / here's
  what ML adds," so new concepts anchor to skills you have.
- **Complements Databricks Academy — doesn't copy it.** The official labs teach concepts
  in isolation and do it well. This repo's job is the opposite: connect those concepts
  into one runnable pipeline you own and can extend.

## The lifecycle

| # | Notebook | What you do | DE lens |
|---|----------|-------------|---------|
| 00 | `00_orientation` | Mental model: how ML work differs from data pipelines | — |
| 01 | `01_explore_data` | Pull the source data, profile it | You built the gold layer — now consume it |
| 02 | `02_prepare_data` | Clean, impute, encode, scale, split | Delta transforms + Spark ML pipeline stages |
| 03 | `03_train_and_track` | Train a baseline model, track it with MLflow | New: experiments, runs, metrics |
| 04 | `04_tune_and_evaluate` | Tune with Hyperopt, evaluate and select | New: search spaces, model metrics |
| 05 | `05_register_model` | Register to UC Model Registry, set aliases | Governance you already know, applied to models |
| 06 | `06_batch_inference` | Score at scale with a Spark UDF | Just a Spark job that writes a Delta table |
| 07 | `07_realtime_serving` | Serve the model behind a REST endpoint | New: low-latency online inference |
| 08 | `08_monitor` | Track drift with Lakehouse Monitoring + inference tables | Like data-quality checks, for models |
| 09 | `09_automate_retraining` | Orchestrate + schedule retraining as a Job | Exactly the orchestration you already do |

The bookends (`01`, `06`, `09`) sit in DE comfort zones on purpose — you start and end on
familiar ground, and the genuinely new ML material lives in the middle.

**Optional / advanced:** *Feature Engineering in Unity Catalog* (feature tables with a
primary key, consumed via `FeatureLookup`) is a Databricks-specific layer on top of the
prep in `02`. It's worth learning once the basics click, but it isn't required to run the
lifecycle end-to-end — add it as a later stage when you're ready.

## Setup

1. **Infrastructure.** Stand up the workspace + Unity Catalog with the Terraform in
   [`../../azure`](../../azure). That creates the `lakehouse_sbx` catalog and the
   `landing → raw → refined → curated` medallion schemas.
2. **Import** this folder into your workspace (Repos / Git folder) or open notebooks
   directly.
3. **Cluster.** Attach to a **Databricks Runtime for Machine Learning** — MLflow,
   scikit-learn, Hyperopt, and the Feature Engineering client come preinstalled.
4. **Run in order**, starting at `00_orientation`. Every notebook begins by pulling
   shared settings:
   ```python
   %run ./_common/config
   ```
   That single line defines the catalog, the `ml` schema, table names, the experiment
   path, and the model name — so you never hardcode them per notebook.

## Where the data lives

| Object | Path | Created by |
|--------|------|------------|
| Source data | `lakehouse_sbx.curated.*` | your medallion pipeline (DE side) |
| ML assets (features, training set, predictions) | `lakehouse_sbx.ml.*` | `_common/config` |
| Experiments | `/Shared/ml-lifecycle/...` | `03_train_and_track` |
| Registered model | `lakehouse_sbx.ml.<model>` | `05_register_model` |

## Not sure where to start?

Run `00_orientation` — it lays out the running project, the dataset, and how the ML
lifecycle maps onto the data pipeline mindset you already have.
