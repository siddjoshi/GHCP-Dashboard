# API Documentation

This document provides detailed information about the Python modules and functions in the GHCP Dashboard ETL pipeline.

## Module Overview

```
etl/
├── __init__.py      # Package initialization
├── common.py        # GitHub API utilities and rate limit handling
├── storage.py       # Storage backend abstraction (local/S3/ADLS)
├── ingest.py        # Data ingestion from GitHub APIs
└── transform.py     # Data transformation and modeling
```

## common.py

Core utilities for interacting with the GitHub API.

### Functions

#### `gh_get(url: str, token: str, params: Optional[Dict] = None) -> Tuple[Dict, Optional[str]]`

Fetch data from a GitHub API endpoint with automatic retry and rate limit handling.

**Parameters:**
- `url` (str): Full GitHub API URL
- `token` (str): GitHub Personal Access Token
- `params` (Optional[Dict]): Query parameters

**Returns:**
- Tuple of (response_data, next_page_url)
- `response_data`: JSON response as dict or list
- `next_page_url`: URL for next page if pagination exists, None otherwise

**Raises:**
- `RateLimitError`: When rate limit is hit (automatically retried)
- `requests.HTTPError`: For other HTTP errors (automatically retried up to 5 times)
- `tenacity.RetryError`: When all retry attempts are exhausted

**Example:**
```python
from etl.common import gh_get

data, next_url = gh_get(
    "https://api.github.com/enterprises/my-ent/organizations",
    token="ghp_mytoken123",
    params={"per_page": 100}
)
print(f"Got {len(data)} organizations")
print(f"Next page: {next_url}")
```

**Retry Behavior:**
- Up to 5 retry attempts
- Exponential backoff: 2s, 4s, 8s, 16s, 32s (max 60s)
- Automatically sleeps when rate limit is hit
- Retries on rate limit errors and HTTP errors

#### `fetch_paginated(url: str, token: str, params: Optional[Dict] = None) -> List`

Fetch all pages of a paginated GitHub API endpoint.

**Parameters:**
- `url` (str): Initial GitHub API URL
- `token` (str): GitHub Personal Access Token
- `params` (Optional[Dict]): Query parameters

**Returns:**
- List of all items from all pages

**Example:**
```python
from etl.common import fetch_paginated

all_repos = fetch_paginated(
    "https://api.github.com/orgs/my-org/repos",
    token="ghp_mytoken123",
    params={"per_page": 100}
)
print(f"Total repositories: {len(all_repos)}")
```

### Classes

#### `RateLimitError`

Exception raised when GitHub API rate limit is hit.

Inherits from: `Exception`

## storage.py

Storage backend abstraction layer supporting local, S3, and Azure ADLS.

### Functions

#### `put_raw(path: str, obj: Any, backend: str = "local", **kwargs) -> None`

Save a Python object as JSON to the configured storage backend.

**Parameters:**
- `path` (str): Storage path (file path or blob key)
- `obj` (Any): Python object to serialize (must be JSON-serializable)
- `backend` (str): Storage backend - `"local"`, `"s3"`, or `"adls"`
- `**kwargs`: Backend-specific parameters

**Backend-specific kwargs:**

**Local:**
- No additional parameters needed

**S3:**
- `bucket` (str): S3 bucket name

**ADLS:**
- `conn_str` (str): Azure storage connection string
- `container` (str): Container name (default: "github-raw")

**Raises:**
- `ValueError`: If backend is not supported

**Examples:**

```python
from etl.storage import put_raw

# Local storage
data = {"id": 123, "name": "test"}
put_raw("raw/test.json", data, backend="local")

# S3 storage
put_raw(
    "raw/test.json",
    data,
    backend="s3",
    bucket="my-github-data"
)

# ADLS storage
put_raw(
    "raw/test.json",
    data,
    backend="adls",
    conn_str="DefaultEndpointsProtocol=https;...",
    container="github-raw"
)
```

**Notes:**
- Automatically handles datetime serialization
- Creates parent directories for local storage
- Overwrites existing files/blobs
- All data is stored as UTF-8 encoded JSON

## ingest.py

Main data ingestion module for fetching data from GitHub.

### Functions

#### `load_config() -> Tuple[List[Dict], Dict]`

Load configuration from environment-specified JSON files.

**Environment Variables:**
- `ENTERPRISE_CONFIG`: Path to enterprises.json (default: "config/enterprises.json")
- `SECRETS`: Path to secrets file (default: "config/secrets.example.json")

**Returns:**
- Tuple of (enterprises_config, secrets_config)

**Example:**
```python
import os
os.environ["ENTERPRISE_CONFIG"] = "config/my-enterprises.json"
os.environ["SECRETS"] = "config/secrets.json"

enterprises, secrets = load_config()
```

#### `ingest_enterprise(ent_cfg: Dict, token: str, storage_cfg: Dict) -> None`

Ingest all data for a single enterprise.

**Parameters:**
- `ent_cfg` (Dict): Enterprise configuration from enterprises.json
- `token` (str): GitHub PAT for this enterprise
- `storage_cfg` (Dict): Storage configuration from secrets

**Data Fetched:**
- Enterprise metadata
- Organization list
- Copilot seat assignments
- Copilot usage metrics
- Audit log
- For each organization:
  - Repository list
  - For each repository:
    - Pull requests
    - Commits
    - Issues
    - Code scanning alerts
    - Dependabot alerts

**Example:**
```python
ent_cfg = {
    "slug": "my-enterprise",
    "api_url": "https://api.github.com",
    "type": "ghec",
    "org_allow": ["*"],
    "org_deny": []
}

storage_cfg = {
    "backend": "local"
}

ingest_enterprise(ent_cfg, "ghp_token123", storage_cfg)
```

**Filters Applied:**
- `org_allow`: If not `["*"]`, only listed orgs are processed
- `org_deny`: Listed orgs are skipped

#### `main() -> None`

Main entry point that processes all configured enterprises.

**Usage:**
```bash
export ENTERPRISE_CONFIG=config/enterprises.json
export SECRETS=config/secrets.json
python etl/ingest.py
```

## transform.py

Data transformation module for building analytics-ready tables.

### Functions

#### `build_dim_repo(repos_json: List[dict]) -> pd.DataFrame`

Build repository dimension table from raw repository data.

**Parameters:**
- `repos_json` (List[dict]): List of repository objects from GitHub API

**Returns:**
- pandas DataFrame with columns:
  - `id`: Repository ID
  - `name`: Repository name
  - `full_name`: Full repository name (org/repo)
  - `visibility`: "public", "private", or "internal"
  - `default_branch`: Default branch name
  - `allow_security_and_analysis`: Security features enabled
  - `effective_from`: SCD2 effective start date
  - `effective_to`: SCD2 effective end date (pd.Timestamp.max for current)
  - `is_current`: Boolean indicating current record

**Example:**
```python
import json
from etl.transform import build_dim_repo

with open('raw/orgs/my-org/repos.json') as f:
    repos = json.load(f)

dim_repo = build_dim_repo(repos)
dim_repo.to_csv('curated/dim_repo.csv', index=False)
```

#### `build_fact_pr(prs_json: List[dict]) -> pd.DataFrame`

Build pull request fact table from raw PR data.

**Parameters:**
- `prs_json` (List[dict]): List of pull request objects from GitHub API

**Returns:**
- pandas DataFrame with columns:
  - `id`: PR ID
  - `number`: PR number
  - `state`: "open", "closed", or "merged"
  - `user`: User object (dict)
  - `created_at`: Creation timestamp (timezone-aware)
  - `merged_at`: Merge timestamp (timezone-aware, or NaT)
  - `closed_at`: Close timestamp (timezone-aware, or NaT)
  - `lead_time_hours`: Hours from creation to merge (or NaN if not merged)

**Example:**
```python
import json
from etl.transform import build_fact_pr

with open('raw/repos/my-org/my-repo/pulls.json') as f:
    prs = json.load(f)

fact_pr = build_fact_pr(prs)
print(f"Average lead time: {fact_pr['lead_time_hours'].mean():.1f} hours")
fact_pr.to_csv('curated/fact_pr.csv', index=False)
```

**Calculations:**
- `lead_time_hours` = (merged_at - created_at) in hours
- Returns NaN for PRs that are not merged

#### `example_transform() -> None`

Example transformation function (for demonstration).

**Usage:**
```python
from etl.transform import example_transform

# Requires example data files to exist
example_transform()
```

## Data Structures

### Enterprise Configuration

```python
{
    "slug": str,              # Enterprise slug
    "api_url": str,           # API base URL
    "type": str,              # "ghec" or "copilot-only"
    "org_allow": List[str],   # ["*"] or list of org names
    "org_deny": List[str]     # List of org names to exclude
}
```

### Secrets Configuration

```python
{
    "ent_tokens": {
        "enterprise-slug": str  # GitHub PAT
    },
    "storage": {
        "backend": str,        # "local", "s3", or "adls"
        "conn_str": str,       # ADLS connection string (optional)
        "container": str,      # ADLS container name (optional)
        "s3_bucket": str       # S3 bucket name (optional)
    }
}
```

## Error Handling

All modules follow these error handling patterns:

### HTTP Errors
- Automatically retried with exponential backoff
- Rate limit errors trigger sleep until reset
- After 5 failed attempts, raises `tenacity.RetryError`

### JSON Parsing
- Invalid JSON raises `json.JSONDecodeError`
- Check file encoding (must be UTF-8)

### Storage Errors
- Local: Raises `OSError` for file system errors
- S3: Raises `botocore.exceptions.ClientError`
- ADLS: Raises `azure.core.exceptions.AzureError`

## Best Practices

### API Usage

1. **Always use pagination parameters:**
```python
fetch_paginated(url, token, params={"per_page": 100})
```

2. **Handle rate limits gracefully:**
```python
try:
    data = fetch_paginated(url, token)
except tenacity.RetryError:
    logging.error("Rate limit exhausted, try again later")
```

3. **Use appropriate scopes:**
- Read-only operations: use minimal scopes
- Batch operations: consider multiple tokens

### Data Storage

1. **Use cloud storage for production:**
```python
# Not this (testing only)
put_raw(path, data, backend="local")

# Use this
put_raw(path, data, backend="adls", conn_str=conn_str, container=container)
```

2. **Organize data hierarchically:**
```
raw/
  enterprise/{slug}/
    enterprise.json
    orgs.json
  orgs/{org}/
    repos.json
  repos/{org}/{repo}/
    pulls.json
    commits.json
```

### Transformation

1. **Handle empty data:**
```python
df = build_fact_pr(prs_json)
if df.empty:
    logging.warning("No pull requests found")
    return
```

2. **Use timezone-aware datetimes:**
```python
df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
```

3. **Validate data quality:**
```python
assert not df["id"].duplicated().any(), "Duplicate IDs found"
assert df["created_at"].notna().all(), "Null timestamps found"
```

## Testing

See `tests/` directory for comprehensive unit and integration tests.

Run tests:
```bash
python -m pytest tests/ -v
```

Run specific test module:
```bash
python -m pytest tests/test_common.py -v
```

Run with coverage:
```bash
python -m pytest tests/ --cov=etl --cov-report=html
```
