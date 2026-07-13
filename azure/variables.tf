# ============================================================================
# Variables
# ============================================================================

variable "subscription_id" {
  description = "Azure subscription ID. Find it with: az account show --query id -o tsv"
  type        = string
}

variable "workload" {
  description = "Workload or project name (lowercase, no special chars)"
  type        = string
  default     = "lakehouse"

  validation {
    condition     = can(regex("^[a-z0-9]+$", var.workload))
    error_message = "Workload must be lowercase alphanumeric only (used in storage account names)."
  }
}

variable "environment" {
  description = "Environment abbreviation: sbx, dev, tst, stg, prd"
  type        = string
  default     = "sbx"

  validation {
    condition     = contains(["sbx", "dev", "tst", "stg", "prd"], var.environment)
    error_message = "Environment must be one of: sbx, dev, tst, stg, prd."
  }
}

variable "location" {
  description = "Azure region for all resources"
  type        = string
  default     = "eastus"
}

variable "region_code" {
  description = "Short region code for naming (eus, eus2, wus, weu, neu, etc.)"
  type        = string
  default     = "eus"
}

variable "databricks_sku" {
  description = "Databricks workspace SKU: standard, premium, or trial"
  type        = string
  default     = "premium"

  validation {
    condition     = contains(["standard", "premium", "trial"], var.databricks_sku)
    error_message = "SKU must be standard, premium, or trial."
  }
}
