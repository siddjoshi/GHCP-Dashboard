# Multi-Enterprise GitHub & Copilot Analytics

[![Tests](https://img.shields.io/badge/tests-passing-brightgreen)]()
[![License](https://img.shields.io/badge/license-MIT-blue)]()
[![Python](https://img.shields.io/badge/python-3.11+-blue)]()

Hybrid-ready reference implementation to ingest data from multiple GitHub enterprises (Copilot-only or full GHEC+GHAS) into a warehouse and expose a Power BI semantic model for comprehensive analytics and insights.

## 🌟 Features

- **Multi-Enterprise Support**: Aggregate data across multiple GitHub Enterprise Cloud instances
- **Copilot Analytics**: Track Copilot seat assignments, usage metrics, and adoption trends
- **GHAS Security**: Monitor code scanning alerts, Dependabot vulnerabilities, and security posture
- **Developer Productivity**: Analyze PR velocity, lead time, review time, and commit patterns
- **Flexible Storage**: Local, Azure Data Lake Storage (ADLS), or Amazon S3 backends
- **Power BI Integration**: Pre-built semantic model with DAX measures and dashboard templates
- **Rate Limit Aware**: Intelligent retry logic with exponential backoff
- **Automated Pipeline**: GitHub Actions workflow for scheduled data ingestion

## 📋 Contents

- **[docs/SETUP.md](docs/SETUP.md)** – Complete setup and deployment guide
- **[docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)** – Common issues and solutions
- **[docs/API.md](docs/API.md)** – Python API documentation
- **[docs/SECURITY.md](docs/SECURITY.md)** – Security best practices
- **[docs/TESTING.md](docs/TESTING.md)** – Testing guide and test documentation
- **[docs/architecture.md](docs/architecture.md)** – High-level architecture diagram and flow
- **[config/](config/)** – Configuration templates for enterprises, secrets, and org mappings
- **[etl/](etl/)** – Python ingestion and transformation pipeline
- **[sql/schema.sql](sql/schema.sql)** – Data warehouse star schema DDL
- **[powerbi/model.md](powerbi/model.md)** – Power BI semantic model, relationships, and DAX measures
- **[powerbi/DASHBOARD_GUIDE.md](powerbi/DASHBOARD_GUIDE.md)** – Comprehensive step-by-step dashboard creation guide
- **[tests/](tests/)** – Comprehensive test suite with 32 tests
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

```bash
# Set config paths
export ENTERPRISE_CONFIG=config/my-enterprises.json
export SECRETS=config/secrets.json

# Ingest data from GitHub
python etl/ingest.py

# Transform into analytics-ready tables
python etl/transform.py
```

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
- Team structure and membership
- Copilot adoption by org

### Repository Level
- Pull requests (state, lead time, review time)
- Commits (author, files changed, additions/deletions)
- Issues (state, creation/close dates, SLA tracking)
- Code scanning alerts (severity, status, resolution time)
- Dependabot alerts (vulnerabilities, dependencies)

## 📈 Analytics & Metrics

### Copilot ROI
- Acceptance rate (suggestions accepted / offered)
- Active users (daily, weekly, monthly)
- Lines of code generated vs. written
- Adoption trends by team, repo, language

### Developer Productivity
- PR lead time (creation to merge)
- Time to first review
- Deployment frequency
- Commit velocity
- Review responsiveness

### Security Posture
- Open vulnerability count by severity
- Mean time to resolution (MTTR)
- SLA breach rate
- Vulnerability reduction trend
- Security alert backlog

### Engineering Metrics
- Team velocity comparison
- Repository health scores
- Technical debt indicators
- Contribution patterns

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

All 32 tests should pass. See [docs/TESTING.md](docs/TESTING.md) for details.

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
│   ├── SETUP.md
│   ├── TROUBLESHOOTING.md
│   ├── API.md
│   ├── SECURITY.md
│   ├── TESTING.md
│   └── architecture.md
├── etl/                 # ETL pipeline
│   ├── common.py        # GitHub API utilities
│   ├── storage.py       # Storage abstraction
│   ├── ingest.py        # Data ingestion
│   ├── transform.py     # Data transformation
│   └── requirements.txt # Python dependencies
├── powerbi/             # Power BI model
│   └── model.md
├── scripts/             # Utility scripts
│   └── validate_config.py
├── sql/                 # Database schema
│   └── schema.sql
├── tests/               # Test suite
│   ├── fixtures/        # Test data
│   ├── test_common.py
│   ├── test_storage.py
│   ├── test_ingest.py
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

## 🎓 Additional Resources

- [GitHub Enterprise Cloud Documentation](https://docs.github.com/en/enterprise-cloud@latest)
- [GitHub Copilot Analytics](https://docs.github.com/en/copilot/managing-github-copilot-in-your-organization)
- [Power BI Documentation](https://docs.microsoft.com/en-us/power-bi/)
- [GitHub Advanced Security](https://docs.github.com/en/get-started/learning-about-github/about-github-advanced-security)

---

**Note**: PATs are supported for demo purposes. For production deployments, prefer GitHub Apps with least-privilege scopes for enhanced security and reliability. See [docs/SECURITY.md](docs/SECURITY.md) for details.

