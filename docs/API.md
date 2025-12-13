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

#### `build_dim_enterprise(enterprise_json: Dict[str, Any]) -> pd.DataFrame`

Build enterprise dimension table from raw enterprise data.

**Parameters:**
- `enterprise_json` (Dict[str, Any]): Enterprise object from GitHub API

**Returns:**
- pandas DataFrame with columns:
  - `ent_id`: Enterprise ID
  - `slug`: Enterprise slug
  - `name`: Enterprise name
  - `plan`: Enterprise plan (e.g., "enterprise")
  - `created_at`: Creation timestamp (timezone-aware)

**Example:**
```python
from etl.transform import build_dim_enterprise

enterprise_data = {"id": 12345, "slug": "my-ent", "name": "My Enterprise"}
dim_enterprise = build_dim_enterprise(enterprise_data)
dim_enterprise.to_csv('curated/dim_enterprise.csv', index=False)
```

#### `build_dim_org(orgs_json: List[dict], ent_id: Optional[int] = None) -> pd.DataFrame`

Build organization dimension table from raw organization data.

**Parameters:**
- `orgs_json` (List[dict]): List of organization objects from GitHub API
- `ent_id` (Optional[int]): Enterprise ID to associate with organizations

**Returns:**
- pandas DataFrame with columns:
  - `org_id`: Organization ID
  - `ent_id`: Enterprise ID
  - `login`: Organization login name
  - `name`: Organization display name
  - `copilot_enabled`: Whether Copilot is enabled
  - `ghas_enabled`: Whether GHAS is enabled
  - `effective_from`: SCD2 effective start date
  - `effective_to`: SCD2 effective end date
  - `is_current`: Boolean indicating current record

**Example:**
```python
from etl.transform import build_dim_org

orgs_data = [{"id": 1001, "login": "org1", "name": "Organization 1"}]
dim_org = build_dim_org(orgs_data, ent_id=12345)
dim_org.to_csv('curated/dim_org.csv', index=False)
```

#### `build_dim_user(users_data: List[dict]) -> pd.DataFrame`

Build user dimension table from raw user data.

**Parameters:**
- `users_data` (List[dict]): List of user objects from GitHub API

**Returns:**
- pandas DataFrame with columns:
  - `user_id`: User ID
  - `login`: User login name
  - `user_type`: User type (e.g., "User", "Bot")
  - `created_at`: Creation timestamp (timezone-aware)
  - `effective_from`: SCD2 effective start date
  - `effective_to`: SCD2 effective end date
  - `is_current`: Boolean indicating current record

#### `build_dim_copilot_seat(seats_json: List[dict], ent_id: Optional[int] = None, org_id: Optional[int] = None) -> pd.DataFrame`

Build Copilot seat assignment dimension table.

**Parameters:**
- `seats_json` (List[dict]): List of Copilot seat objects from GitHub API
- `ent_id` (Optional[int]): Enterprise ID
- `org_id` (Optional[int]): Organization ID

**Returns:**
- pandas DataFrame with columns:
  - `seat_id`: Seat ID (derived from user_id)
  - `user_id`: User ID
  - `ent_id`: Enterprise ID
  - `org_id`: Organization ID
  - `assigned_at`: Seat assignment timestamp
  - `effective_from`: SCD2 effective start date
  - `effective_to`: SCD2 effective end date
  - `is_current`: Boolean indicating current record

**Example:**
```python
from etl.transform import build_dim_copilot_seat

seats_data = [
    {
        "assignee": {"id": 4001, "login": "developer1"},
        "last_activity_at": "2023-12-01T10:00:00Z"
    }
]
dim_copilot_seat = build_dim_copilot_seat(seats_data, ent_id=12345, org_id=1001)
dim_copilot_seat.to_csv('curated/dim_copilot_seat.csv', index=False)
```

#### `build_fact_copilot_usage(usage_json: List[dict], ent_id: Optional[int] = None) -> pd.DataFrame`

Transform Copilot usage metrics into fact table format.

**Parameters:**
- `usage_json` (List[dict]): List of Copilot usage objects from GitHub API
- `ent_id` (Optional[int]): Enterprise ID

**Returns:**
- pandas DataFrame with columns:
  - `date`: Usage date
  - `ent_id`: Enterprise ID
  - `org_id`: Organization ID (if available)
  - `repo_id`: Repository ID (if available)
  - `user_id`: User ID (if available, else None for aggregated data)
  - `editor`: Editor name (e.g., "vscode", "neovim")
  - `language`: Programming language (e.g., "python", "javascript")
  - `suggestions_offered`: Number of suggestions offered
  - `suggestions_accepted`: Number of suggestions accepted
  - `suggestions_rejected`: Number of suggestions rejected
  - `lines_suggested`: Lines of code suggested
  - `lines_accepted`: Lines of code accepted
  - `total_engaged_users`: Number of engaged users

**Example:**
```python
from etl.transform import build_fact_copilot_usage

usage_data = [
    {
        "date": "2024-06-24",
        "copilot_ide_code_completions": {
            "editors": [
                {
                    "name": "vscode",
                    "models": [
                        {
                            "languages": [
                                {
                                    "name": "python",
                                    "total_code_suggestions": 249,
                                    "total_code_acceptances": 123,
                                    "total_code_lines_suggested": 225,
                                    "total_code_lines_accepted": 135
                                }
                            ]
                        }
                    ]
                }
            ]
        }
    }
]
fact_copilot_usage = build_fact_copilot_usage(usage_data, ent_id=12345)
fact_copilot_usage.to_csv('curated/fact_copilot_usage.csv', index=False)
```

**Key Features:**
- Handles nested GitHub Copilot API structure
- Flattens editors, models, and languages into individual records
- Calculates rejection rate automatically
- Includes total engaged users for each language

#### `build_fact_commit(commits_json: List[dict]) -> pd.DataFrame`

Build commit fact table from raw commit data.

**Parameters:**
- `commits_json` (List[dict]): List of commit objects from GitHub API

**Returns:**
- pandas DataFrame with columns:
  - `commit_sha`: Commit SHA hash
  - `author_id`: Author user ID
  - `committed_at`: Commit timestamp
  - `files_changed`: Number of files changed
  - `additions`: Lines added
  - `deletions`: Lines deleted

**Example:**
```python
from etl.transform import build_fact_commit

commits_data = [
    {
        "sha": "abc123",
        "author": {"id": 4001},
        "commit": {"author": {"date": "2024-01-01T10:00:00Z"}},
        "stats": {"additions": 100, "deletions": 10, "total": 5}
    }
]
fact_commit = build_fact_commit(commits_data)
```

#### `build_fact_issue(issues_json: List[dict]) -> pd.DataFrame`

Build issue fact table from raw issue data.

**Parameters:**
- `issues_json` (List[dict]): List of issue objects from GitHub API

**Returns:**
- pandas DataFrame with columns:
  - `issue_id`: Issue ID
  - `author_id`: Author user ID
  - `state`: Issue state ("open", "closed")
  - `created_at`: Creation timestamp
  - `closed_at`: Close timestamp (or NaT)
  - `sla_breached`: Boolean indicating SLA breach (7 days)

**Example:**
```python
from etl.transform import build_fact_issue

issues_data = [
    {
        "id": 5001,
        "state": "open",
        "user": {"id": 4001},
        "created_at": "2024-01-01T10:00:00Z"
    }
]
fact_issue = build_fact_issue(issues_data)
```

**Note:** Automatically filters out pull requests from the issues list.

#### `build_fact_ghas_alert(alerts_json: List[dict], alert_type: str = "code_scanning") -> pd.DataFrame`

Build GHAS alert fact table from code scanning or Dependabot alerts.

**Parameters:**
- `alerts_json` (List[dict]): List of alert objects from GitHub API
- `alert_type` (str): Type of alert ("code_scanning" or "dependabot")

**Returns:**
- pandas DataFrame with columns:
  - `alert_id`: Alert ID (prefixed with type)
  - `type`: Alert type
  - `severity`: Alert severity ("critical", "high", "medium", "low")
  - `created_at`: Creation timestamp
  - `fixed_at`: Fix/dismissal timestamp (or NaT)
  - `sla_breached`: Boolean indicating SLA breach

**Example:**
```python
from etl.transform import build_fact_ghas_alert

cs_alerts = [
    {
        "number": 1,
        "rule": {"security_severity_level": "high"},
        "created_at": "2024-01-01T10:00:00Z"
    }
]
fact_ghas_alert = build_fact_ghas_alert(cs_alerts, "code_scanning")
```

**SLA Rules:**
- Critical/High severity: 30 days
- Medium/Low severity: 90 days

#### `build_dim_date(start_date: str = "2020-01-01", end_date: Optional[str] = None) -> pd.DataFrame`

Build a date dimension table for time-based analysis.

**Parameters:**
- `start_date` (str): Start date in YYYY-MM-DD format
- `end_date` (Optional[str]): End date in YYYY-MM-DD format (defaults to today)

**Returns:**
- pandas DataFrame with columns:
  - `date_id`: Date ID (YYYYMMDD format)
  - `calendar_date`: Calendar date
  - `year`: Year
  - `month`: Month
  - `day`: Day
  - `week`: ISO week number

**Example:**
```python
from etl.transform import build_dim_date

dim_date = build_dim_date("2024-01-01", "2024-12-31")
dim_date.to_csv('curated/dim_date.csv', index=False)
```

#### `transform_all(enterprise_slug: str, output_dir: str = "curated") -> Dict[str, int]`

Transform all data for an enterprise into curated analytics-ready tables.

**Parameters:**
- `enterprise_slug` (str): The enterprise slug to process
- `output_dir` (str): Directory to write curated CSV files (default: "curated")

**Returns:**
- Dictionary with row counts for each transformed table

**Example:**
```python
from etl.transform import transform_all

stats = transform_all("my-enterprise")
print(f"Transformed {stats['fact_copilot_usage']} Copilot usage records")
```

**Features:**
- Comprehensive logging with progress tracking
- Processes all dimensions and facts
- Handles missing data gracefully
- Outputs summary statistics
- Creates all required CSV files in output directory

**Output Files:**
- `dim_enterprise.csv`
- `dim_org.csv`
- `dim_copilot_seat.csv`
- `dim_repo.csv`
- `dim_date.csv`
- `fact_copilot_usage.csv`
- `fact_pr.csv`
- `fact_commit.csv`
- `fact_issue.csv`
- `fact_ghas_alert.csv`

#### `example_transform() -> None`

Example transformation function (for demonstration).

**Usage:**
```python
from etl.transform import example_transform

# Requires example data files to exist
example_transform()
```

#### `main() -> None`

Main entry point for the transformation pipeline.

**Usage:**
```bash
# Transform specific enterprise
python etl/transform.py my-enterprise

# Transform first enterprise from config
python etl/transform.py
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
