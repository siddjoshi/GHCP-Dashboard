# GHCP Dashboard - Setup Guide

This guide provides step-by-step instructions for setting up and deploying the Multi-Enterprise GitHub & Copilot Analytics Dashboard.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Initial Setup](#initial-setup)
3. [Configuration](#configuration)
4. [Storage Backend Setup](#storage-backend-setup)
5. [Running the ETL Pipeline](#running-the-etl-pipeline)
6. [Power BI Setup](#power-bi-setup)
7. [GitHub Actions Automation](#github-actions-automation)
8. [Verification](#verification)

## Prerequisites

### Required Software
- Python 3.11 or higher
- pip (Python package manager)
- Git
- Access to one or more GitHub Enterprise Cloud instances
- One of the following storage backends:
  - Local filesystem (for testing)
  - Azure Data Lake Storage (ADLS)
  - Amazon S3
- Power BI Desktop (for report development)
- Power BI Service (for production deployment)

### Required Permissions

#### GitHub Permissions
You need a GitHub Personal Access Token (PAT) or GitHub App with the following scopes for each enterprise:

**For Copilot Analytics:**
- `copilot` - Read Copilot usage metrics and seat assignments

**For Full GHEC + GHAS Analytics:**
- `admin:enterprise` - Read enterprise data
- `admin:org` - Read organization data
- `repo` - Read repository data
- `read:org` - Read organization membership
- `security_events` - Read security alerts

#### Azure Permissions (if using ADLS)
- Storage Blob Data Contributor role on the storage account or container
- Access to Azure Key Vault (recommended for connection strings)

#### AWS Permissions (if using S3)
- `s3:PutObject` permission on the target bucket
- IAM credentials or role with appropriate S3 access

## Initial Setup

### 1. Clone the Repository

```bash
git clone https://github.com/siddjoshi/GHCP-Dashboard.git
cd GHCP-Dashboard
```

### 2. Install Python Dependencies

```bash
# Install production dependencies
pip install -r etl/requirements.txt

# For development/testing, also install test dependencies
pip install -r requirements-test.txt
```

This will install all required packages:
- `requests` - HTTP client for GitHub API
- `pandas` - Data manipulation and transformation
- `tenacity` - Retry logic with exponential backoff
- `python-dateutil` - Date parsing utilities
- `azure-storage-blob` - Azure storage client (if using ADLS)
- `boto3` - AWS SDK (if using S3)
- `pyyaml` - YAML parsing

**Test dependencies** (requirements-test.txt):
- `pytest` - Testing framework
- `pytest-mock` - Mocking support
- `responses` - HTTP request mocking

### 3. Verify Installation

```bash
python -m pytest tests/ -v
```

All tests should pass. If you see failures, check that all dependencies are properly installed.

## Configuration

### 1. Configure Enterprises

Copy and edit the enterprises configuration:

```bash
cp config/enterprises.json config/my-enterprises.json
```

Edit `config/my-enterprises.json`:

```json
[
  {
    "slug": "your-enterprise-slug",
    "api_url": "https://api.github.com",
    "type": "ghec",
    "org_allow": ["*"],
    "org_deny": []
  }
]
```

**Configuration Fields:**
- `slug`: Your GitHub Enterprise slug (find in enterprise URL)
- `api_url`: GitHub API endpoint (usually `https://api.github.com`)
- `type`: Either `"ghec"` (full analytics) or `"copilot-only"` (Copilot metrics only)
- `org_allow`: List of organizations to include, or `["*"]` for all
- `org_deny`: List of organizations to explicitly exclude

### 2. Configure Secrets

**DO NOT use the example secrets file in production!**

Create a secrets file:

```bash
cp config/secrets.example.json config/secrets.json
```

⚠️ **Important**: `config/secrets.json` is in `.gitignore` and should never be committed to version control.

Edit `config/secrets.json`:

```json
{
  "ent_tokens": {
    "your-enterprise-slug": "ghp_YourActualTokenHere"
  },
  "storage": {
    "backend": "local",
    "conn_str": "",
    "container": "github-raw",
    "s3_bucket": ""
  }
}
```

**Creating GitHub Personal Access Tokens:**

1. Go to GitHub.com → Settings → Developer settings → Personal access tokens → Fine-grained tokens
2. Click "Generate new token"
3. Set resource owner to your enterprise
4. Select required scopes (see Prerequisites)
5. Copy the token and add to `secrets.json`

**Security Best Practice**: For production, use GitHub Apps instead of PATs:
- More granular permissions
- Automated credential rotation
- Better audit trail
- See `docs/SECURITY.md` for details

### 3. Configure Organization Mappings (Optional)

Edit `config/org-mappings.json` to map technical organization names to business units:

```json
{
  "your-enterprise-slug": {
    "payments-team": "Payments Division",
    "platform-team": "Platform Engineering",
    "mobile-team": "Mobile Apps"
  }
}
```

This mapping will be used in Power BI for more readable reporting.

### 4. Validate Configuration

Run the configuration validator:

```bash
python scripts/validate_config.py
```

Fix any errors before proceeding.

## Storage Backend Setup

Choose one of the following storage backends:

### Option 1: Local Storage (Testing Only)

No additional setup required. Data will be stored in the repository directory.

```json
{
  "storage": {
    "backend": "local"
  }
}
```

⚠️ **Not recommended for production** - data is not persisted, no redundancy, limited scalability.

### Option 2: Azure Data Lake Storage (Recommended for Azure)

**Setup Steps:**

1. Create an Azure Storage Account:
```bash
az storage account create \
  --name ghcpdashboardsa \
  --resource-group my-rg \
  --location eastus \
  --sku Standard_LRS
```

2. Create a container:
```bash
az storage container create \
  --name github-raw \
  --account-name ghcpdashboardsa
```

3. Get the connection string:
```bash
az storage account show-connection-string \
  --name ghcpdashboardsa \
  --resource-group my-rg \
  --output tsv
```

4. Update `secrets.json`:
```json
{
  "storage": {
    "backend": "adls",
    "conn_str": "DefaultEndpointsProtocol=https;AccountName=...",
    "container": "github-raw"
  }
}
```

**Using Azure Key Vault (Recommended):**

```bash
# Store connection string in Key Vault
az keyvault secret set \
  --vault-name my-keyvault \
  --name storage-conn-str \
  --value "DefaultEndpointsProtocol=..."

# Reference in code (requires Azure SDK integration)
```

### Option 3: Amazon S3 (Recommended for AWS)

**Setup Steps:**

1. Create an S3 bucket:
```bash
aws s3 mb s3://ghcp-dashboard-raw --region us-east-1
```

2. Configure bucket policy for your IAM user/role

3. Update `secrets.json`:
```json
{
  "storage": {
    "backend": "s3",
    "s3_bucket": "ghcp-dashboard-raw"
  }
}
```

4. Configure AWS credentials:
```bash
aws configure
# Or use IAM role if running in EC2/ECS/Lambda
```

## Running the ETL Pipeline

### 1. Run Data Ingestion

Fetch raw data from GitHub:

**Linux/macOS (bash):**
```bash
export ENTERPRISE_CONFIG=config/my-enterprises.json
export SECRETS=config/secrets.json

python etl/ingest.py
```

**Windows (PowerShell):**
```powershell
$env:ENTERPRISE_CONFIG = "config/my-enterprises.json"
$env:SECRETS = "config/secrets.json"

python -m etl.ingest
```

> ⚠️ **Note**: In PowerShell, use `$env:VARIABLE_NAME` to set environment variables. The `set` command creates shell variables that Python cannot read.

**What this does:**
- Fetches enterprise, organization, and repository metadata
- Retrieves Copilot seat assignments and usage metrics
- Downloads audit logs, pull requests, commits, issues
- Fetches GHAS security alerts (code scanning, Dependabot)
- Saves all data as JSON files in raw storage

**Expected Duration**: 5-30 minutes depending on enterprise size and API rate limits.

### 2. Run Data Transformation

Transform raw JSON into analytics-ready tables:

```bash
python etl/transform.py
```

**What this does:**
- Parses JSON files from raw storage
- Builds dimension tables (enterprise, org, repo, user, team)
- Builds fact tables (Copilot usage, PRs, commits, issues, alerts)
- Applies Slowly Changing Dimension (SCD2) logic
- Calculates derived metrics (lead time, acceptance rate, etc.)
- Exports to CSV or loads into data warehouse

**Output**: Curated data files ready for Power BI or database import.

### 3. Verify Data

Check that data files were created:

```bash
# For local storage
ls -lh raw/
ls -lh curated/

# For cloud storage
# Azure: Use Azure Storage Explorer or az storage blob list
# AWS: Use aws s3 ls s3://your-bucket/
```

## Power BI Setup

**📘 For comprehensive step-by-step instructions, see [powerbi/DASHBOARD_GUIDE.md](../powerbi/DASHBOARD_GUIDE.md)**

### Quick Start

1. **Import Data**
   - **Option A**: Import `curated/*.csv` files (Get Data → Text/CSV)
   - **Option B**: Connect to Azure SQL Database (if you've loaded data to SQL)

2. **Create Relationships**
   - Follow the complete relationship matrix in [powerbi/model.md](../powerbi/model.md)
   - See [DASHBOARD_GUIDE.md](../powerbi/DASHBOARD_GUIDE.md#creating-relationships) for detailed instructions

3. **Add DAX Measures**
   - Copy measures from [powerbi/model.md](../powerbi/model.md#dax-measures)
   - All measures include descriptions and usage notes

4. **Create Dashboards**
   - **Executive Dashboard**: See [DASHBOARD_GUIDE.md - Executive Dashboard](../powerbi/DASHBOARD_GUIDE.md#executive-dashboard)
   - **Engineering Manager Dashboard**: See [DASHBOARD_GUIDE.md - Engineering Manager Dashboard](../powerbi/DASHBOARD_GUIDE.md#engineering-manager-dashboard)
   - **Developer Dashboard**: See [DASHBOARD_GUIDE.md - Developer Dashboard](../powerbi/DASHBOARD_GUIDE.md#developer-dashboard)

5. **Configure Security & Refresh**
   - Set up Row-Level Security: [DASHBOARD_GUIDE.md - RLS](../powerbi/DASHBOARD_GUIDE.md#row-level-security-rls)
   - Configure Incremental Refresh: [DASHBOARD_GUIDE.md - Incremental Refresh](../powerbi/DASHBOARD_GUIDE.md#incremental-refresh)
   - Publish and Share: [DASHBOARD_GUIDE.md - Publishing](../powerbi/DASHBOARD_GUIDE.md#publishing-and-sharing)

## GitHub Actions Automation

The included workflow (`.github/workflows/ingest.yml`) automates the ETL pipeline.

### 1. Configure Secrets

In GitHub repository settings, add secrets:

- `ENTERPRISE_CONFIG_JSON`: Full JSON content of enterprises config
- `SECRETS_JSON`: Full JSON content of secrets config

### 2. Trigger Options

**Scheduled (default)**: Runs every 6 hours
```yaml
on:
  schedule:
    - cron: "0 */6 * * *"
```

**Manual**: Use workflow_dispatch in GitHub Actions UI

**Custom**: Modify the workflow to trigger on other events

### 3. Monitor Runs

1. Go to GitHub repository → Actions tab
2. View workflow runs and logs
3. Check for errors or rate limit issues

## Verification

### 1. Test the Configuration

```bash
python scripts/validate_config.py
```

Should output: `✅ Validation PASSED`

### 2. Run Unit Tests

```bash
python -m pytest tests/ -v
```

All tests should pass.

### 3. Test End-to-End

**Linux/macOS (bash):**
```bash
# Small test with one org
export ENTERPRISE_CONFIG=config/enterprises.json
export SECRETS=config/secrets.json

python etl/ingest.py
python etl/transform.py

# Check outputs
ls raw/
ls curated/
```

**Windows (PowerShell):**
```powershell
# Small test with one org
$env:ENTERPRISE_CONFIG = "config/enterprises.json"
$env:SECRETS = "config/secrets.json"

python -m etl.ingest
python -m etl.transform

# Check outputs
Get-ChildItem raw/
Get-ChildItem curated/
```

### 4. Verify in Power BI

- Check row counts in all tables
- Verify relationships are working
- Test measures return expected values
- Confirm date filtering works correctly

## Troubleshooting

For common issues and solutions, see `docs/TROUBLESHOOTING.md`.

## Next Steps

1. Review `docs/API.md` for programmatic usage
2. Review `docs/SECURITY.md` for security best practices
3. Set up monitoring and alerting
4. Configure incremental refresh in Power BI
5. Implement Row-Level Security (RLS)

## Support

For issues or questions:
- Create an issue in the GitHub repository
- Review existing documentation in `docs/`
- Check the troubleshooting guide
