# Troubleshooting Guide

This guide covers common issues and solutions when working with the GHCP Dashboard.

## Table of Contents

1. [Installation Issues](#installation-issues)
2. [Configuration Errors](#configuration-errors)
3. [Authentication and Permission Issues](#authentication-and-permission-issues)
4. [Data Ingestion Problems](#data-ingestion-problems)
5. [Data Transformation Issues](#data-transformation-issues)
6. [Storage Backend Issues](#storage-backend-issues)
7. [Power BI Issues](#power-bi-issues)
8. [Performance Issues](#performance-issues)

## Installation Issues

### Problem: pip install fails with dependency conflicts

**Symptoms:**
```
ERROR: Cannot install package-a and package-b because these package versions have conflicting dependencies.
```

**Solutions:**

1. Use a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r etl/requirements.txt
```

2. Upgrade pip:
```bash
pip install --upgrade pip
pip install -r etl/requirements.txt
```

3. Install packages one by one to identify the conflict:
```bash
pip install requests
pip install pandas
# ... continue with each package
```

### Problem: Module not found errors

**Symptoms:**
```
ModuleNotFoundError: No module named 'etl'
```

**Solutions:**

1. Ensure you're running from the repository root:
```bash
cd /path/to/GHCP-Dashboard
python etl/ingest.py
```

2. Add the repository to PYTHONPATH:
```bash
export PYTHONPATH="${PYTHONPATH}:/path/to/GHCP-Dashboard"
```

## Configuration Errors

### Problem: JSON parsing errors in config files

**Symptoms:**
```
json.decoder.JSONDecodeError: Expecting ',' delimiter: line 5 column 3
```

**Solutions:**

1. Validate JSON syntax online: https://jsonlint.com/
2. Check for:
   - Missing commas between items
   - Trailing commas (not allowed in JSON)
   - Unescaped quotes in strings
   - Missing closing brackets

3. Use the configuration validator:
```bash
python scripts/validate_config.py
```

### Problem: Configuration file not found

**Symptoms:**
```
ERROR: File not found: config/secrets.json
```

**Solutions:**

1. Create the secrets file from the example:
```bash
cp config/secrets.example.json config/secrets.json
```

2. Specify custom config paths:
```bash
export ENTERPRISE_CONFIG=/path/to/enterprises.json
export SECRETS=/path/to/secrets.json
python etl/ingest.py
```

### Problem: Enterprise slug mismatch

**Symptoms:**
```
KeyError: 'my-enterprise'
```

**Solutions:**

1. Ensure enterprise slug in `enterprises.json` matches the key in `secrets.json`:
```json
// enterprises.json
[{"slug": "my-enterprise", ...}]

// secrets.json
{"ent_tokens": {"my-enterprise": "ghp_..."}}
```

2. Slugs are case-sensitive - verify exact match

## Authentication and Permission Issues

### Problem: 401 Unauthorized errors

**Symptoms:**
```
requests.exceptions.HTTPError: 401 Client Error: Unauthorized
```

**Solutions:**

1. Verify token format:
   - Should start with `ghp_` (Personal Access Token) or `github_pat_` (Fine-grained PAT)
   - No extra spaces or quotes
   - Token is not expired

2. Check token scopes:
```bash
# Test token manually
curl -H "Authorization: token YOUR_TOKEN" \
  https://api.github.com/user
```

3. Regenerate the token with correct scopes (see SETUP.md)

### Problem: 403 Forbidden errors (not rate limit)

**Symptoms:**
```
requests.exceptions.HTTPError: 403 Client Error: Forbidden
```

**Solutions:**

1. Verify the token has the required scopes for the endpoint
2. Check if SSO is enabled and token needs SSO authorization:
   - Go to GitHub → Settings → Personal access tokens
   - Click "Configure SSO" next to the token
   - Authorize for your enterprise

3. Ensure you're an enterprise owner or have appropriate permissions

### Problem: Rate limit exceeded

**Symptoms:**
```
RateLimitError: Hit GitHub rate limit; retrying
```

**Solutions:**

1. Wait for rate limit to reset (shown in error message)
2. Reduce the number of organizations/repos being processed
3. Spread the load across multiple tokens:
   - Use different tokens for different enterprises
   - Implement token rotation in custom fork

4. Check current rate limit:
```bash
curl -H "Authorization: token YOUR_TOKEN" \
  https://api.github.com/rate_limit
```

5. The code automatically retries with exponential backoff - be patient

## Data Ingestion Problems

### Problem: Ingest script hangs or runs very slowly

**Symptoms:**
- Script runs for hours without completing
- No output or progress updates

**Solutions:**

1. Add verbose logging to see progress:
```python
# Add at the top of ingest.py
import logging
logging.basicConfig(level=logging.INFO)
```

2. Reduce scope temporarily:
```json
// enterprises.json
{
  "slug": "test-ent",
  "org_allow": ["single-test-org"],  // Instead of ["*"]
  "org_deny": []
}
```

3. Check for rate limiting (see above)

4. For large enterprises, consider:
   - Running ingestion for one org at a time
   - Using incremental ingestion (fetch only changed data)
   - Implementing parallel processing

### Problem: Missing data for some organizations

**Symptoms:**
- Some orgs appear in `orgs.json` but have no repo data
- Incomplete data sets

**Solutions:**

1. Check org filters in `enterprises.json`:
```json
{
  "org_allow": ["*"],  // or list specific orgs
  "org_deny": ["archived-org", "test-org"]
}
```

2. Verify permissions for all orgs:
   - Token might not have access to all orgs in the enterprise
   - Some orgs might have additional security restrictions

3. Check the logs for 404 errors on specific orgs

### Problem: Empty or null data in JSON files

**Symptoms:**
```json
// repos.json
[]
```

**Solutions:**

1. Verify the API endpoint is correct for your GitHub instance
2. Check that the organization actually has repositories
3. Ensure token has `repo` scope for private repositories
4. Some enterprises restrict API access - contact GitHub support

## Data Transformation Issues

### Problem: Pandas KeyError in transform.py

**Symptoms:**
```
KeyError: "['id'] not in index"
```

**Solutions:**

1. Check that ingestion completed successfully
2. Verify JSON structure matches expected format:
```bash
# Check a sample file
cat raw/orgs/example/repos.json | python -m json.tool | head -20
```

3. Update transform functions to handle missing fields:
```python
# Add defensive checks
if 'id' in repo:
    repo_id = repo['id']
else:
    logging.warning(f"Missing 'id' in repo: {repo.get('name', 'unknown')}")
```

### Problem: Date parsing errors

**Symptoms:**
```
TypeError: Cannot subtract tz-naive and tz-aware datetime-like objects
```

**Solution:**

Already fixed in the current version. If you see this:
1. Ensure you're using the latest version of the code
2. Use `utc=True` in `pd.to_datetime()` calls

### Problem: Transform runs out of memory

**Symptoms:**
```
MemoryError: Unable to allocate array
```

**Solutions:**

1. Process data in chunks:
```python
chunk_size = 1000
for chunk in pd.read_json('large_file.json', lines=True, chunksize=chunk_size):
    # Process chunk
    pass
```

2. Increase available memory or use a machine with more RAM
3. Filter data earlier in the pipeline
4. Use more efficient data types (e.g., category instead of object for strings)

## Storage Backend Issues

### Problem: Azure ADLS authentication fails

**Symptoms:**
```
azure.core.exceptions.ClientAuthenticationError
```

**Solutions:**

1. Verify connection string is correct:
```bash
# Test connection
az storage blob list \
  --connection-string "YOUR_CONN_STRING" \
  --container-name github-raw
```

2. Check for special characters in connection string:
   - Should be properly escaped in JSON
   - No line breaks or extra whitespace

3. Ensure storage account allows access from your IP

4. Try using SAS token instead of connection string

### Problem: S3 access denied

**Symptoms:**
```
botocore.exceptions.ClientError: An error occurred (AccessDenied)
```

**Solutions:**

1. Verify AWS credentials:
```bash
aws sts get-caller-identity
```

2. Check bucket policy and IAM permissions
3. Ensure bucket name is correct (case-sensitive)
4. Verify region is correct:
```python
# Specify region explicitly
boto3.client('s3', region_name='us-east-1')
```

### Problem: Local storage path errors

**Symptoms:**
```
FileNotFoundError: [Errno 2] No such file or directory: 'raw/...'
```

**Solutions:**

1. Run scripts from repository root:
```bash
cd /path/to/GHCP-Dashboard
python etl/ingest.py
```

2. Storage code creates directories automatically, but ensure:
   - You have write permissions
   - Disk space is available
   - No file permission issues (especially on Windows)

## Power BI Issues

### Problem: Data not refreshing in Power BI Service

**Symptoms:**
- Manual refresh works in Desktop
- Scheduled refresh fails in Service

**Solutions:**

1. For cloud storage (ADLS/S3):
   - Configure gateway if accessing from on-premises
   - Set up credentials in Power BI Service

2. For CSV files:
   - Upload to OneDrive or SharePoint
   - Use cloud-based data source

3. Check refresh error details in Power BI Service

### Problem: Relationships not working correctly

**Symptoms:**
- Cross-table measures return wrong values
- Filters don't propagate

**Solutions:**

1. Verify relationship directions (1:many vs many:1)
2. Check that both sides of relationship use same data type
3. Ensure there are no duplicate keys in dimension tables
4. Review relationship cardinality settings

### Problem: DAX measures return errors

**Symptoms:**
```
A circular dependency was detected
The value for column 'X' in table 'Y' cannot be determined
```

**Solutions:**

1. Check for circular relationships in model
2. Use CALCULATE to modify filter context:
```dax
Measure = CALCULATE(SUM(Table[Column]), Table[Filter] = "Value")
```

3. Verify column references are correct
4. Use DAX Formatter to validate syntax: https://www.daxformatter.com/

## Performance Issues

### Problem: Ingestion is very slow

**Solutions:**

1. **Optimize API calls**:
   - Increase `per_page` parameter to 100 (maximum)
   - Use conditional requests with `If-Modified-Since` header
   - Implement caching for rarely-changed data

2. **Reduce scope**:
   - Use `org_allow` to limit organizations
   - Skip archived repositories
   - Fetch only recent data (add date filters)

3. **Parallel processing** (advanced):
   - Process multiple orgs in parallel
   - Use asyncio for concurrent API calls
   - Be careful not to hit rate limits

### Problem: Transform takes too long

**Solutions:**

1. **Optimize pandas operations**:
```python
# Use vectorized operations instead of loops
df['new_col'] = df['col1'] + df['col2']  # Fast
# vs
for idx, row in df.iterrows():  # Slow
    df.at[idx, 'new_col'] = row['col1'] + row['col2']
```

2. **Use appropriate data types**:
```python
df['category_col'] = df['category_col'].astype('category')
df['date_col'] = pd.to_datetime(df['date_col'])
```

3. **Process incrementally**:
   - Only transform new/changed data
   - Keep track of last processed timestamp

### Problem: Power BI reports are slow

**Solutions:**

1. **Optimize data model**:
   - Remove unused columns
   - Use star schema (not snowflake)
   - Aggregate data where possible

2. **Optimize DAX**:
   - Use variables to avoid recalculation
   - Avoid complex calculated columns (use measures instead)
   - Use SELECTEDVALUE instead of VALUES where appropriate

3. **Use aggregations**:
   - Create aggregation tables for large fact tables
   - Configure in Power BI Desktop

4. **Set up incremental refresh**:
   - Keep only recent months in memory
   - Archive historical data

## Getting More Help

If you're still experiencing issues:

1. **Check logs**: Look for detailed error messages and stack traces
2. **Enable debug mode**: Add verbose logging to scripts
3. **Test with minimal data**: Isolate the problem with a small dataset
4. **Review documentation**: Check all docs in the `docs/` folder
5. **Check GitHub Issues**: Search for similar problems
6. **Create an issue**: Provide full error messages, config (without secrets), and steps to reproduce

## Common Error Messages Quick Reference

| Error Message | Most Likely Cause | Quick Fix |
|---------------|-------------------|-----------|
| `401 Unauthorized` | Invalid or expired token | Generate new token |
| `403 Forbidden` | Insufficient permissions or SSO not configured | Add scopes or authorize SSO |
| `403 Rate limit exceeded` | Too many API requests | Wait or reduce scope |
| `404 Not Found` | Wrong URL or no access | Check enterprise/org name |
| `KeyError` | Missing expected field | Check data structure |
| `JSONDecodeError` | Invalid JSON syntax | Validate JSON format |
| `MemoryError` | Too much data in memory | Process in chunks |
| `ModuleNotFoundError` | Missing dependency | Run pip install |
| `FileNotFoundError` | Wrong working directory | Run from repo root |
| `ClientAuthenticationError` | Cloud storage auth issue | Check connection string |
