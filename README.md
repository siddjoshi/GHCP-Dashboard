# Multi-Enterprise GitHub & Copilot Analytics

[![Tests](https://img.shields.io/badge/tests-passing-brightgreen)]()
[![License](https://img.shields.io/badge/license-MIT-blue)]()
[![Python](https://img.shields.io/badge/python-3.11+-blue)]()
[![ESSP](https://img.shields.io/badge/ESSP-Aligned-purple)]()
[![Version](https://img.shields.io/badge/version-2.0-orange)]()

**Enterprise-grade analytics platform** for GitHub Enterprise Cloud that ingests data from multiple GitHub enterprises into a data warehouse and provides comprehensive Power BI dashboards for engineering intelligence, Copilot ROI, and DevOps metrics aligned with the **GitHub Engineering Systems Success Playbook (ESSP)**.

## 🌟 Key Features

### Core Capabilities
- ✅ **Multi-Enterprise Support**: Aggregate data across multiple GitHub Enterprise Cloud instances
- ✅ **Copilot ROI Analytics**: Track seat assignments, usage metrics, adoption trends, and quantified ROI
- ✅ **GHAS Security**: Monitor code scanning alerts, Dependabot vulnerabilities, and security posture
- ✅ **Developer Productivity**: Individual developer lines of code, commits, PRs, and productivity scores
- ✅ **Team Analytics**: Team-level metrics, velocity comparisons, and Copilot adoption by team

### Advanced Analytics (NEW in v2.0)
- 🎯 **DORA Metrics**: Deployment frequency, change lead time, change failure rate
- 🎯 **Developer Attribution**: Track lines of code, commits, and contributions by individual developer
- 🎯 **Team Hierarchies**: Team membership tracking and team-based reporting
- 🎯 **CI/CD Metrics**: Workflow success rates, build times, automation adoption
- 🎯 **Daily Aggregations**: Pre-computed developer activity for fast dashboard performance
- 🎯 **80+ DAX Measures**: Comprehensive Power BI measures for all ESSP metrics

### Technical Features
- **Flexible Storage**: Local, Azure Data Lake Storage (ADLS), or Amazon S3 backends
- **Power BI Integration**: Production-ready semantic model with 16 tables and 80+ DAX measures
- **Rate Limit Aware**: Intelligent retry logic with exponential backoff
- **Automated Pipeline**: GitHub Actions workflow for scheduled data ingestion
- **ESSP Aligned**: 85% coverage of GitHub Engineering Systems Success Playbook metrics

## 📋 Documentation

### 🎯 Essential Guides
- **[docs/ENHANCEMENT_SUMMARY.md](docs/ENHANCEMENT_SUMMARY.md)** – 🆕 v2.0 enhancements, new features, and migration guide
- **[docs/ANALYSIS_AND_IMPROVEMENTS.md](docs/ANALYSIS_AND_IMPROVEMENTS.md)** – 🆕 Gap analysis and ESSP alignment
- **[docs/SETUP.md](docs/SETUP.md)** – Complete setup and deployment guide
- **[powerbi/DASHBOARD_GUIDE.md](powerbi/DASHBOARD_GUIDE.md)** – Step-by-step dashboard creation
- **[powerbi/DAX_MEASURES_COMPREHENSIVE.md](powerbi/DAX_MEASURES_COMPREHENSIVE.md)** – 🆕 80+ DAX measures for all metrics

### 📊 NEW: Copilot User Usage Analytics
- **[docs/SOLUTION_OVERVIEW.md](docs/SOLUTION_OVERVIEW.md)** – 🎯 Complete solution overview and quick start
- **[docs/USER_USAGE_TRANSFORM.md](docs/USER_USAGE_TRANSFORM.md)** – User-level data aggregation guide
- **[docs/POWERBI_USER_USAGE_DASHBOARD.md](docs/POWERBI_USER_USAGE_DASHBOARD.md)** – Comprehensive Power BI dashboard guide (829 lines)
- **[docs/POWERBI_QUICK_REFERENCE.md](docs/POWERBI_QUICK_REFERENCE.md)** – Quick reference for rapid dashboard creation

### 📚 Technical Reference
- **[docs/API.md](docs/API.md)** – Python API documentation
- **[powerbi/model.md](powerbi/model.md)** – Complete data model with 16 tables
- **[sql/schema.sql](sql/schema.sql)** – Data warehouse star schema DDL
- **[docs/architecture.md](docs/architecture.md)** – High-level architecture diagram
- **[docs/TESTING.md](docs/TESTING.md)** – Testing guide and test documentation

### 🔒 Security & Operations
- **[docs/SECURITY.md](docs/SECURITY.md)** – Security best practices
- **[docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)** – Common issues and solutions
- **[config/](config/)** – Configuration templates for enterprises, secrets, and org mappings

### 🧪 Code & Tests
- **[etl/](etl/)** – Python ingestion and transformation pipeline
- **[tests/](tests/)** – Comprehensive test suite with 56 tests
- **[.github/workflows/ingest.yml](.github/workflows/ingest.yml)** – Automated ingestion workflow

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r etl/requirements.txt
```

### 2. Configure

Copy and edit configuration files:

```bash
# Configure enterprises
cp config/enterprises.json config/my-enterprises.json
# Edit: Add your enterprise slugs and org filters

# Configure secrets (DO NOT commit this file!)
cp config/secrets.example.json config/secrets.json
# Edit: Add your GitHub tokens and storage settings
```

**Minimal secrets.json:**
```json
{
  "ent_tokens": {
    "your-enterprise": "ghp_YourTokenHere"
  },
  "storage": {
    "backend": "local"
  }
}
```

### 3. Validate Configuration

```bash
python scripts/validate_config.py
```

### 4. Run ETL Pipeline

**Linux/macOS (bash):**
```bash
# Set config paths
export ENTERPRISE_CONFIG=config/my-enterprises.json
export SECRETS=config/secrets.json

# Ingest data from GitHub
python etl/ingest.py

# Transform into analytics-ready tables
python etl/transform.py

# NEW: Generate user-level Copilot usage summary
python etl/transform_user_usage.py <enterprise-slug>
```

**Windows (PowerShell):**
```powershell
# Set config paths
$env:ENTERPRISE_CONFIG = "config/my-enterprises.json"
$env:SECRETS = "config/secrets.json"

# Ingest data from GitHub
python -m etl.ingest

# Transform into analytics-ready tables
python -m etl.transform

# NEW: Generate user-level Copilot usage summary
python etl\transform_user_usage.py <enterprise-slug>
```

> ⚠️ **Note**: In PowerShell, use `$env:VARIABLE_NAME` to set environment variables. Do not use `set VARIABLE=value` as it creates shell variables that Python cannot access.

### 5. Set Up Power BI

1. Import `curated/*.csv` files into Power BI Desktop
2. Create relationships following [powerbi/model.md](powerbi/model.md)
3. Add DAX measures from the model documentation
4. **Follow the comprehensive [Power BI Dashboard Guide](powerbi/DASHBOARD_GUIDE.md)** for step-by-step dashboard creation
5. Build dashboards (Executive, Engineering Manager, Developer)
6. Publish to Power BI Service

## 📊 What Data Is Collected?

### Enterprise Level
- Enterprise metadata and settings
- Organization list and details
- Copilot seat assignments and usage metrics
- Audit logs for compliance and security

### Organization Level
- Repository inventory
- **🆕 Team structure and membership** (dim_team, bridge_team_user)
- **🆕 Team-to-developer relationships**
- Copilot adoption by org and team

### Repository Level
- Pull requests (state, lead time, review time)
- Commits (author, files changed, additions/deletions)
- Issues (state, creation/close dates, SLA tracking)
- Code scanning alerts (severity, status, resolution time)
- Dependabot alerts (vulnerabilities, dependencies)
- **🆕 Deployments** (environment, ref, creator, status)
- **🆕 GitHub Actions workflow runs** (success/failure, duration, actor)
- **🆕 Branch protection rules** (compliance tracking)

### Aggregated Metrics (NEW)
- **🆕 Developer activity daily rollups** (lines of code, commits, PRs by developer)
- **🆕 Team-level aggregations** (team velocity, productivity scores)

## 📈 Analytics & Metrics

### 🎯 DORA Metrics (NEW)
- **Deployment Frequency** - Deployments per day/week
- **Change Lead Time** - Time from commit to production
- **Change Failure Rate** - % of deployments causing failures
- **Mean Time to Recovery** - Time to recover from incidents
- **DORA Performance Level** - Elite/High/Medium/Low classification

### 💼 Developer & Team Metrics (NEW)
- **Lines of Code by Developer** - Additions, deletions, net lines
- **Developer Productivity Score** - Weighted score across activities
- **Developer Rankings** - Top contributors by LOC, commits, PRs
- **Team Velocity** - PRs merged per week by team
- **Team Size & Composition** - Active members per team
- **Lines per Developer (Team Avg)** - Normalized team productivity
- **Copilot Adoption by Team** - % of team members using Copilot

### 🤖 Copilot ROI
- Acceptance rate (suggestions accepted / offered)
- Active users (daily, weekly, monthly)
- Lines of code generated vs. written
- **🆕 Time saved (hours)** - Based on lines accepted
- **🆕 Cost savings ($)** - ROI calculation with configurable assumptions
- **🆕 Adoption rate by team** - Team-level Copilot usage
- Adoption trends by language and editor

### 🚀 Developer Productivity
- PR lead time (creation to merge)
- Time to first review
- Commit frequency per developer
- PR merge rate
- Files changed per commit
- Review responsiveness
- **🆕 Daily activity tracking** - Developer-level daily metrics

### 🔧 CI/CD & Automation (NEW)
- **Workflow Success Rate** - % of successful workflow runs
- **Average Build Time** - Mean/median build duration
- **Failed Builds** - Count and trend of failures
- **CI/CD Adoption Rate** - % of repos with automation

### 🔒 Security Posture
- Open vulnerability count by severity (Critical/High/Medium/Low)
- Mean time to resolution (MTTR)
- SLA breach rate
- Vulnerability reduction trend
- Security alert backlog
- **🆕 Compliance tracking** - Branch protection adherence

### 📊 Engineering Intelligence
- Team velocity comparison
- Repository health scores (activity, staleness)
- Technical debt indicators
- Contribution patterns
- Cross-team collaboration
- **🆕 Stale repository identification** - No commits in 90+ days

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Run all tests
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ --cov=etl --cov-report=html

# Run specific module
python -m pytest tests/test_common.py -v
```

All 56 tests should pass (32 original + 24 new). See [docs/TESTING.md](docs/TESTING.md) for details.

## 🏗️ Architecture

```
┌─────────────────┐
│ GitHub          │
│ Enterprises     │──┐
└─────────────────┘  │
                     │ GitHub APIs
┌─────────────────┐  │ (REST/GraphQL)
│ Python ETL      │◄─┘
│ (Rate Limit     │
│  Aware)         │
└────────┬────────┘
         │
         ├──► Raw Zone (JSON)
         │    ├─ Local
         │    ├─ Azure ADLS
         │    └─ AWS S3
         │
         ├──► Transform Layer
         │    └─ Star Schema
         │
         └──► Curated Zone
              ├─ Dimension Tables
              └─ Fact Tables
                     │
                     ▼
              ┌─────────────┐
              │  Power BI   │
              │  Dashboards │
              └─────────────┘
```

See [docs/architecture.md](docs/architecture.md) for detailed architecture.

## 🔐 Security

**Important Security Notes:**

- ⚠️ **Never commit secrets to Git** – Use `.gitignore` for `config/secrets.json`
- 🔑 **Use GitHub Apps in production** – Better than Personal Access Tokens
- 🗝️ **Store secrets in Key Vaults** – Azure Key Vault or AWS Secrets Manager
- 🔒 **Enable encryption** – At rest and in transit
- 👥 **Implement RLS** – Row-Level Security in Power BI
- 📝 **Enable audit logging** – Track all access and changes

See [docs/SECURITY.md](docs/SECURITY.md) for comprehensive security best practices.

## 📖 Documentation

| Document | Description |
|----------|-------------|
| [SETUP.md](docs/SETUP.md) | Step-by-step setup instructions with prerequisites |
| [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | Common issues and their solutions |
| [API.md](docs/API.md) | Python module and function documentation |
| [SECURITY.md](docs/SECURITY.md) | Security best practices and compliance |
| [TESTING.md](docs/TESTING.md) | How to run and write tests |
| [architecture.md](docs/architecture.md) | System architecture and data flow |

## 🔄 Automation

The included GitHub Actions workflow automatically runs the ETL pipeline on a schedule:

```yaml
# Runs every 6 hours
on:
  schedule:
    - cron: "0 */6 * * *"
```

**Setup:**
1. Add repository secrets for `ENTERPRISE_CONFIG_JSON` and `SECRETS_JSON`
2. Enable GitHub Actions in repository settings
3. Monitor runs in the Actions tab

See [.github/workflows/ingest.yml](.github/workflows/ingest.yml) for details.

## 🛠️ Development

### Project Structure

```
GHCP-Dashboard/
├── config/              # Configuration files
│   ├── enterprises.json
│   ├── org-mappings.json
│   └── secrets.example.json
├── docs/                # Documentation
│   ├── ANALYSIS_AND_IMPROVEMENTS.md  # 🆕 Gap analysis & roadmap
│   ├── ENHANCEMENT_SUMMARY.md        # 🆕 v2.0 implementation guide
│   ├── SETUP.md
│   ├── TROUBLESHOOTING.md
│   ├── API.md
│   ├── SECURITY.md
│   ├── TESTING.md
│   └── architecture.md
├── etl/                 # ETL pipeline
│   ├── common.py        # GitHub API utilities
│   ├── storage.py       # Storage abstraction
│   ├── ingest.py        # 🆕 Enhanced data ingestion (7 new endpoints)
│   ├── transform.py     # 🆕 Enhanced transformations (5 new functions)
│   └── requirements.txt # Python dependencies
├── powerbi/             # Power BI model
│   ├── DAX_MEASURES_COMPREHENSIVE.md  # 🆕 80+ DAX measures
│   ├── DASHBOARD_GUIDE.md
│   └── model.md
├── scripts/             # Utility scripts
│   └── validate_config.py
├── sql/                 # Database schema
│   └── schema.sql       # 🆕 5 new tables (teams, dev activity, deployments, workflows)
├── tests/               # Test suite (56 tests)
│   ├── fixtures/        # Test data
│   ├── test_common.py
│   ├── test_storage.py
│   ├── test_ingest.py
│   ├── test_transform_copilot.py  # 🆕
│   └── test_transform.py
└── .github/
    └── workflows/
        └── ingest.yml   # CI/CD automation
```

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes and add tests
4. Run tests: `python -m pytest tests/ -v`
5. Validate config: `python scripts/validate_config.py`
6. Submit a pull request

## 📋 Requirements

### Software
- Python 3.11 or higher
- Power BI Desktop (for report development)
- Power BI Service (for deployment)

### GitHub Access
- Enterprise owner or admin access
- Personal Access Token or GitHub App with scopes:
  - `admin:enterprise`, `admin:org`, `repo`, `copilot`
  - Or fine-grained equivalent permissions

### Storage (choose one)
- Local filesystem (testing)
- Azure Data Lake Storage with appropriate permissions
- Amazon S3 with IAM credentials

## 🎯 Use Cases

### Executive Leadership
- **Copilot ROI**: Measure adoption and productivity gains
- **Security posture**: Track vulnerability trends and compliance
- **Cross-enterprise comparison**: Benchmark teams and orgs

### Engineering Managers
- **Team velocity**: Monitor PR throughput and commit activity
- **Quality metrics**: Review time, test coverage, alert resolution
- **Copilot adoption**: Track usage by team, repo, and language
- **Resource planning**: Identify bottlenecks and capacity needs

### Developers
- **Personal insights**: Track your Copilot usage and contributions
- **Benchmarking**: Compare against team and org averages
- **Career growth**: Demonstrate impact with data

### Security Teams
- **Vulnerability management**: Prioritize and track remediation
- **Compliance reporting**: Generate audit-ready reports
- **Trend analysis**: Identify recurring security issues

## 🐛 Troubleshooting

Common issues and quick fixes:

| Issue | Solution |
|-------|----------|
| `401 Unauthorized` | Check token is valid and not expired |
| `403 Rate limit` | Wait for reset or reduce scope |
| Configuration errors | Run `python scripts/validate_config.py` |
| Import errors | Ensure you're in the repo root directory |
| Storage access denied | Verify credentials and permissions |

See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) for detailed solutions.

## 📄 License

MIT License - feel free to use and modify for your organization.

## 🤝 Support

- **Issues**: Create an issue in the GitHub repository
- **Documentation**: Check the `docs/` folder for detailed guides
- **Enterprise support**: Contact your GitHub account team

## 📖 Documentation

### 🆕 v2.0 Documentation
- **[WHATS_NEW_V2.md](docs/WHATS_NEW_V2.md)** - Complete v2.0 feature overview and quick start
- **[MIGRATION_CHECKLIST.md](docs/MIGRATION_CHECKLIST.md)** - Step-by-step migration guide from v1.x
- **[ENHANCEMENT_SUMMARY.md](docs/ENHANCEMENT_SUMMARY.md)** - Technical implementation details
- **[ANALYSIS_AND_IMPROVEMENTS.md](docs/ANALYSIS_AND_IMPROVEMENTS.md)** - Gap analysis and roadmap

### General Documentation
- **[GETTING_STARTED.md](docs/GETTING_STARTED.md)** - Quick start tutorial
- **[SETUP.md](docs/SETUP.md)** - Detailed setup instructions
- **[API.md](docs/API.md)** - GitHub API reference
- **[architecture.md](docs/architecture.md)** - System architecture
- **[SECURITY.md](docs/SECURITY.md)** - Security best practices
- **[TESTING.md](docs/TESTING.md)** - Testing guidelines
- **[TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)** - Common issues and solutions

### Power BI Documentation
- **[Power BI Dashboard Guide](powerbi/DASHBOARD_GUIDE.md)** - Comprehensive dashboard creation guide
- **[DAX_MEASURES_COMPREHENSIVE.md](powerbi/DAX_MEASURES_COMPREHENSIVE.md)** - 🆕 80+ DAX measure formulas
- **[model.md](powerbi/model.md)** - Data model overview

## 🎓 Additional Resources

- [GitHub Engineering Systems Success Playbook](https://github.com/github/engineering-systems-success-playbook)
- [GitHub Enterprise Cloud Documentation](https://docs.github.com/en/enterprise-cloud@latest)
- [GitHub Copilot Analytics](https://docs.github.com/en/copilot/managing-github-copilot-in-your-organization)
- [Power BI Documentation](https://docs.microsoft.com/en-us/power-bi/)
- [GitHub Advanced Security](https://docs.github.com/en/get-started/learning-about-github/about-github-advanced-security)
- [DORA Metrics Research](https://dora.dev/)

---

**Note**: PATs are supported for demo purposes. For production deployments, prefer GitHub Apps with least-privilege scopes for enhanced security and reliability. See [docs/SECURITY.md](docs/SECURITY.md) for details.

