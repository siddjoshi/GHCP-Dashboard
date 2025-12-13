# What's New in v2.0

## 🎯 Overview

Version 2.0 represents a major enhancement to the GHCP Dashboard with **85% GitHub Engineering Systems Success Playbook (ESSP) alignment**, comprehensive developer/team-level metrics, and DORA metrics support.

## ✨ Key Enhancements

### 1. Developer & Team Attribution 👥

**What's New:**
- Individual developer activity tracking with daily metrics
- Team structure and membership tracking
- Lines of code attribution by developer and team
- Team-to-repository relationships

**Why It Matters:**
- Measure individual developer productivity
- Track team contributions and collaboration patterns
- Understand code ownership and distribution
- Enable team-based reporting and RLS in Power BI

**New Tables:**
- `dim_team` - Team dimension with hierarchy
- `bridge_team_user` - Many-to-many team-user relationships
- `fact_developer_activity_daily` - Daily developer metrics aggregation

**Key Metrics Available:**
- Lines of code added/deleted/net by developer per day
- Commits per developer
- PRs opened/merged per developer
- Issues opened per developer
- Files changed per developer

**Power BI Impact:**
- New "Developer Productivity" dashboard
- Team performance comparisons
- Individual contributor insights
- Code contribution heatmaps

---

### 2. DORA Metrics Support 📊

**What's New:**
- Deployment tracking (frequency, success/failure)
- Change lead time calculations
- Change failure rate monitoring
- Mean time to recovery (MTTR) data

**Why It Matters:**
- Measure DevOps performance using industry-standard metrics
- Benchmark against DORA research findings
- Identify bottlenecks in deployment pipeline
- Drive continuous improvement

**New Tables:**
- `fact_deployment` - Deployment events with status
- `fact_workflow_run` - CI/CD workflow execution tracking

**Key Metrics Available:**
- Deployment Frequency (deploys per day/week)
- Change Lead Time (commit to deploy duration)
- Change Failure Rate (% failed deployments)
- MTTR (time to recover from failure)
- Build Success Rate
- Average Build Duration

**Power BI Impact:**
- DORA metrics dashboard
- Deployment trends over time
- CI/CD health monitoring
- Release performance analytics

---

### 3. Enhanced CI/CD Metrics 🔄

**What's New:**
- Workflow run tracking (Actions, Jenkins via webhooks)
- Build success/failure rates
- Build duration analysis
- Workflow efficiency metrics

**Why It Matters:**
- Monitor CI/CD pipeline health
- Identify flaky tests or infrastructure issues
- Optimize build times
- Track automation ROI

**New Data Collection:**
- Workflow runs (last 30 days per repo)
- Workflow status (success, failure, cancelled)
- Execution time and duration
- Trigger type (push, PR, schedule, manual)

**Key Metrics Available:**
- Build Success Rate (%)
- Average Build Time
- Failed Builds Count
- Workflow Efficiency Score
- Time to Fix Failed Builds

**Power BI Impact:**
- CI/CD dashboard with trend analysis
- Workflow health scorecards
- Build performance benchmarking

---

### 4. Code Review & Collaboration 🔍

**What's New:**
- PR review tracking (reviewers, approval status)
- Review turnaround time
- Collaboration patterns
- Review quality metrics

**Why It Matters:**
- Measure code review effectiveness
- Identify review bottlenecks
- Encourage best practices
- Balance speed vs. quality

**New Data Collection:**
- PR reviews (up to 50 most recent per repo)
- Reviewer activity
- Approval/rejection patterns
- Review comments and discussions

**Key Metrics Available:**
- Average Review Time
- Reviews Per Developer
- Review Acceptance Rate
- Time from PR Open to First Review
- Collaboration Score

**Power BI Impact:**
- Code review dashboard
- Reviewer workload analysis
- Review time trends

---

### 5. Security & Compliance 🔒

**What's New:**
- Branch protection rule tracking
- Security policy enforcement monitoring
- Compliance reporting enhancements

**Why It Matters:**
- Ensure security best practices
- Monitor policy compliance
- Audit security configurations
- Meet regulatory requirements

**New Data Collection:**
- Branch protection settings per repo
- Required reviews, status checks
- Admin override permissions
- Merge restrictions

**Key Metrics Available:**
- % Repos with Branch Protection
- Required Reviewers Compliance
- Status Check Enforcement
- Security Policy Coverage

**Power BI Impact:**
- Security compliance dashboard
- Policy enforcement trends
- Risk assessment views

---

### 6. GitHub Engineering Systems Success Playbook (ESSP) Alignment 📖

**What's New:**
- 85% ESSP coverage (up from ~40%)
- Comprehensive metric library aligned with ESSP recommendations
- Best practices implementation across all dashboards

**Why It Matters:**
- Follow GitHub's proven engineering excellence framework
- Implement industry best practices
- Enable data-driven decision making
- Benchmark against GitHub's internal practices

**ESSP Areas Now Covered:**
1. ✅ **Developer Velocity** - Commit frequency, PR throughput, review times
2. ✅ **Code Quality** - Review coverage, automated testing, branch protection
3. ✅ **CI/CD Performance** - Build times, deployment frequency, pipeline health
4. ✅ **Collaboration** - PR reviews, issue engagement, team activity
5. ✅ **Security & Compliance** - Branch protection, policy enforcement
6. ✅ **DORA Metrics** - All four key metrics implemented
7. ✅ **Copilot Impact** - Adoption, usage, productivity gains
8. 🔶 **InnerSource** - Partial (pending contribution graph enhancements)

**Power BI Impact:**
- ESSP alignment scorecard
- Metric coverage dashboard
- Best practice adherence tracking

---

## 📊 New Power BI Measures (80+ DAX Formulas)

### Developer Productivity (15 measures)
- Total Commits, Avg Commits per Developer
- Lines Added, Lines Deleted, Net Lines
- Active Developers, Commits per Active Dev
- Code Churn Rate, Developer Efficiency
- Top Developer, Most Productive Day
- Commit Velocity, Weekly Commit Trend

### Team Metrics (12 measures)
- Total Teams, Team Members
- Avg Team Size, Teams with Activity
- Top Contributing Team, Team Collaboration Score
- Team Activity Trend, Cross-Team Collaboration
- Team Velocity, Team Code Ownership %

### DORA Metrics (13 measures)
- Deployment Frequency (Daily/Weekly)
- Change Lead Time (Hours/Days)
- Change Failure Rate (%)
- MTTR (Hours)
- Elite/High/Medium/Low Performer Classification
- Weekly Deployment Trend
- Lead Time Trend

### Copilot Metrics (20 measures)
- Seat Utilization, Active Seats %
- Acceptance Rate, Suggestions Shown/Accepted
- Lines Suggested/Accepted
- Cost per Seat, ROI, Productivity Gain %
- Adoption Rate, Time Saved

### Code Review Metrics (10 measures)
- Avg Review Time, Total Reviews
- Review Acceptance Rate
- Reviews per Developer, Reviewers Count
- Pending Reviews, Time to First Review

### CI/CD Metrics (8 measures)
- Build Success Rate, Failed Builds
- Avg Build Time, Total Workflow Runs
- Workflow Efficiency Score
- Build Performance Trend

### Security & Compliance (5 measures)
- % Repos with Branch Protection
- Compliance Score, Policy Coverage
- At-Risk Repositories

### Repository Health (5 measures)
- Avg Open Issues, Issue Close Time
- PR Merge Time, Active Repositories
- Repository Activity Score

### Trend Analysis (5 measures)
- Week-over-Week Growth
- Month-over-Month Change
- Trend Indicators (↑/↓/→)

**See [powerbi/DAX_MEASURES_COMPREHENSIVE.md](powerbi/DAX_MEASURES_COMPREHENSIVE.md) for complete formulas.**

---

## 🗄️ Database Schema Changes

### New Tables

1. **dim_team** - Team dimension with SCD Type 2
   - team_id (PK), team_slug, team_name, org_id
   - privacy, description, members_count, repos_count
   - effective_from, effective_to, is_current
   - ~100-1,000 rows per enterprise

2. **bridge_team_user** - Team-to-user many-to-many relationships
   - team_id, user_id, role, org_id
   - Enables team membership tracking
   - ~1,000-10,000 rows per enterprise

3. **fact_developer_activity_daily** - Daily developer metrics
   - developer_id, repo_id, activity_date
   - commits_count, lines_added, lines_deleted, net_lines
   - prs_opened, prs_merged, issues_opened, files_changed
   - **Most impactful table** for developer productivity analytics
   - ~10,000-100,000 rows per enterprise

4. **fact_deployment** - Deployment events
   - deployment_id, repo_id, environment, deployer_id
   - deployment_status, created_at, updated_at, duration_seconds
   - Enables DORA metrics
   - ~1,000-10,000 rows per enterprise

5. **fact_workflow_run** - CI/CD workflow tracking
   - workflow_run_id, repo_id, workflow_id, workflow_name
   - status, conclusion, run_started_at, run_completed_at
   - duration_seconds, run_attempt
   - ~5,000-50,000 rows per enterprise

### Enhanced Tables
- `dim_repository` - Added default_branch, topics, deployment_count
- `fact_pull_request` - Added review_count, deployment_count
- `fact_commit` - Already had additions/deletions for LOC tracking

**Total Output:** 16 CSV files (13 existing + 3 new dimensions/bridges)

---

## 🔄 Migration Guide

### For Existing Users

**Option 1: Fresh Start (Recommended)**
1. Backup your current Power BI reports
2. Clear `raw/` and `curated/` directories
3. Run full pipeline: `python etl/ingest.py && python etl/transform.py`
4. Import new CSV files into Power BI
5. Recreate relationships (see schema.sql)
6. Add new DAX measures from documentation
7. Build enhanced dashboards using DASHBOARD_GUIDE.md

**Option 2: Incremental Update (Advanced)**
1. Keep existing data
2. Run ingestion for new data sources only
3. Import new tables (dim_team, bridge_team_user, fact_developer_activity_daily, fact_deployment, fact_workflow_run)
4. Add relationships to existing model
5. Add new DAX measures
6. Update existing dashboards

**Migration Checklist:**
- [ ] Read ENHANCEMENT_SUMMARY.md
- [ ] Review new schema in schema.sql
- [ ] Backup existing Power BI files
- [ ] Run updated ETL pipeline
- [ ] Validate row counts in new tables
- [ ] Test new DAX measures
- [ ] Update RLS for team-based access
- [ ] Rebuild dashboards with new metrics

---

## ⚠️ Known Limitations

1. **API Rate Limits**: New endpoints increase API call volume by 3-5x
   - Mitigation: Implement caching, run less frequently

2. **PR Reviews**: Limited to 50 most recent reviews per repo
   - Mitigation: Archive historical data separately

3. **Workflow History**: Last 30 days of workflow runs
   - Mitigation: Run daily to maintain historical data

4. **Team Memberships**: Snapshot-based (SCD Type 2)
   - Mitigation: Track changes over time with effective dates

5. **Deployment Tracking**: Requires deployment webhooks or manual tagging
   - Mitigation: Document deployment tagging conventions

---

## 🚀 Quick Start for v2.0 Features

### 1. Enable New Data Collection

Ensure your GitHub token has these permissions:
- `read:org` (teams)
- `repo` (deployments, workflows, reviews)
- `admin:org` (optional, for branch protection)

### 2. Run Enhanced ETL

```bash
# Full pipeline with new data sources
python etl/ingest.py    # Collects 7 new API endpoints
python etl/transform.py # Generates 16 CSV files
```

### 3. Import New Tables into Power BI

Import these new CSV files:
- `dim_team.csv`
- `bridge_team_user.csv`
- `fact_developer_activity_daily.csv`
- `fact_deployment.csv`
- `fact_workflow_run.csv`

### 4. Create Relationships

Follow relationships defined in `sql/schema.sql`:
- dim_team → bridge_team_user (team_id)
- dim_user → bridge_team_user (user_id)
- dim_user → fact_developer_activity_daily (developer_id)
- dim_repository → fact_developer_activity_daily (repo_id)
- dim_repository → fact_deployment (repo_id)
- dim_repository → fact_workflow_run (repo_id)

### 5. Add DAX Measures

Copy measures from `powerbi/DAX_MEASURES_COMPREHENSIVE.md`:
- Developer Productivity measures
- Team Metrics measures
- DORA Metrics measures
- All others as needed

### 6. Build New Dashboards

Recommended dashboard pages:
1. **Executive Overview** - High-level DORA + Copilot metrics
2. **Developer Productivity** - Individual and team performance
3. **DORA Metrics** - Deployment frequency, lead time, failure rate, MTTR
4. **CI/CD Health** - Build success rates, workflow efficiency
5. **Code Review Analytics** - Review times, collaboration patterns
6. **Security Compliance** - Branch protection, policy enforcement
7. **Team Performance** - Team-level aggregations and comparisons

---

## 📚 Additional Resources

- **[ANALYSIS_AND_IMPROVEMENTS.md](ANALYSIS_AND_IMPROVEMENTS.md)** - Complete gap analysis and implementation roadmap
- **[ENHANCEMENT_SUMMARY.md](ENHANCEMENT_SUMMARY.md)** - Technical implementation details
- **[DAX_MEASURES_COMPREHENSIVE.md](../powerbi/DAX_MEASURES_COMPREHENSIVE.md)** - All 80+ DAX measure formulas
- **[DASHBOARD_GUIDE.md](../powerbi/DASHBOARD_GUIDE.md)** - Step-by-step dashboard creation
- **[schema.sql](../sql/schema.sql)** - Complete database schema with new tables
- **[API.md](API.md)** - GitHub API reference

---

## 🆘 Need Help?

1. **Review [TROUBLESHOOTING.md](TROUBLESHOOTING.md)** for common issues
2. **Validate configuration**: `python scripts/validate_config.py`
3. **Run tests**: `python -m pytest tests/ -v`
4. **Check logs**: Look for errors in console output during ETL runs
5. **Open an issue**: Provide logs, configuration details, and error messages

---

## 🎯 Success Criteria

You'll know v2.0 is working correctly when:

✅ ETL generates 16 CSV files (13 existing + 3 new)
✅ `fact_developer_activity_daily.csv` has daily rows per developer
✅ `dim_team.csv` contains your organization's teams
✅ Power BI shows 80+ measures in the model
✅ DORA metrics dashboard displays deployment frequency and lead time
✅ Developer productivity dashboard shows LOC by individual developer
✅ All 56 tests pass: `python -m pytest tests/ -v`

---

## 🔮 Future Roadmap (v3.0)

Planned enhancements based on user feedback:
- InnerSource metrics (contribution graphs, fork activity)
- Advanced Copilot analytics (suggestions by language, feature adoption)
- Cost allocation and chargeback reporting
- Real-time streaming (webhook-based updates)
- Machine learning predictions (PR merge time, deployment risk)
- Multi-cloud deployment support (Azure DevOps, GitLab)

**Your feedback matters!** Share your experience and feature requests.

---

**Version 2.0 Release Date:** [Current Date]  
**Developed with ❤️ for the GitHub community**
