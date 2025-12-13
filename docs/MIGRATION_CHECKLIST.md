# v2.0 Migration Checklist

## Overview

This checklist guides you through upgrading your GHCP Dashboard from v1.x to v2.0. Follow each step carefully to ensure a smooth migration.

**Estimated Time:** 2-4 hours  
**Complexity:** Intermediate  
**Recommended Approach:** Fresh start (Option 1)

---

## Pre-Migration Assessment

### 1. Review Current State

- [ ] Document your current Power BI reports and dashboards
- [ ] Take screenshots of key visualizations
- [ ] Export current DAX measures to a text file
- [ ] Note any custom RLS rules or security settings
- [ ] List any custom data transformations in Power Query
- [ ] Identify dependencies (scheduled refreshes, embedded reports, etc.)

### 2. Review New Features

- [ ] Read [WHATS_NEW_V2.md](WHATS_NEW_V2.md) completely
- [ ] Review [ENHANCEMENT_SUMMARY.md](ENHANCEMENT_SUMMARY.md)
- [ ] Understand new data model in [schema.sql](../sql/schema.sql)
- [ ] Browse new DAX measures in [powerbi/DAX_MEASURES_COMPREHENSIVE.md](../powerbi/DAX_MEASURES_COMPREHENSIVE.md)
- [ ] Identify which new features you want to implement

### 3. Verify Prerequisites

- [ ] Python 3.11+ is installed: `python --version`
- [ ] All Python dependencies are current: `pip install -r etl/requirements.txt`
- [ ] GitHub token has required permissions:
  - `admin:enterprise` ✓
  - `admin:org` ✓
  - `repo` ✓
  - `copilot` ✓
  - `read:org` ✓ (NEW - for teams)
- [ ] Sufficient storage space (estimate 3-5x current data size)
- [ ] Power BI Desktop is updated to latest version

---

## Backup Phase

### 4. Backup Everything

- [ ] Backup `config/` directory:
  ```powershell
  Copy-Item -Path config -Destination config_backup_v1 -Recurse
  ```
- [ ] Backup Power BI reports (.pbix files):
  ```powershell
  Copy-Item -Path *.pbix -Destination pbix_backup_v1/
  ```
- [ ] Backup current data (optional):
  ```powershell
  Copy-Item -Path curated -Destination curated_backup_v1 -Recurse
  Copy-Item -Path raw -Destination raw_backup_v1 -Recurse
  ```
- [ ] Export current test results:
  ```bash
  python -m pytest tests/ -v > test_results_v1.txt
  ```
- [ ] Document current row counts:
  ```bash
  python scripts/demo_copilot_metrics.py > metrics_v1.txt
  ```

---

## Code Update Phase

### 5. Update Codebase

- [ ] Pull latest v2.0 code from repository
  ```bash
  git fetch origin
  git checkout v2.0  # or main if already merged
  ```
- [ ] Review changes in key files:
  ```bash
  git diff v1.0 v2.0 etl/ingest.py
  git diff v1.0 v2.0 etl/transform.py
  ```
- [ ] Update Python dependencies:
  ```bash
  pip install -r etl/requirements.txt --upgrade
  ```
- [ ] Update test dependencies:
  ```bash
  pip install -r requirements-test.txt --upgrade
  ```

### 6. Validate Configuration

- [ ] Review `config/enterprises.json` for any new fields
- [ ] Verify `config/secrets.json` has valid tokens
- [ ] Run configuration validation:
  ```bash
  python scripts/validate_config.py
  ```
- [ ] Check for new configuration options in `config/secrets.example.json`
- [ ] Update `config/org-mappings.json` if needed (business unit assignments)

### 7. Run Tests

- [ ] Run full test suite:
  ```bash
  python -m pytest tests/ -v
  ```
- [ ] Verify all 56 tests pass (32 original + 24 new)
- [ ] If tests fail, review error messages and fix issues
- [ ] Run with coverage to verify new code is tested:
  ```bash
  python -m pytest tests/ --cov=etl --cov-report=html
  ```
- [ ] Review coverage report in `htmlcov/index.html`

---

## Data Migration Phase

### 8. Clean Start (Option 1 - Recommended)

**Choose this if:** You want a fresh, clean implementation with all new features.

- [ ] Clear existing data directories:
  ```bash
  Remove-Item -Path raw/* -Recurse -Force
  Remove-Item -Path curated/* -Recurse -Force
  ```
- [ ] Run full ingestion with new endpoints:
  ```bash
  $env:ENTERPRISE_CONFIG="config/enterprises.json"
  $env:SECRETS="config/secrets.json"
  python etl/ingest.py
  ```
- [ ] Monitor for errors and rate limit warnings
- [ ] Verify new data directories exist:
  ```bash
  Get-ChildItem raw/ -Recurse | Measure-Object -Property Length -Sum
  ```
- [ ] Run full transformation:
  ```bash
  python etl/transform.py
  ```
- [ ] Verify 16 CSV files are generated in `curated/`:
  ```bash
  Get-ChildItem curated/*.csv | Select-Object Name, Length
  ```

### 9. Incremental Update (Option 2 - Advanced)

**Choose this if:** You want to preserve existing data and add new tables only.

- [ ] Run ingestion for new data sources only (teams, deployments, workflows)
  - Modify `ingest.py` to skip existing endpoints (comment out sections)
  - Or manually run specific collection functions
- [ ] Run transformation:
  ```bash
  python etl/transform.py
  ```
- [ ] Verify new CSV files are created:
  - `dim_team.csv`
  - `bridge_team_user.csv`
  - `fact_developer_activity_daily.csv`
  - `fact_deployment.csv`
  - `fact_workflow_run.csv`
- [ ] Compare old vs new file sizes:
  ```bash
  python scripts/compare_data_versions.py  # If available
  ```

### 10. Validate Data Quality

- [ ] Check row counts in new tables:
  ```python
  import pandas as pd
  print("dim_team:", len(pd.read_csv("curated/dim_team.csv")))
  print("fact_developer_activity_daily:", len(pd.read_csv("curated/fact_developer_activity_daily.csv")))
  print("fact_deployment:", len(pd.read_csv("curated/fact_deployment.csv")))
  print("fact_workflow_run:", len(pd.read_csv("curated/fact_workflow_run.csv")))
  ```
- [ ] Verify expected row counts (refer to ENHANCEMENT_SUMMARY.md)
- [ ] Check for NULL values in critical columns:
  ```python
  df = pd.read_csv("curated/fact_developer_activity_daily.csv")
  print(df.isnull().sum())
  ```
- [ ] Validate date ranges:
  ```python
  print(df['activity_date'].min(), "-", df['activity_date'].max())
  ```
- [ ] Spot-check sample rows for accuracy

---

## Power BI Migration Phase

### 11. Create New Power BI File

**Recommended:** Start with a fresh .pbix file to avoid corruption.

- [ ] Open Power BI Desktop
- [ ] Create new blank file: "GHCP_Dashboard_v2.pbix"
- [ ] Save immediately before importing data

### 12. Import Data Tables

- [ ] Import all 16 CSV files from `curated/` directory
- [ ] Use "Get Data" > "Text/CSV" for each file
- [ ] Load directly into data model (skip Power Query transformations)
- [ ] Verify table names match schema:
  - dim_user
  - dim_repository
  - dim_organization
  - dim_enterprise
  - **dim_team** ⭐ NEW
  - **bridge_team_user** ⭐ NEW
  - dim_date (if applicable)
  - fact_pull_request
  - fact_commit
  - fact_issue
  - fact_copilot_seat
  - fact_copilot_usage
  - **fact_developer_activity_daily** ⭐ NEW
  - **fact_deployment** ⭐ NEW
  - **fact_workflow_run** ⭐ NEW
- [ ] Check row counts in Power BI match CSV files

### 13. Create Relationships

Follow relationship definitions in [sql/schema.sql](../sql/schema.sql):

**Existing Relationships (verify):**
- [ ] dim_enterprise → dim_organization (enterprise_id)
- [ ] dim_organization → dim_repository (org_id)
- [ ] dim_organization → dim_user (org_id)
- [ ] dim_repository → fact_pull_request (repo_id)
- [ ] dim_repository → fact_commit (repo_id)
- [ ] dim_repository → fact_issue (repo_id)
- [ ] dim_user → fact_pull_request (author_id)
- [ ] dim_user → fact_commit (author_id)
- [ ] dim_user → fact_copilot_seat (user_id)
- [ ] dim_date → fact_copilot_usage (date)

**New Relationships:**
- [ ] dim_organization → dim_team (org_id)
- [ ] dim_team → bridge_team_user (team_id) - 1:Many
- [ ] dim_user → bridge_team_user (user_id) - 1:Many
- [ ] dim_user → fact_developer_activity_daily (developer_id)
- [ ] dim_repository → fact_developer_activity_daily (repo_id)
- [ ] dim_date → fact_developer_activity_daily (activity_date) ⚠️ **May need to create**
- [ ] dim_repository → fact_deployment (repo_id)
- [ ] dim_user → fact_deployment (deployer_id)
- [ ] dim_repository → fact_workflow_run (repo_id)

**Relationship Settings:**
- [ ] Set cardinality correctly (1:Many, Many:Many)
- [ ] Set cross-filter direction (Single, Both)
- [ ] Mark inactive relationships where appropriate
- [ ] Enable "Assume Referential Integrity" for performance

### 14. Add Calculated Columns (if needed)

- [ ] Review existing calculated columns from v1.0
- [ ] Add any custom columns needed for your organization
- [ ] Test calculated columns with sample data

### 15. Import DAX Measures

Create measure tables for organization:
- [ ] Create "Developer Metrics" table (empty, for measures)
- [ ] Create "Team Metrics" table
- [ ] Create "DORA Metrics" table
- [ ] Create "Copilot Metrics" table
- [ ] Create "Code Review Metrics" table
- [ ] Create "CI/CD Metrics" table
- [ ] Create "Security Metrics" table
- [ ] Create "Repository Metrics" table

Import measures from [powerbi/DAX_MEASURES_COMPREHENSIVE.md](../powerbi/DAX_MEASURES_COMPREHENSIVE.md):

**Developer Productivity (15 measures):**
- [ ] Total Commits
- [ ] Avg Commits per Developer
- [ ] Total Lines Added
- [ ] Total Lines Deleted
- [ ] Net Lines of Code
- [ ] Active Developers
- [ ] Commits per Active Dev
- [ ] Code Churn Rate
- [ ] Developer Efficiency
- [ ] Top Developer
- [ ] Most Productive Day
- [ ] Commit Velocity
- [ ] Weekly Commit Trend
- [ ] Lines Changed per Commit
- [ ] Developer Activity Score

**Team Metrics (12 measures):**
- [ ] Total Teams
- [ ] Total Team Members
- [ ] Avg Team Size
- [ ] Teams with Activity
- [ ] Top Contributing Team
- [ ] Team Collaboration Score
- [ ] Team Activity Trend
- [ ] Cross-Team Collaboration
- [ ] Team Velocity
- [ ] Team Code Ownership %
- [ ] Team Diversity Index
- [ ] Team Commit Share

**DORA Metrics (13 measures):**
- [ ] Deployment Frequency (per day)
- [ ] Deployment Frequency (per week)
- [ ] Change Lead Time (hours)
- [ ] Change Lead Time (days)
- [ ] Change Failure Rate (%)
- [ ] Mean Time to Recovery (MTTR - hours)
- [ ] DORA Score (composite)
- [ ] Elite Performer Status
- [ ] Deployment Frequency Classification
- [ ] Lead Time Classification
- [ ] Failure Rate Classification
- [ ] MTTR Classification
- [ ] Weekly Deployment Trend

**Copilot Metrics (20 measures):**
- [ ] Total Seats
- [ ] Active Seats
- [ ] Seat Utilization %
- [ ] Suggestions Shown
- [ ] Suggestions Accepted
- [ ] Acceptance Rate
- [ ] Lines Suggested
- [ ] Lines Accepted
- [ ] Total Cost
- [ ] Cost per Seat
- [ ] Cost per Active Seat
- [ ] ROI %
- [ ] Productivity Gain %
- [ ] Time Saved (hours)
- [ ] Adoption Rate
- [ ] Active Users Trend
- [ ] Acceptance Rate Trend
- [ ] Week-over-Week Growth
- [ ] Month-over-Month Change
- [ ] Cost per Accepted Line

**Code Review Metrics (10 measures):**
- [ ] Total Reviews
- [ ] Avg Review Time (hours)
- [ ] Review Acceptance Rate
- [ ] Reviews per Developer
- [ ] Reviewers Count
- [ ] Pending Reviews
- [ ] Time to First Review
- [ ] Review Turnaround Time
- [ ] Review Efficiency Score
- [ ] Collaboration Score

**CI/CD Metrics (8 measures):**
- [ ] Total Workflow Runs
- [ ] Build Success Rate
- [ ] Failed Builds
- [ ] Avg Build Time (minutes)
- [ ] Workflow Efficiency Score
- [ ] Build Performance Trend
- [ ] Time to Fix Failed Build
- [ ] Build Failure Impact

**Security & Compliance (5 measures):**
- [ ] Repos with Branch Protection
- [ ] % Repos with Protection
- [ ] Compliance Score
- [ ] Security Policy Coverage
- [ ] At-Risk Repositories

**Repository Health (5 measures):**
- [ ] Avg Open Issues per Repo
- [ ] Avg Issue Close Time (days)
- [ ] Avg PR Merge Time (hours)
- [ ] Active Repositories
- [ ] Repository Activity Score

**Test Each Measure:**
- [ ] Create a simple table visual with each measure
- [ ] Verify calculations return expected results
- [ ] Check for errors or blanks
- [ ] Test with filters applied

### 16. Apply Row-Level Security (RLS)

**Create RLS Roles:**
- [ ] Create "Organization Admin" role:
  ```dax
  [org_slug] = USERNAME()
  ```
- [ ] Create "Team Lead" role:
  ```dax
  [team_slug] = USERNAME()
  ```
- [ ] Create "Enterprise Admin" role (no filter)

**Test RLS:**
- [ ] Use "View as Role" feature in Power BI Desktop
- [ ] Verify users see only their organization/team data
- [ ] Test with multiple roles combined

### 17. Build Dashboards

Follow [powerbi/DASHBOARD_GUIDE.md](../powerbi/DASHBOARD_GUIDE.md) to create:

**Executive Overview Dashboard:**
- [ ] KPI cards (Deployments, Lead Time, Copilot ROI)
- [ ] DORA metrics trend chart
- [ ] Copilot adoption overview
- [ ] Top teams by activity

**Developer Productivity Dashboard:**
- [ ] Developer leaderboard (commits, LOC, PRs)
- [ ] Individual developer drill-down
- [ ] Code contribution heatmap
- [ ] Activity timeline
- [ ] Developer efficiency metrics

**Team Performance Dashboard:**
- [ ] Team comparison matrix
- [ ] Team velocity trends
- [ ] Team code ownership
- [ ] Cross-team collaboration network

**DORA Metrics Dashboard:**
- [ ] Deployment frequency chart
- [ ] Lead time distribution
- [ ] Change failure rate gauge
- [ ] MTTR over time
- [ ] DORA classification badges

**CI/CD Health Dashboard:**
- [ ] Build success rate gauge
- [ ] Workflow run timeline
- [ ] Failed builds breakdown
- [ ] Build duration trends
- [ ] Workflow efficiency scores

**Code Review Analytics Dashboard:**
- [ ] Review time distribution
- [ ] Reviewer workload
- [ ] Review acceptance funnel
- [ ] Collaboration patterns

**Security Compliance Dashboard:**
- [ ] Branch protection coverage
- [ ] Policy compliance scorecard
- [ ] At-risk repositories
- [ ] Security trend indicators

### 18. Configure Refresh Settings

- [ ] Set up scheduled refresh in Power BI Service:
  - Frequency: Daily (recommended)
  - Time: After ETL runs complete
- [ ] Configure data gateway if using on-premises data
- [ ] Test manual refresh to verify credentials
- [ ] Set up refresh failure alerts

---

## Testing & Validation Phase

### 19. Functional Testing

- [ ] Test all new dashboards with real data
- [ ] Verify all DAX measures calculate correctly
- [ ] Test filters and slicers on all pages
- [ ] Verify drill-through functionality
- [ ] Test cross-page interactions
- [ ] Validate tooltips and hover information
- [ ] Test mobile layout (if applicable)

### 20. Data Accuracy Testing

Compare v1.0 vs v2.0 for existing metrics:
- [ ] Total commit count matches
- [ ] PR count matches
- [ ] Issue count matches
- [ ] Copilot seat count matches
- [ ] Organization count matches
- [ ] Repository count matches

Validate new metrics:
- [ ] Developer activity daily sums match commit totals
- [ ] Team member counts match expected values
- [ ] Deployment counts are reasonable
- [ ] Workflow run counts align with GitHub UI

### 21. Performance Testing

- [ ] Test dashboard load time (<5 seconds ideal)
- [ ] Test filter response time (<2 seconds)
- [ ] Test visual refresh time
- [ ] Check query plan for optimization opportunities
- [ ] Review DirectQuery vs Import mode performance
- [ ] Test with maximum expected data volume

### 22. User Acceptance Testing

- [ ] Share dashboard with pilot group (5-10 users)
- [ ] Collect feedback on usability
- [ ] Verify RLS works correctly for different user roles
- [ ] Test on different devices (desktop, tablet, mobile)
- [ ] Validate embedded reports (if applicable)

---

## Deployment Phase

### 23. Publish to Power BI Service

- [ ] Publish .pbix file to Power BI Service
- [ ] Choose appropriate workspace (Dev, Test, or Prod)
- [ ] Configure dataset settings:
  - [ ] Set refresh schedule
  - [ ] Configure credentials
  - [ ] Apply RLS to dataset
- [ ] Test refresh in Power BI Service
- [ ] Verify all visuals render correctly

### 24. Configure Workspace

- [ ] Set workspace permissions:
  - Admins: Full control
  - Members: Edit content
  - Viewers: View only
- [ ] Create dashboard from report pages
- [ ] Pin key metrics to dashboard
- [ ] Configure dashboard settings (layout, theme)

### 25. Set Up Alerts

- [ ] Create data alerts for critical metrics:
  - Deployment failure rate > 20%
  - Build success rate < 80%
  - Copilot adoption < target
  - Lead time > SLA threshold
- [ ] Configure alert recipients
- [ ] Test alerts by triggering thresholds

### 26. Documentation & Training

- [ ] Create user guide for new dashboards
- [ ] Document new metrics and their definitions
- [ ] Create video walkthrough (optional)
- [ ] Schedule training sessions for users
- [ ] Share [WHATS_NEW_V2.md](WHATS_NEW_V2.md) with stakeholders
- [ ] Update internal wiki or knowledge base

---

## Post-Migration Phase

### 27. Monitor & Optimize

First Week:
- [ ] Monitor refresh success rate daily
- [ ] Check for data anomalies or outliers
- [ ] Collect user feedback and bug reports
- [ ] Address any performance issues
- [ ] Fine-tune DAX measures if needed

First Month:
- [ ] Review dashboard usage analytics
- [ ] Identify most/least used visuals
- [ ] Optimize slow-performing queries
- [ ] Add new features based on user requests
- [ ] Conduct formal review with stakeholders

### 28. Decommission v1.0

Once v2.0 is stable:
- [ ] Notify users of v1.0 deprecation (2-week notice)
- [ ] Redirect users to v2.0 dashboards
- [ ] Archive v1.0 Power BI reports
- [ ] Remove v1.0 scheduled refreshes
- [ ] Keep backups for 90 days
- [ ] Update documentation links to v2.0

### 29. Continuous Improvement

- [ ] Review DORA metrics monthly
- [ ] Benchmark against industry standards
- [ ] Identify improvement opportunities
- [ ] Share insights with engineering teams
- [ ] Plan for v3.0 enhancements (see WHATS_NEW_V2.md roadmap)

---

## Rollback Plan (If Needed)

If critical issues arise:

### Emergency Rollback Steps

1. **Stop v2.0 ETL:**
   ```bash
   # Disable scheduled job or stop manual execution
   ```

2. **Restore v1.0 Data:**
   ```powershell
   Remove-Item -Path curated/* -Force
   Copy-Item -Path curated_backup_v1/* -Destination curated/ -Recurse
   ```

3. **Republish v1.0 Power BI:**
   - Open backed-up v1.0 .pbix file
   - Publish to Power BI Service (overwrite v2.0)
   - Restore refresh schedule

4. **Notify Users:**
   - Send communication about temporary rollback
   - Provide ETA for v2.0 fix and retry

5. **Root Cause Analysis:**
   - Review error logs
   - Identify issue cause
   - Fix in development environment
   - Retest before retry

---

## Success Criteria

✅ **Migration Complete When:**

1. All 16 CSV files generated successfully
2. All 56 tests pass
3. Power BI file loads without errors
4. All new DAX measures calculate correctly
5. RLS works as expected for all user roles
6. Dashboards load in <5 seconds
7. Scheduled refresh runs successfully
8. User acceptance testing is passed
9. No critical bugs reported in first week
10. Stakeholders approve go-live

---

## Support & Troubleshooting

**Common Issues:**

1. **ETL Fails with Rate Limit Error:**
   - Wait for rate limit reset (check X-RateLimit-Reset header)
   - Reduce API call frequency
   - Implement caching in ingest.py

2. **Power BI Relationship Errors:**
   - Verify foreign key values exist in dimension tables
   - Check for NULL values in key columns
   - Review cardinality settings

3. **DAX Measure Returns BLANK:**
   - Check filter context
   - Verify table names and column references
   - Test measure in isolation

4. **Refresh Fails in Power BI Service:**
   - Verify data source credentials
   - Check gateway connectivity
   - Review refresh history for error details

5. **Performance Issues:**
   - Reduce visual count per page (<15 ideal)
   - Use aggregations where possible
   - Consider DirectQuery for large datasets
   - Optimize DAX measures (use CALCULATE instead of FILTER)

**Get Help:**
- Review [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- Check [GitHub Issues](https://github.com/your-repo/issues)
- Contact support team: [support email]

---

**Migration Checklist Version:** 2.0  
**Last Updated:** [Current Date]  
**Prepared By:** GitHub Copilot Team
