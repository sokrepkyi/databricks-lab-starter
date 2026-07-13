# Databricks Demos - Terraform Infrastructure

This Terraform project creates an Azure Databricks workspace with a Storage Account
for the `databricks-demos` GitHub project.

## Naming Convention

Follows Microsoft Cloud Adoption Framework (CAF):

```
{workload}-{environment}-{resource_type}-{region}-{instance}
```

- **Workload:** `lakehouse`
- **Environment:** `sbx` (sandbox), `dev`, `tst`, `stg`, `prd`
- **Resource type:** Microsoft CAF abbreviations (`rg`, `dbw`, `st`, `kv`)
- **Region:** Short code (`eus` = East US, `weu` = West Europe)
- **Instance:** `01`, `02`, etc.

Exception: Storage Account names cannot contain hyphens, so the pattern
becomes `{workload}{env}st{region}{instance}`.


## Resources Created

| Resource | Name | Purpose |
|----------|------|---------|
| Resource Group | `lakehouse-sbx-rg-eus-01` | Container for all resources |
| Databricks Workspace | `lakehouse-sbx-dbw-eus-01` | Spark workspace (Premium) |
| Managed Resource Group | `lakehouse-sbx-dbw-eus-01-managed-rg` | Databricks-managed infra |
| Storage Account | `lakehousesbxsteus01` | Data Lake Gen2 for parquet files |
| Containers | `landing`, `raw` | Blob containers for data |

## Prerequisites

### 1. Install Azure CLI

**macOS:**

```bash
brew install azure-cli
```

### 2. Install Terraform

**macOS:**

```bash
brew tap hashicorp/tap
brew install hashicorp/tap/terraform
```

### 3. Verify installations

```bash
az version
terraform -version
```

## Quick Start

```bash
# 1. Log into Azure
az login

# 2. Set your subscription (if you have multiple)
az account set --subscription "YOUR-SUBSCRIPTION-NAME-OR-ID"

# 3. Verify you're on the right subscription
az account show --query "{name:name, id:id}" -o table

# 4. Copy the example tfvars and fill in your subscription ID
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars -> replace subscription_id

# 5. Initialize Terraform (downloads providers)
terraform init

# 6. Preview what will be created
terraform plan

# 7. Create the resources (type 'yes' when prompted)
terraform apply

# 8. After apply, note the outputs:
#    - databricks_workspace_url  -> open this in your browser
#    - storage_account_name      -> use this for uploading parquet files
```

## After Deployment

### Upload parquet files to the storage account
```bash
# Upload taxi trip data for incremental loading demos
az storage blob upload-batch \
  --account-name lakehousesbxsteus01 \
  --destination landing \
  --source ./data/ \
  --pattern "*.parquet" \
  --auth-mode login
```

### Access Databricks
Open the URL from the `databricks_workspace_url` output in your browser.
You'll be logged in automatically via your Azure AD credentials.

## Tear Down

When you're done experimenting:
```bash
terraform destroy
```

## File Structure

```
terraform/
├── main.tf                   # Resources: RG, Databricks, Storage
├── variables.tf              # Input variable definitions
├── outputs.tf                # Output values after apply
├── terraform.tfvars.example  # Example values (safe to commit)
├── terraform.tfvars          # Your actual values (git-ignored)
├── .gitignore                # Ignores state files and secrets
└── README.md                 # This file
```


