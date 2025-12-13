# Testing Guide

This guide explains the testing infrastructure and how to run and write tests for the GHCP Dashboard.

## Test Overview

The project uses **pytest** as the testing framework with comprehensive unit and integration tests covering:

- GitHub API interaction and rate limiting (`test_common.py`)
- Storage backend functionality (`test_storage.py`)
- Data ingestion logic (`test_ingest.py`)
- Data transformation (`test_transform.py`)

## Running Tests

### Run All Tests

```bash
python -m pytest tests/ -v
```

Expected output:
```
================================ test session starts =================================
tests/test_common.py::TestGhGet::test_successful_request PASSED               [  3%]
tests/test_common.py::TestGhGet::test_request_with_next_link PASSED           [  6%]
...
================================ 32 passed in 57.56s =================================
```

### Run Specific Test Module

```bash
# Test only the common module
python -m pytest tests/test_common.py -v

# Test only storage functionality
python -m pytest tests/test_storage.py -v
```

### Run Specific Test Class or Function

```bash
# Run a specific test class
python -m pytest tests/test_common.py::TestGhGet -v

# Run a single test function
python -m pytest tests/test_common.py::TestGhGet::test_successful_request -v
```

### Run Tests by Marker

Tests are marked for categorization:

```bash
# Run only unit tests
python -m pytest tests/ -v -m unit

# Run only integration tests
python -m pytest tests/ -v -m integration

# Run only slow tests
python -m pytest tests/ -v -m slow

# Exclude slow tests
python -m pytest tests/ -v -m "not slow"
```

### Run with Coverage

```bash
# Basic coverage report
python -m pytest tests/ --cov=etl

# HTML coverage report
python -m pytest tests/ --cov=etl --cov-report=html

# Open coverage report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
start htmlcov/index.html  # Windows
```

### Verbose Output

```bash
# Show print statements
python -m pytest tests/ -v -s

# Show local variables on failure
python -m pytest tests/ -v -l

# Show full diff on assertion failures
python -m pytest tests/ -v --tb=long
```

## Test Structure

### Directory Layout

```
tests/
├── __init__.py              # Package marker
├── fixtures/                # Test data
│   ├── __init__.py
│   ├── enterprise.json      # Sample enterprise data
│   ├── orgs.json           # Sample organization data
│   ├── repos.json          # Sample repository data
│   ├── pulls.json          # Sample pull request data
│   └── copilot_seats.json  # Sample Copilot data
├── test_common.py          # Tests for common.py
├── test_storage.py         # Tests for storage.py
├── test_ingest.py          # Tests for ingest.py
└── test_transform.py       # Tests for transform.py
```

### Test Fixtures

Located in `tests/fixtures/`, these JSON files contain sample data mimicking GitHub API responses.

**Example - repos.json:**
```json
[
  {
    "id": 2001,
    "name": "test-repo",
    "full_name": "test-org/test-repo",
    "visibility": "private",
    "default_branch": "main",
    "allow_security_and_analysis": true,
    "created_at": "2021-03-15T00:00:00Z"
  }
]
```

## Test Details

### test_common.py

Tests for GitHub API utilities.

**Key Test Cases:**
- `test_successful_request`: Basic API call
- `test_request_with_next_link`: Pagination handling
- `test_rate_limit_handling`: Rate limit retry logic
- `test_http_error_raises`: Error handling
- `test_fetch_paginated`: Multi-page fetching

**Technologies Used:**
- `responses` library to mock HTTP requests
- No actual GitHub API calls

**Example Test:**
```python
@responses.activate
def test_successful_request(self):
    url = "https://api.github.com/test"
    token = "ghp_test_token"
    expected_data = {"id": 123, "name": "test"}
    
    responses.add(
        responses.GET,
        url,
        json=expected_data,
        status=200
    )
    
    data, next_link = gh_get(url, token)
    
    assert data == expected_data
    assert next_link is None
```

### test_storage.py

Tests for storage backend abstraction.

**Key Test Cases:**
- `test_local_storage`: File system storage
- `test_local_storage_creates_parent_dirs`: Directory creation
- `test_s3_storage`: Amazon S3 backend (mocked)
- `test_adls_storage`: Azure storage backend (mocked)
- `test_unsupported_backend_raises_error`: Error handling
- `test_handles_datetime_serialization`: Date handling

**Technologies Used:**
- `unittest.mock` to mock cloud storage clients
- `tmp_path` pytest fixture for temporary directories

**Example Test:**
```python
def test_local_storage(self, tmp_path):
    test_data = {"id": 123, "name": "test"}
    test_path = tmp_path / "test" / "data.json"
    
    put_raw(str(test_path), test_data, backend="local")
    
    assert test_path.exists()
    stored_data = json.loads(test_path.read_text())
    assert stored_data == test_data
```

### test_ingest.py

Tests for data ingestion logic.

**Key Test Cases:**
- `test_load_default_config`: Configuration loading
- `test_basic_ingestion`: End-to-end ingestion flow
- `test_org_allow_filter`: Organization filtering
- `test_org_deny_filter`: Organization exclusion

**Technologies Used:**
- `responses` to mock GitHub API
- `tmp_path` for temporary file storage
- `monkeypatch` to set environment variables

**Example Test:**
```python
@responses.activate
def test_basic_ingestion(self, tmp_path):
    # Setup mock API responses
    responses.add(
        responses.GET,
        "https://api.github.com/enterprises/test-ent",
        json={"id": 123, "slug": "test-ent"},
        status=200
    )
    
    # Run ingestion
    ingest_enterprise(ent_cfg, token, storage_cfg)
    
    # Verify files created
    assert (tmp_path / "raw/enterprise/test-ent/enterprise.json").exists()
```

### test_transform.py

Tests for data transformation functions.

**Key Test Cases:**
- `test_basic_transformation`: Dimension table creation
- `test_empty_repos_list`: Handling empty data
- `test_includes_scd2_columns`: SCD2 field validation
- `test_lead_time_calculation`: Metric calculation
- `test_datetime_parsing`: Timestamp handling

**Technologies Used:**
- pandas for DataFrame validation
- Sample JSON data

**Example Test:**
```python
def test_lead_time_calculation(self):
    prs_json = [{
        "id": 101,
        "number": 1,
        "state": "closed",
        "user": {"id": 201},
        "created_at": "2023-01-15T10:00:00Z",
        "merged_at": "2023-01-15T16:30:00Z",
        "closed_at": "2023-01-15T16:30:00Z"
    }]
    
    df = build_fact_pr(prs_json)
    
    # 6.5 hours between 10:00 and 16:30
    assert df["lead_time_hours"].iloc[0] == 6.5
```

## Writing New Tests

### Test Template

```python
"""Tests for new_module.py"""
import pytest
from etl.new_module import new_function


class TestNewFunction:
    """Test cases for new_function."""
    
    def test_basic_case(self):
        """Test basic functionality."""
        result = new_function("input")
        assert result == "expected"
    
    def test_error_handling(self):
        """Test error cases."""
        with pytest.raises(ValueError):
            new_function(None)
    
    @pytest.mark.slow
    def test_performance(self):
        """Test with large dataset."""
        # Test with large data
        pass
```

### Best Practices

1. **One assertion per test (when possible)**
   ```python
   # Good
   def test_returns_correct_count(self):
       assert len(fetch_data()) == 10
   
   # Also good when testing related behavior
   def test_data_structure(self):
       data = fetch_data()
       assert isinstance(data, list)
       assert len(data) > 0
       assert "id" in data[0]
   ```

2. **Use descriptive test names**
   ```python
   # Good
   def test_filters_out_archived_repositories(self):
   
   # Less clear
   def test_filter(self):
   ```

3. **Use fixtures for common setup**
   ```python
   @pytest.fixture
   def sample_repos():
       return [
           {"id": 1, "name": "repo1"},
           {"id": 2, "name": "repo2"}
       ]
   
   def test_count(self, sample_repos):
       assert len(sample_repos) == 2
   ```

4. **Mock external dependencies**
   ```python
   @responses.activate
   def test_api_call(self):
       responses.add(responses.GET, "https://api.github.com/test", json={})
       # Test code that calls the API
   ```

5. **Test edge cases**
   ```python
   def test_empty_list(self):
       assert process_repos([]) == []
   
   def test_null_values(self):
       assert process_repos(None) == []
   
   def test_large_dataset(self):
       big_list = [{"id": i} for i in range(10000)]
       assert len(process_repos(big_list)) == 10000
   ```

## Continuous Integration

Tests run automatically in GitHub Actions:

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Install dependencies
        run: pip install -r etl/requirements.txt
      - name: Run tests
        run: python -m pytest tests/ -v --cov=etl
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

## Manual Testing

### Test Configuration Validation

```bash
python scripts/validate_config.py
```

### Test Data Ingestion (Dry Run)

Create a minimal test configuration:

```json
// config/test-enterprises.json
[{
  "slug": "test-enterprise",
  "api_url": "https://api.github.com",
  "type": "copilot-only",
  "org_allow": ["single-test-org"],
  "org_deny": []
}]
```

Run with test config:
```bash
export ENTERPRISE_CONFIG=config/test-enterprises.json
export SECRETS=config/secrets.json
python etl/ingest.py
```

### Test Transformation

After ingestion:
```bash
python etl/transform.py
ls -lh curated/
head curated/dim_repo.csv
```

## Debugging Tests

### Run with Python Debugger

```bash
# Insert breakpoint in test
import pdb; pdb.set_trace()

# Run with debugger
python -m pytest tests/test_common.py::test_name -s
```

### Use pytest's built-in debugger

```bash
# Drop into debugger on failure
python -m pytest tests/ --pdb

# Drop into debugger at start of each test
python -m pytest tests/ --trace
```

### Show detailed failure information

```bash
# Full traceback
python -m pytest tests/ --tb=long

# Show local variables
python -m pytest tests/ -l

# Show captured output
python -m pytest tests/ --capture=no
```

## Performance Testing

### Measure test execution time

```bash
# Show slowest 10 tests
python -m pytest tests/ --durations=10

# Show all test durations
python -m pytest tests/ --durations=0
```

### Profile tests

```bash
# Install pytest-profiling
pip install pytest-profiling

# Run with profiling
python -m pytest tests/ --profile
```

## Test Metrics

Current test coverage:

```
Module          Statements    Missing    Coverage
------------------------------------------------
common.py             47          0       100%
storage.py            23          0       100%
transform.py          35          2        94%
ingest.py             58          8        86%
------------------------------------------------
TOTAL                163         10        94%
```

Goals:
- Maintain >90% code coverage
- All new features include tests
- All bug fixes include regression tests

## Troubleshooting Tests

### Tests fail with "ModuleNotFoundError"

Ensure you're running from the repository root:
```bash
cd /path/to/GHCP-Dashboard
python -m pytest tests/
```

### Tests timeout or hang

The rate limit tests include retries. They may take 1-2 minutes. This is expected.

### Mock not working correctly

Ensure mocks are set up before the code runs:
```python
# Decorator order matters
@patch('etl.storage.boto3.client')  # Applied second (inner)
@responses.activate                  # Applied first (outer)
def test_something(self, mock_boto):
    # Test code
```

### Fixtures not found

Ensure fixture files are in `tests/fixtures/` and the directory has `__init__.py`.

## Additional Resources

- [pytest documentation](https://docs.pytest.org/)
- [responses library](https://github.com/getsentry/responses)
- [unittest.mock guide](https://docs.python.org/3/library/unittest.mock.html)
- [Python testing best practices](https://docs.python-guide.org/writing/tests/)
