# Security Best Practices

This document outlines security best practices for deploying and operating the GHCP Dashboard.

## Table of Contents

1. [Authentication and Authorization](#authentication-and-authorization)
2. [Secrets Management](#secrets-management)
3. [Data Protection](#data-protection)
4. [Network Security](#network-security)
5. [Access Control](#access-control)
6. [Compliance and Auditing](#compliance-and-auditing)

## Authentication and Authorization

### Use GitHub Apps Instead of Personal Access Tokens

**Why:**
- Automated credential rotation
- More granular permissions
- Better audit trail
- Doesn't count against user's rate limit
- Survives user account changes

**How to Set Up:**

1. Create a GitHub App in your enterprise:
   ```
   Settings → Developer settings → GitHub Apps → New GitHub App
   ```

2. Configure permissions:
   - Repository: Read-only access to code, issues, PRs
   - Organization: Read-only access to members, teams
   - Administration: Read access for enterprise data
   - Copilot: Read access for usage metrics

3. Install the app on organizations

4. Generate a private key

5. Update ingestion code to use JWT authentication:
   ```python
   import jwt
   import time
   
   def generate_jwt(app_id, private_key):
       payload = {
           'iat': int(time.time()),
           'exp': int(time.time()) + 600,
           'iss': app_id
       }
       return jwt.encode(payload, private_key, algorithm='RS256')
   
   def get_installation_token(jwt_token, installation_id):
       headers = {
           'Authorization': f'Bearer {jwt_token}',
           'Accept': 'application/vnd.github+json'
       }
       url = f'https://api.github.com/app/installations/{installation_id}/access_tokens'
       response = requests.post(url, headers=headers)
       return response.json()['token']
   ```

### Fine-Grained Personal Access Tokens

If you must use PATs, use fine-grained tokens:

**Advantages:**
- Scoped to specific repositories or organizations
- Shorter expiration times
- Resource owner approval required

**Configuration:**
1. Create at: Settings → Developer settings → Personal access tokens → Fine-grained tokens
2. Set resource owner to your enterprise
3. Select minimal required permissions:
   - Read access to metadata, code, issues, PRs
   - Read access to Copilot usage (if applicable)
   - NO write permissions unless absolutely necessary
4. Set shortest acceptable expiration (max 1 year, recommended 90 days)
5. Document token purpose in description

### Token Rotation

Implement regular token rotation:

```bash
# Create a rotation schedule
# Every 90 days:
# 1. Generate new token
# 2. Update secrets in GitHub Actions or Key Vault
# 3. Test new token
# 4. Revoke old token
```

**Automated Rotation with GitHub Apps:**
- Installation tokens automatically expire after 1 hour
- Generate fresh tokens on each run
- No manual rotation needed

## Secrets Management

### Never Commit Secrets to Git

**Protected Patterns:**
- GitHub tokens: `ghp_*`, `github_pat_*`
- Azure connection strings: `DefaultEndpointsProtocol=https;AccountName=*`
- AWS keys: `AKIA*`
- Private keys: `*.pem`, `*.key`

**Prevention:**

1. Use `.gitignore`:
   ```
   config/secrets.json
   *.key
   *.pem
   .env
   ```

2. Use git-secrets or similar tools:
   ```bash
   git secrets --install
   git secrets --register-aws
   git secrets --add 'ghp_[A-Za-z0-9]{36}'
   ```

3. Scan repository for leaks:
   ```bash
   # Using gitleaks
   gitleaks detect --source . --verbose
   
   # Using TruffleHog
   trufflehog git file://. --only-verified
   ```

### Use Key Vaults for Production

#### Azure Key Vault

```bash
# Create Key Vault
az keyvault create \
  --name ghcp-dashboard-kv \
  --resource-group my-rg \
  --location eastus

# Store secrets
az keyvault secret set \
  --vault-name ghcp-dashboard-kv \
  --name github-token-ent-a \
  --value "ghp_actualtoken123"

# Store connection strings
az keyvault secret set \
  --vault-name ghcp-dashboard-kv \
  --name storage-conn-str \
  --value "DefaultEndpointsProtocol=https;..."
```

**Retrieve in Python:**
```python
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

credential = DefaultAzureCredential()
client = SecretClient(vault_url="https://ghcp-dashboard-kv.vault.azure.net/", credential=credential)

github_token = client.get_secret("github-token-ent-a").value
```

#### AWS Secrets Manager

```bash
# Create secret
aws secretsmanager create-secret \
  --name ghcp-dashboard/github-token \
  --secret-string "ghp_actualtoken123"

# Enable automatic rotation
aws secretsmanager rotate-secret \
  --secret-id ghcp-dashboard/github-token \
  --rotation-lambda-arn arn:aws:lambda:...
```

**Retrieve in Python:**
```python
import boto3

client = boto3.client('secretsmanager')
response = client.get_secret_value(SecretId='ghcp-dashboard/github-token')
github_token = response['SecretString']
```

### GitHub Actions Secrets

For automation workflows:

1. Go to repository Settings → Secrets and variables → Actions
2. Add secrets:
   - `ENTERPRISE_CONFIG_JSON`: Full JSON content of enterprises config
   - `SECRETS_JSON`: Full JSON content with tokens from Key Vault references
3. Use in workflows:
   ```yaml
   - name: Run ingest
     env:
       SECRETS: ${{ secrets.SECRETS_JSON }}
     run: python etl/ingest.py
   ```

**Important:** Never log secret values:
```yaml
# DON'T
- run: echo "Token is ${{ secrets.GITHUB_TOKEN }}"

# DO
- run: echo "Token is configured"
```

## Data Protection

### Data Classification

Classify data based on sensitivity:

| Data Type | Classification | Protection Required |
|-----------|---------------|---------------------|
| Repository metadata | Internal | Access control |
| Copilot usage metrics | Confidential | Encryption at rest, access control |
| User information | Confidential | Encryption, PII handling |
| Audit logs | Confidential | Encryption, retention policy |
| Security alerts | Highly Confidential | Encryption, strict access control |

### Encryption

#### At Rest

**Azure Storage:**
```bash
# Enable encryption (default for new accounts)
az storage account update \
  --name ghcpdashboardsa \
  --resource-group my-rg \
  --encryption-services blob

# Use customer-managed keys (optional)
az storage account update \
  --name ghcpdashboardsa \
  --encryption-key-vault https://mykv.vault.azure.net \
  --encryption-key-name mykey
```

**AWS S3:**
```bash
# Enable default encryption
aws s3api put-bucket-encryption \
  --bucket ghcp-dashboard-raw \
  --server-side-encryption-configuration \
  '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'

# Or use KMS
aws s3api put-bucket-encryption \
  --bucket ghcp-dashboard-raw \
  --server-side-encryption-configuration \
  '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"aws:kms","KMSMasterKeyID":"arn:aws:kms:..."},"BucketKeyEnabled":true}]}'
```

#### In Transit

Always use HTTPS:
```python
# GitHub API already uses HTTPS
# Ensure storage clients use HTTPS
conn_str = "DefaultEndpointsProtocol=https;..."  # Note: https

# Verify in code
assert storage_cfg.get("conn_str", "").startswith("DefaultEndpointsProtocol=https"), \
    "Connection string must use HTTPS"
```

### Data Minimization

Only collect and store necessary data:

```python
# Filter sensitive fields
def sanitize_user_data(user):
    return {
        'id': user['id'],
        'login': user['login'],
        'type': user['type'],
        # Exclude: email, name, company, location
    }

# Hash PII
import hashlib
def hash_email(email):
    return hashlib.sha256(email.encode()).hexdigest()
```

### Data Retention

Implement retention policies:

```python
# Delete data older than retention period
from datetime import datetime, timedelta

retention_days = 90
cutoff_date = datetime.now() - timedelta(days=retention_days)

# For local storage
for file in Path('raw').rglob('*.json'):
    if datetime.fromtimestamp(file.stat().st_mtime) < cutoff_date:
        file.unlink()

# For cloud storage, use lifecycle policies
```

**Azure Lifecycle Management:**
```bash
az storage account management-policy create \
  --account-name ghcpdashboardsa \
  --policy '{
    "rules": [{
      "enabled": true,
      "name": "delete-old-data",
      "type": "Lifecycle",
      "definition": {
        "filters": {"blobTypes": ["blockBlob"]},
        "actions": {
          "baseBlob": {
            "delete": {"daysAfterModificationGreaterThan": 90}
          }
        }
      }
    }]
  }'
```

## Network Security

### Restrict Access

**Azure Storage:**
```bash
# Restrict to specific virtual networks
az storage account network-rule add \
  --account-name ghcpdashboardsa \
  --vnet-name my-vnet \
  --subnet my-subnet

# Or restrict to specific IPs
az storage account network-rule add \
  --account-name ghcpdashboardsa \
  --ip-address 1.2.3.4
```

**AWS S3:**
```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "RestrictToVPC",
    "Effect": "Deny",
    "Principal": "*",
    "Action": "s3:*",
    "Resource": "arn:aws:s3:::ghcp-dashboard-raw/*",
    "Condition": {
      "StringNotEquals": {
        "aws:SourceVpc": "vpc-12345678"
      }
    }
  }]
}
```

### Use Private Endpoints

**Azure:**
```bash
# Create private endpoint
az network private-endpoint create \
  --name storage-private-endpoint \
  --resource-group my-rg \
  --vnet-name my-vnet \
  --subnet my-subnet \
  --private-connection-resource-id $(az storage account show --name ghcpdashboardsa --query id -o tsv) \
  --group-id blob \
  --connection-name storage-connection
```

**AWS:**
```bash
# Create VPC endpoint
aws ec2 create-vpc-endpoint \
  --vpc-id vpc-12345678 \
  --service-name com.amazonaws.us-east-1.s3 \
  --route-table-ids rtb-12345678
```

## Access Control

### Principle of Least Privilege

Grant minimal required permissions:

**Azure RBAC:**
```bash
# Grant Storage Blob Data Contributor only to specific users/apps
az role assignment create \
  --assignee user@example.com \
  --role "Storage Blob Data Contributor" \
  --scope /subscriptions/{sub-id}/resourceGroups/my-rg/providers/Microsoft.Storage/storageAccounts/ghcpdashboardsa/blobServices/default/containers/github-raw
```

**AWS IAM Policy:**
```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": [
      "s3:GetObject",
      "s3:PutObject"
    ],
    "Resource": "arn:aws:s3:::ghcp-dashboard-raw/raw/*"
  }]
}
```

### Power BI Row-Level Security (RLS)

Implement RLS to restrict data access:

```dax
-- In Power BI Desktop, create role "OrgViewer"
[org_login] = USERNAME() 
  || [org_login] IN LOOKUPVALUE(
       security_user_org[org_login],
       security_user_org[email],
       USERNAME()
     )

-- In Power BI Service, assign users to roles
```

### Separate Environments

Use different configurations for dev/test/prod:

```
environments/
  dev/
    enterprises.json
    secrets.json  # Dev tokens, test storage
  test/
    enterprises.json
    secrets.json  # Test tokens, test storage
  prod/
    enterprises.json
    secrets.json  # Prod tokens, prod storage (from Key Vault)
```

## Compliance and Auditing

### Enable Audit Logging

**Azure:**
```bash
# Enable Storage Analytics logging
az storage logging update \
  --services b \
  --log rwd \
  --retention 90 \
  --account-name ghcpdashboardsa
```

**AWS:**
```bash
# Enable S3 server access logging
aws s3api put-bucket-logging \
  --bucket ghcp-dashboard-raw \
  --bucket-logging-status \
  '{"LoggingEnabled":{"TargetBucket":"my-logs-bucket","TargetPrefix":"s3-access-logs/"}}'

# Enable CloudTrail for API logging
aws cloudtrail create-trail \
  --name ghcp-dashboard-trail \
  --s3-bucket-name my-audit-logs
```

### Monitor Access

Set up alerts for suspicious activity:

**Azure Monitor:**
```bash
# Alert on unusual access patterns
az monitor metrics alert create \
  --name high-blob-requests \
  --resource-group my-rg \
  --scopes $(az storage account show --name ghcpdashboardsa --query id -o tsv) \
  --condition "total Transactions > 10000" \
  --window-size 1h \
  --evaluation-frequency 5m
```

### GitHub Audit Log

Review GitHub audit logs regularly:

```python
# Fetch audit log in ingestion
audit = fetch_paginated(
    f"{base}/enterprises/{slug}/audit-log",
    token,
    params={
        "per_page": 100,
        "include": "all"
    }
)

# Monitor for:
# - token.created, token.removed (credential changes)
# - org.add_member, org.remove_member (access changes)
# - repo.access (repository permission changes)
```

### Compliance Requirements

Ensure compliance with relevant regulations:

**GDPR (if processing EU data):**
- Implement data subject access requests
- Support right to erasure
- Maintain data processing records
- Conduct DPIAs for high-risk processing

**SOC 2:**
- Document security controls
- Implement change management
- Regular security testing
- Incident response plan

**HIPAA (if healthcare data):**
- Not typically applicable unless processing PHI
- If needed: BAA with cloud provider, encryption, access logs

## Incident Response

### Have a plan:

1. **Detection**: Monitor for anomalies
2. **Containment**: Revoke compromised tokens immediately
3. **Eradication**: Remove unauthorized access
4. **Recovery**: Restore from clean backups if needed
5. **Lessons learned**: Update security controls

### Token Compromise Response:

```bash
# 1. Immediately revoke token in GitHub
# 2. Rotate to new token
# 3. Review audit logs for unauthorized access
# 4. Scan affected repositories for changes
# 5. Notify security team and stakeholders
```

## Security Checklist

- [ ] Use GitHub Apps or fine-grained PATs (not classic PATs)
- [ ] Store secrets in Key Vault (not in code or config files)
- [ ] Enable encryption at rest for storage
- [ ] Use HTTPS for all connections
- [ ] Implement least privilege access control
- [ ] Enable audit logging on all systems
- [ ] Set up data retention and deletion policies
- [ ] Configure network restrictions (firewall/VPC)
- [ ] Implement Row-Level Security in Power BI
- [ ] Separate dev/test/prod environments
- [ ] Regular security reviews and updates
- [ ] Documented incident response plan
- [ ] Regular token rotation schedule
- [ ] Monitor for leaked secrets in repositories
- [ ] Review and update permissions quarterly

## Additional Resources

- [GitHub Security Best Practices](https://docs.github.com/en/code-security)
- [Azure Security Best Practices](https://docs.microsoft.com/en-us/azure/security/fundamentals/best-practices-and-patterns)
- [AWS Security Best Practices](https://aws.amazon.com/security/best-practices/)
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
