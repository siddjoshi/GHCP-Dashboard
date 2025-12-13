# v2.0 Quick Reference Card

**One-page guide for developers and managers upgrading to v2.0**

---

## 🚀 What's New in 30 Seconds

✅ **Developer & Team Metrics** - Track LOC, commits, PRs by individual developer and team  
✅ **DORA Metrics** - Measure deployment frequency, lead time, failure rate, MTTR  
✅ **ESSP Alignment** - 85% coverage of GitHub Engineering Systems Success Playbook  
✅ **CI/CD Insights** - Workflow success rates, build times, deployment tracking  
✅ **Enhanced Security** - Branch protection monitoring, compliance reporting  

---

## 📊 New Dashboard Capabilities

| Dashboard | New Metrics Available |
|-----------|----------------------|
| **Developer Productivity** | LOC added/deleted/net, commits per dev, PR velocity, dev efficiency |
| **Team Performance** | Team velocity, code ownership %, cross-team collaboration |
| **DORA Metrics** | Deployment frequency, change lead time, failure rate, MTTR |
| **CI/CD Health** | Build success rate, workflow efficiency, failed build analysis |
| **Security Compliance** | % repos with branch protection, policy coverage |

---

## 🗄️ New Data Tables (5)

1. **dim_team** - Team dimension (slug, name, members)
2. **bridge_team_user** - Team-user many-to-many relationships
3. **fact_developer_activity_daily** - Daily developer metrics (⭐ KEY TABLE)
4. **fact_deployment** - Deployment events for DORA metrics
5. **fact_workflow_run** - CI/CD workflow execution tracking

---

## 📏 Key Metrics You Can Now Track

### Developer Metrics
```
Total Lines Added by Developer
Total Lines Deleted by Developer
Net Lines of Code by Developer
Commits per Developer per Day
PRs Opened/Merged by Developer
Developer Efficiency Score
```

### Team Metrics
```
Team Size & Membership
Team Code Contribution %
Team Velocity (commits/PRs per week)
Cross-Team Collaboration Score
Top Contributing Teams
```

### DORA Metrics
```
Deployment Frequency (deploys/day or /week)
Change Lead Time (commit to deploy duration)
Change Failure Rate (% failed deployments)
Mean Time to Recovery (MTTR in hours)
DORA Performance Classification (Elite/High/Medium/Low)
```

### CI/CD Metrics
```
Build Success Rate (%)
Failed Build Count
Average Build Time (minutes)
Workflow Efficiency Score
Time to Fix Failed Build
```

---

## ⚡ Quick Start Commands

### 1. Update Dependencies
```bash
pip install -r etl/requirements.txt --upgrade
```

### 2. Validate Configuration
```bash
python scripts/validate_config.py
```

### 3. Run Full ETL Pipeline
```bash
# Set environment variables
export ENTERPRISE_CONFIG=config/enterprises.json
export SECRETS=config/secrets.json

# Run ingestion (collects 7 new API endpoints)
python etl/ingest.py

# Run transformation (generates 16 CSV files)
python etl/transform.py
```

### 4. Verify Output
```bash
# PowerShell
Get-ChildItem curated/*.csv | Select-Object Name, Length

# Expected: 16 CSV files including:
# - dim_team.csv
# - bridge_team_user.csv
# - fact_developer_activity_daily.csv
# - fact_deployment.csv
# - fact_workflow_run.csv
```

### 5. Run Tests
```bash
python -m pytest tests/ -v
# Expected: 56 tests pass (32 original + 24 new)
```

---

## 🔑 GitHub Token Permissions

**New Permissions Required:**
- `read:org` - For team data collection ⭐ **NEW**
- `repo` - For deployments, workflows, reviews (existing, enhanced usage)

**Existing Permissions:**
- `admin:enterprise` - Enterprise data
- `admin:org` - Organization data
- `copilot` - Copilot metrics

**Update your token in `config/secrets.json`**

---

## 📈 Top 10 DAX Measures to Add First

1. **Total Lines Added** - `SUM(fact_developer_activity_daily[lines_added])`
2. **Active Developers** - `DISTINCTCOUNT(fact_developer_activity_daily[developer_id])`
3. **Deployment Frequency** - `COUNTROWS(fact_deployment) / DISTINCTCOUNT(fact_deployment[deployment_date])`
4. **Change Lead Time** - Average(fact_deployment[lead_time_hours])
5. **Change Failure Rate** - `DIVIDE(failed_deployments, total_deployments)`
6. **Build Success Rate** - `DIVIDE(successful_workflows, total_workflows)`
7. **Team Velocity** - `SUM(fact_developer_activity_daily[commits_count])` by team
8. **Code Churn Rate** - `DIVIDE(lines_deleted, lines_added)`
9. **Avg Review Time** - Average time from PR open to approval
10. **Developer Efficiency** - `DIVIDE(net_lines, commits_count)`

**Get all 80+ measures:** [powerbi/DAX_MEASURES_COMPREHENSIVE.md](../powerbi/DAX_MEASURES_COMPREHENSIVE.md)

---

## 🎯 Expected Data Volume

| Table | Estimated Rows | Notes |
|-------|----------------|-------|
| dim_team | 100-1,000 | One row per team (SCD Type 2) |
| bridge_team_user | 1,000-10,000 | Many-to-many relationships |
| **fact_developer_activity_daily** | **10,000-100,000** | **Largest new table** |
| fact_deployment | 1,000-10,000 | Depends on deployment frequency |
| fact_workflow_run | 5,000-50,000 | Last 30 days per repo |

---

## ⚠️ Important Notes

### Rate Limits
- v2.0 makes **3-5x more API calls** than v1.0
- Run less frequently (6-12 hours) or implement caching
- Monitor `X-RateLimit-Remaining` header

### Data Collection Limits
- **PR Reviews**: Up to 50 most recent per repository
- **Workflow Runs**: Last 30 days per repository
- **Team History**: Snapshot-based with SCD Type 2

### Migration Strategy
**Recommended:** Fresh start (clear data and re-run full ETL)
- Clean implementation
- All new features enabled
- Easier to troubleshoot

**Advanced:** Incremental update (add new tables only)
- Preserves existing data
- More complex migration
- Requires careful testing

---

## 🛠️ Troubleshooting Quick Fixes

| Issue | Solution |
|-------|----------|
| **Rate limit exceeded** | Wait for reset (`X-RateLimit-Reset` header) or reduce frequency |
| **Missing team data** | Verify `read:org` permission on token |
| **Empty fact_developer_activity_daily** | Check commit data exists, verify date range |
| **Power BI relationship errors** | Ensure foreign keys exist in dimension tables |
| **Slow dashboard performance** | Use aggregations, reduce visual count, optimize DAX |
| **Tests failing** | Run `pip install -r requirements-test.txt --upgrade` |

---

## 📚 Essential Reading

1. **[WHATS_NEW_V2.md](WHATS_NEW_V2.md)** - Comprehensive feature overview (15 min read)
2. **[MIGRATION_CHECKLIST.md](MIGRATION_CHECKLIST.md)** - Step-by-step migration (1-2 hour process)
3. **[DAX_MEASURES_COMPREHENSIVE.md](../powerbi/DAX_MEASURES_COMPREHENSIVE.md)** - All measure formulas (reference)
4. **[ENHANCEMENT_SUMMARY.md](ENHANCEMENT_SUMMARY.md)** - Technical implementation details

---

## 🎯 Success Checklist

Before considering migration complete:

- [ ] All 56 tests pass: `python -m pytest tests/ -v`
- [ ] 16 CSV files generated in `curated/` directory
- [ ] `fact_developer_activity_daily.csv` has daily rows per developer
- [ ] Power BI loads all new tables without errors
- [ ] 80+ DAX measures added and calculating correctly
- [ ] DORA metrics dashboard displays deployment frequency
- [ ] Developer productivity dashboard shows LOC by developer
- [ ] Scheduled refresh runs successfully in Power BI Service
- [ ] RLS works for team-based access control
- [ ] Stakeholders approve go-live

---

## 🚨 Need Help?

1. **Review [TROUBLESHOOTING.md](TROUBLESHOOTING.md)** for common issues
2. **Check [MIGRATION_CHECKLIST.md](MIGRATION_CHECKLIST.md)** for detailed steps
3. **Run validation**: `python scripts/validate_config.py`
4. **Open GitHub Issue** with logs and error messages
5. **Contact Support**: [your-support-email@company.com]

---

## 📞 Quick Links

| Resource | Link |
|----------|------|
| GitHub ESSP | https://github.com/github/engineering-systems-success-playbook |
| DORA Research | https://dora.dev/ |
| Power BI Docs | https://docs.microsoft.com/en-us/power-bi/ |
| GitHub Copilot Analytics | https://docs.github.com/en/copilot |
| Python pytest Docs | https://docs.pytest.org/ |

---

## 💡 Pro Tips

1. **Start Small**: Implement developer metrics first, then expand to DORA and CI/CD
2. **Use Filters**: Apply date filters to test dashboards with smaller data sets
3. **Test DAX Incrementally**: Add measures one at a time, test, then add more
4. **Monitor Performance**: Use Power BI Performance Analyzer to identify slow visuals
5. **Educate Users**: Share [WHATS_NEW_V2.md](WHATS_NEW_V2.md) with all dashboard users
6. **Iterate**: Start with basic dashboards, enhance based on user feedback
7. **Benchmark**: Compare your DORA metrics against industry standards
8. **Automate**: Set up scheduled refreshes for hands-off operation
9. **Secure**: Apply RLS before publishing to production
10. **Document**: Keep custom measures and modifications documented

---

**v2.0 Quick Reference Card**  
**Version:** 2.0.0  
**Last Updated:** [Current Date]  
**Print This:** Keep this card handy during migration!

---

**🎉 Congratulations on upgrading to v2.0!**  
You now have enterprise-grade GitHub & Copilot analytics with ESSP alignment and DORA metrics support.
