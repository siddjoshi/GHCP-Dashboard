# Getting Started - Quick Reference

Welcome to the GHCP Dashboard! This guide will help you get started quickly.

## 🚀 5-Minute Quick Start

### Step 1: Install Dependencies (1 min)
```bash
pip install -r etl/requirements.txt
```

### Step 2: Configure (2 min)
```bash
# Copy configuration templates
cp config/secrets.example.json config/secrets.json

# Edit secrets.json with your GitHub token
# Minimum required:
{
  "ent_tokens": {
    "your-enterprise": "ghp_YourActualTokenHere"
  },
  "storage": {
    "backend": "local"
  }
}
```

### Step 3: Validate (30 sec)
```bash
python scripts/validate_config.py
```

### Step 4: Run ETL (1 min)

**Linux/macOS (bash):**
```bash
export ENTERPRISE_CONFIG=config/enterprises.json
export SECRETS=config/secrets.json
python etl/ingest.py
python etl/transform.py
```

**Windows (PowerShell):**
```powershell
$env:ENTERPRISE_CONFIG = "config/enterprises.json"
$env:SECRETS = "config/secrets.json"
python -m etl.ingest
python -m etl.transform
```

### Step 5: Verify (30 sec)
```bash
ls -lh raw/
ls -lh curated/
```

## 📖 Full Documentation

| I want to... | Read this document |
|--------------|-------------------|
| **Deploy to production** | [SETUP.md](SETUP.md) |
| **Fix an error** | [TROUBLESHOOTING.md](TROUBLESHOOTING.md) |
| **Understand the code** | [API.md](API.md) |
| **Secure my deployment** | [SECURITY.md](SECURITY.md) |
| **Run or write tests** | [TESTING.md](TESTING.md) |
| **See what's been validated** | [VALIDATION_SUMMARY.md](VALIDATION_SUMMARY.md) |

## ✅ What's Been Validated

This solution includes:
- ✅ **32 comprehensive tests** (100% passing)
- ✅ **Configuration validator** (checks your config files)
- ✅ **Complete documentation** (62+ KB covering all aspects)
- ✅ **Security best practices** (enterprise-ready guidance)
- ✅ **Bug fixes** (critical issues resolved)
- ✅ **Production ready** (tested and documented)

## 🎯 Common Use Cases

### I want to analyze Copilot usage
1. Set enterprise type to `"copilot-only"` in `config/enterprises.json`
2. Ensure token has `copilot` scope
3. Run ETL pipeline
4. Import `curated/fact_copilot_usage.csv` into Power BI
5. Use DAX measures from `powerbi/model.md`

### I want to track developer productivity
1. Set enterprise type to `"ghec"` in `config/enterprises.json`
2. Ensure token has `repo`, `admin:org` scopes
3. Run ETL pipeline
4. Import fact tables: `fact_pr.csv`, `fact_commit.csv`, `fact_issue.csv`
5. Build dashboards for PR velocity, lead time, review time

### I want to monitor security alerts
1. Set enterprise type to `"ghec"` in `config/enterprises.json`
2. Ensure token has `security_events` scope
3. Run ETL pipeline
4. Import `fact_ghas_alert.csv` into Power BI
5. Track vulnerabilities by severity, status, and resolution time

### I want to deploy to production
1. Read [SECURITY.md](SECURITY.md) for best practices
2. Use Azure Key Vault or AWS Secrets Manager for tokens
3. Configure cloud storage (ADLS or S3)
4. Set up GitHub Actions automation (`.github/workflows/ingest.yml`)
5. Follow [SETUP.md](SETUP.md) for complete deployment

## 🔧 Troubleshooting Quick Reference

| Problem | Quick Fix |
|---------|-----------|
| Tests failing | Run from repo root: `cd /path/to/GHCP-Dashboard` |
| Config errors | Run: `python scripts/validate_config.py` |
| Import errors | Check: `pip list` has all requirements |
| 401 errors | Verify token is valid and not expired |
| Rate limit | Wait or reduce scope in `org_allow` |

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for detailed solutions.

## 📊 What Data Is Collected

### Copilot Metrics
- Seat assignments (who has Copilot)
- Usage by user, editor, language, repo
- Suggestions offered vs. accepted (acceptance rate)
- Lines generated vs. written

### Developer Productivity
- Pull requests (lead time, review time, state)
- Commits (author, files, additions/deletions)
- Issues (creation, closure, SLA tracking)

### Security Posture
- Code scanning alerts (severity, status, MTTR)
- Dependabot alerts (vulnerabilities, dependencies)
- Security trends and backlog

## 🎓 Learning Path

### New to Python/ETL?
1. Start with [SETUP.md](SETUP.md) - step by step
2. Run the solution locally first
3. Use [TROUBLESHOOTING.md](TROUBLESHOOTING.md) when stuck
4. Review [API.md](API.md) to understand the code

### New to Power BI?
1. Import the CSV files from `curated/`
2. Follow `powerbi/model.md` for relationships
3. Copy the DAX measures provided
4. Start with simple charts, add complexity gradually

### Ready for Production?
1. Read [SECURITY.md](SECURITY.md) thoroughly
2. Set up cloud storage (ADLS or S3)
3. Use GitHub Apps instead of PATs
4. Configure automated scheduling
5. Implement Row-Level Security in Power BI

## 🧪 Testing Your Setup

### Verify Installation
```bash
python -m pytest tests/ -v
# Should show: 32 passed
```

### Test Configuration
```bash
python scripts/validate_config.py
# Should show: ✅ Validation PASSED
```

### Test End-to-End (Small Scale)

**Linux/macOS (bash):**
```bash
# Edit config/enterprises.json to limit to 1 org
export ENTERPRISE_CONFIG=config/enterprises.json
export SECRETS=config/secrets.json
python etl/ingest.py
python etl/transform.py
ls curated/  # Should see CSV files
```

**Windows (PowerShell):**
```powershell
# Edit config/enterprises.json to limit to 1 org
$env:ENTERPRISE_CONFIG = "config/enterprises.json"
$env:SECRETS = "config/secrets.json"
python -m etl.ingest
python -m etl.transform
Get-ChildItem curated/  # Should see CSV files
```

## 🆘 Getting Help

1. **Check documentation**: All guides are in `docs/` folder
2. **Run validator**: `python scripts/validate_config.py`
3. **Check tests**: `python -m pytest tests/ -v`
4. **Review errors**: Most errors have clear messages
5. **Search issues**: Check if someone else had the same problem
6. **Create issue**: Include error messages, config (no secrets!), and steps to reproduce

## 🎉 You're Ready!

The GHCP Dashboard solution is:
- **Tested**: 32 tests ensure everything works
- **Documented**: 62+ KB of guides cover every scenario
- **Validated**: Configuration validator catches errors early
- **Secure**: Best practices documented for enterprise deployment
- **Supported**: Comprehensive troubleshooting guide

Start with the 5-minute quick start above, then explore the full documentation as needed.

**Happy analyzing! 📊**

---

For the complete deployment guide, start with [SETUP.md](SETUP.md).
