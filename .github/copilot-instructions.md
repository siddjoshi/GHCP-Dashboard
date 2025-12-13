# GitHub Copilot Instructions for GHCP-Dashboard

## Project Overview

This is a multi-enterprise GitHub & Copilot Analytics solution that ingests data from GitHub Enterprise Cloud instances into a data warehouse and exposes it via Power BI dashboards. The solution includes:

- **ETL Pipeline**: Python-based data ingestion and transformation (in `etl/` directory)
- **Storage Backends**: Local filesystem, Azure Data Lake Storage (ADLS), or Amazon S3
- **Analytics**: Star schema data model for Power BI analytics
- **Security Focus**: Handles sensitive GitHub tokens and enterprise data

## Code Style & Conventions

### Python Code

- Use Python 3.11+ features and type hints for function signatures
- Follow PEP 8 style guidelines
- Use descriptive variable names (e.g., `ent_id`, `org_id`, `repo_id`)
- Prefer explicit type hints: `from typing import Dict, Optional, Tuple`
- Use docstrings for modules, classes, and public functions
- Keep functions focused and single-purpose
- Use pathlib for file operations, not os.path

### Error Handling

- Use custom exceptions for domain-specific errors (e.g., `RateLimitError`)
- Use the `tenacity` library for retry logic with exponential backoff
- Always include timeout parameters in HTTP requests (default: 30 seconds)
- Handle GitHub API rate limits gracefully with `_sleep_until_reset()`

### API Interactions

- Always use the `gh_get()` and `fetch_paginated()` functions from `etl/common.py` for GitHub API calls
- Include proper headers: `Authorization: token {token}` and `Accept: application/vnd.github+json`
- Handle pagination using the `next` link in response headers
- Respect rate limits and implement proper retry logic

## Testing Requirements

### Test Framework

- Use **pytest** as the testing framework (configured in `pytest.ini`)
- Run tests from repository root: `python -m pytest tests/ -v`
- All new features must include corresponding unit tests
- Test files follow naming convention: `test_*.py`
- Test classes follow naming convention: `Test*`
- Test functions follow naming convention: `test_*`

### Test Organization

- Store test fixtures in `tests/fixtures/` directory
- Mock external API calls using unittest.mock or pytest fixtures
- Test both success and failure scenarios
- Include edge cases and error conditions
- Aim for comprehensive test coverage

### Running Tests

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific module
python -m pytest tests/test_common.py -v

# Run with coverage (requires pytest-cov: pip install pytest-cov)
python -m pytest tests/ --cov=etl --cov-report=html
```

## Security Best Practices

### Secrets Management

- **NEVER commit secrets** to the repository
- Store secrets in `config/secrets.json` (this file is in `.gitignore`)
- Use GitHub App tokens in production, not Personal Access Tokens (PATs)
- For cloud deployments, use Azure Key Vault or AWS Secrets Manager
- Hash sensitive data (e.g., email addresses) before storing

### Token Permissions

- Minimum required scopes: `admin:enterprise`, `admin:org`, `repo`, `copilot`
- Use fine-grained tokens when possible
- Rotate tokens regularly
- Never log or print token values

### Data Protection

- Implement encryption at rest and in transit
- Apply Row-Level Security (RLS) in Power BI reports
- Enable audit logging for compliance
- Sanitize outputs before logging

## Configuration

### Configuration Files

- `config/enterprises.json`: Enterprise slugs and organization filters
- `config/secrets.json`: Tokens and storage credentials (DO NOT commit)
- `config/secrets.example.json`: Template for secrets.json
- `config/org-mappings.json`: Organization to business unit mappings

### Validation

- Always validate configuration using: `python scripts/validate_config.py`
- Check for required fields in JSON configuration
- Validate token permissions before running ETL
- Verify storage backend connectivity

## Storage Backends

### Supported Backends

- **local**: Local filesystem (default for testing)
- **s3**: Amazon S3 (requires boto3 and AWS credentials)
- **adls**: Azure Data Lake Storage (requires azure-storage-blob)

### Storage Functions

Use functions from `etl/storage.py`:
- `put_raw(path, obj, backend, **kwargs)`: Store raw JSON data

### Storage Conventions

- Store raw data in JSON format with UTF-8 encoding
- Use pathlib for local file operations
- Create parent directories automatically with `parents=True, exist_ok=True`
- Always specify encoding explicitly: `encoding="utf-8"`

## ETL Pipeline

### Pipeline Structure

1. **Ingest** (`etl/ingest.py`): Fetch data from GitHub APIs → raw zone
2. **Transform** (`etl/transform.py`): Process raw data → star schema → curated zone

### Data Model

- **Star Schema**: Dimension tables (dim_*) and fact tables (fact_*)
- **SCD Type 2**: Track historical changes with `effective_from`, `effective_to`, `is_current`
- **Surrogate Keys**: Use natural keys from GitHub (e.g., repo_id, org_id, user_id)

### Running the Pipeline

```bash
# Set configuration paths
export ENTERPRISE_CONFIG=config/enterprises.json
export SECRETS=config/secrets.json

# Run ingestion
python etl/ingest.py

# Run transformation
python etl/transform.py
```

## Documentation Standards

### Code Documentation

- Include docstrings for all modules, classes, and public functions
- Document parameters and return types
- Explain complex algorithms or business logic
- Keep documentation in sync with code changes

### Repository Documentation

- Keep `docs/` folder updated with any architectural changes
- Update README.md when adding new features
- Document configuration changes in `docs/SETUP.md`
- Add troubleshooting tips to `docs/TROUBLESHOOTING.md`

## Dependencies

### Core Dependencies (from etl/requirements.txt)

- **requests**: HTTP library for GitHub API calls
- **pandas**: Data manipulation and transformation
- **tenacity**: Retry logic with exponential backoff
- **python-dateutil**: Date parsing and manipulation
- **azure-storage-blob**: Azure storage backend
- **boto3**: AWS S3 backend
- **pyyaml**: YAML configuration (if needed)

### Installing Dependencies

```bash
pip install -r etl/requirements.txt
pip install -r requirements-test.txt  # For testing
```

## Build and Validation

### Pre-commit Checks

Before committing code:
1. Run all tests: `python -m pytest tests/ -v`
2. Validate configuration: `python scripts/validate_config.py`
3. Check code style (if linters are configured)
4. Verify no secrets are being committed

### Continuous Integration

- GitHub Actions workflow: `.github/workflows/ingest.yml`
- Runs on schedule (every 6 hours)
- Uses repository secrets for configuration

## Common Patterns

### Paginating GitHub APIs

```python
from etl.common import fetch_paginated

url = "https://api.github.com/enterprises/{slug}/copilot/billing/seats"
seats = fetch_paginated(url, token)
```

### Storing Data

```python
from etl.storage import put_raw

data = {"key": "value"}
put_raw("path/to/file.json", data, backend="local")
```

### Rate Limit Handling

The `gh_get()` function automatically handles rate limits:
- Detects 403 errors with "rate limit" in response
- Sleeps until rate limit reset
- Retries with exponential backoff (up to 5 attempts)

## Git and Version Control

- Keep commits focused and atomic
- Write clear commit messages
- Do not commit generated files (raw/, curated/, *.log, *.csv)
- Respect .gitignore entries
- Tag releases with semantic versioning

## Power BI Integration

- Follow star schema in `sql/schema.sql`
- Implement DAX measures as documented in `powerbi/model.md`
- Use relationships between dimension and fact tables
- Apply Row-Level Security based on organization or team
- Pre-aggregate data in ETL when possible for performance

## Additional Notes

- This project focuses on analytics and insights, not real-time monitoring
- Data ingestion typically runs on a schedule (e.g., every 6 hours)
- Performance considerations: Use pagination, handle large datasets efficiently
- Scalability: Design for multiple enterprises and thousands of repositories
