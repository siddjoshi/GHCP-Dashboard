# Comprehensive DAX Measures for GHCP Dashboard

This document contains all DAX measures for the GitHub Copilot & Analytics Dashboard, organized by category and aligned with ESSP (Engineering Systems Success Playbook) best practices.

## Table of Contents

1. [Developer Productivity Metrics](#developer-productivity-metrics)
2. [Team Metrics](#team-metrics)
3. [DORA Metrics](#dora-metrics)
4. [Copilot Metrics](#copilot-metrics)
5. [Code Review Metrics](#code-review-metrics)
6. [Security & Compliance Metrics](#security--compliance-metrics)
7. [CI/CD & Automation Metrics](#cicd--automation-metrics)
8. [Repository Health Metrics](#repository-health-metrics)
9. [Trend & Comparison Metrics](#trend--comparison-metrics)

---

## Developer Productivity Metrics

### Lines of Code by Developer

```dax
Lines Added by Developer = 
CALCULATE(
    SUM(fact_developer_activity_daily[lines_added]),
    ALLEXCEPT(fact_developer_activity_daily, dim_user[login])
)
```

```dax
Lines Deleted by Developer = 
CALCULATE(
    SUM(fact_developer_activity_daily[lines_deleted]),
    ALLEXCEPT(fact_developer_activity_daily, dim_user[login])
)
```

```dax
Net Lines by Developer = 
CALCULATE(
    SUM(fact_developer_activity_daily[net_lines]),
    ALLEXCEPT(fact_developer_activity_daily, dim_user[login])
)
```

### Developer Activity Metrics

```dax
Total Commits by Developer = 
CALCULATE(
    SUM(fact_developer_activity_daily[commits]),
    ALLEXCEPT(fact_developer_activity_daily, dim_user[login])
)
```

```dax
PRs Opened by Developer = 
CALCULATE(
    SUM(fact_developer_activity_daily[prs_opened]),
    ALLEXCEPT(fact_developer_activity_daily, dim_user[login])
)
```

```dax
PRs Merged by Developer = 
CALCULATE(
    SUM(fact_developer_activity_daily[prs_merged]),
    ALLEXCEPT(fact_developer_activity_daily, dim_user[login])
)
```

```dax
Issues Opened by Developer = 
CALCULATE(
    SUM(fact_developer_activity_daily[issues_opened]),
    ALLEXCEPT(fact_developer_activity_daily, dim_user[login])
)
```

```dax
Files Changed by Developer = 
CALCULATE(
    SUM(fact_developer_activity_daily[files_changed]),
    ALLEXCEPT(fact_developer_activity_daily, dim_user[login])
)
```

### Developer Rankings

```dax
Developer Rank by LOC = 
RANKX(
    ALL(dim_user[login]),
    [Net Lines by Developer],
    ,
    DESC,
    DENSE
)
```

```dax
Developer Rank by Commits = 
RANKX(
    ALL(dim_user[login]),
    [Total Commits by Developer],
    ,
    DESC,
    DENSE
)
```

### Developer Productivity Score

```dax
Developer Productivity Score = 
VAR Commits = [Total Commits by Developer]
VAR PRsMerged = [PRs Merged by Developer]
VAR LinesAdded = [Lines Added by Developer]
VAR FilesChanged = [Files Changed by Developer]
VAR IssuesClosed = [Issues Opened by Developer]

// Weighted score: commits (20%), PRs (30%), LOC (25%), files (15%), issues (10%)
VAR Score = 
    (Commits * 0.20) +
    (PRsMerged * 0.30) +
    (LinesAdded / 100 * 0.25) +  // Normalize LOC
    (FilesChanged * 0.15) +
    (IssuesClosed * 0.10)

RETURN
    Score
```

---

## Team Metrics

### Lines of Code by Team

```dax
Lines Added by Team = 
VAR TeamUsers = 
    CALCULATETABLE(
        VALUES(bridge_team_user[user_id]),
        ALLEXCEPT(bridge_team_user, dim_team[name])
    )
RETURN
    CALCULATE(
        SUM(fact_developer_activity_daily[lines_added]),
        fact_developer_activity_daily[user_id] IN TeamUsers
    )
```

```dax
Lines Deleted by Team = 
VAR TeamUsers = 
    CALCULATETABLE(
        VALUES(bridge_team_user[user_id]),
        ALLEXCEPT(bridge_team_user, dim_team[name])
    )
RETURN
    CALCULATE(
        SUM(fact_developer_activity_daily[lines_deleted]),
        fact_developer_activity_daily[user_id] IN TeamUsers
    )
```

```dax
Net Lines by Team = 
[Lines Added by Team] - [Lines Deleted by Team]
```

### Team Activity Metrics

```dax
Total Commits by Team = 
VAR TeamUsers = 
    CALCULATETABLE(
        VALUES(bridge_team_user[user_id]),
        ALLEXCEPT(bridge_team_user, dim_team[name])
    )
RETURN
    CALCULATE(
        SUM(fact_developer_activity_daily[commits]),
        fact_developer_activity_daily[user_id] IN TeamUsers
    )
```

```dax
PRs Merged by Team = 
VAR TeamUsers = 
    CALCULATETABLE(
        VALUES(bridge_team_user[user_id]),
        ALLEXCEPT(bridge_team_user, dim_team[name])
    )
RETURN
    CALCULATE(
        SUM(fact_developer_activity_daily[prs_merged]),
        fact_developer_activity_daily[user_id] IN TeamUsers
    )
```

```dax
Team Size = 
CALCULATE(
    DISTINCTCOUNT(bridge_team_user[user_id]),
    ALLEXCEPT(bridge_team_user, dim_team[name])
)
```

### Team Productivity Metrics

```dax
Avg Lines per Developer (Team) = 
DIVIDE(
    [Net Lines by Team],
    [Team Size],
    0
)
```

```dax
Avg Commits per Developer (Team) = 
DIVIDE(
    [Total Commits by Team],
    [Team Size],
    0
)
```

```dax
Team Velocity (PRs per Week) = 
VAR TeamUsers = 
    CALCULATETABLE(
        VALUES(bridge_team_user[user_id]),
        ALLEXCEPT(bridge_team_user, dim_team[name])
    )
VAR PRs = 
    CALCULATE(
        SUM(fact_developer_activity_daily[prs_merged]),
        fact_developer_activity_daily[user_id] IN TeamUsers
    )
VAR Weeks = DISTINCTCOUNT(dim_date[week])
RETURN
    DIVIDE(PRs, Weeks, 0)
```

---

## DORA Metrics

### Deployment Frequency

```dax
Deployment Frequency (per Day) = 
DIVIDE(
    COUNTROWS(fact_deployment),
    DISTINCTCOUNT(dim_date[calendar_date]),
    0
)
```

```dax
Deployments This Month = 
CALCULATE(
    COUNTROWS(fact_deployment),
    DATESMTD(dim_date[calendar_date])
)
```

```dax
Deployments Last Month = 
CALCULATE(
    COUNTROWS(fact_deployment),
    DATEADD(dim_date[calendar_date], -1, MONTH)
)
```

```dax
Deployment Frequency Trend = 
VAR CurrentMonth = [Deployments This Month]
VAR LastMonth = [Deployments Last Month]
RETURN
    DIVIDE(CurrentMonth - LastMonth, LastMonth, 0)
```

### Change Lead Time

```dax
Change Lead Time (hours) = 
AVERAGEX(
    FILTER(fact_pr, fact_pr[merged_at] <> BLANK()),
    fact_pr[lead_time_hours]
)
```

```dax
Change Lead Time (Median) = 
MEDIANX(
    FILTER(fact_pr, fact_pr[merged_at] <> BLANK()),
    fact_pr[lead_time_hours]
)
```

```dax
Fast PRs (< 4 hours) = 
CALCULATE(
    COUNTROWS(fact_pr),
    fact_pr[lead_time_hours] < 4,
    fact_pr[merged_at] <> BLANK()
)
```

```dax
Slow PRs (> 24 hours) = 
CALCULATE(
    COUNTROWS(fact_pr),
    fact_pr[lead_time_hours] > 24,
    fact_pr[merged_at] <> BLANK()
)
```

### Change Failure Rate

```dax
Total Deployments = COUNTROWS(fact_deployment)
```

```dax
Failed Deployments = 
CALCULATE(
    COUNTROWS(fact_workflow_run),
    fact_workflow_run[conclusion] = "failure"
)
```

```dax
Change Failure Rate = 
DIVIDE(
    [Failed Deployments],
    [Total Deployments],
    0
)
```

### DORA Level Classification

```dax
DORA Performance Level = 
VAR DeployFreq = [Deployment Frequency (per Day)]
VAR LeadTime = [Change Lead Time (hours)]
VAR FailureRate = [Change Failure Rate]

VAR Level = 
    SWITCH(
        TRUE(),
        DeployFreq >= 1 && LeadTime <= 24 && FailureRate <= 0.15, "Elite",
        DeployFreq >= 0.14 && LeadTime <= 168 && FailureRate <= 0.20, "High",
        DeployFreq >= 0.03 && LeadTime <= 720 && FailureRate <= 0.30, "Medium",
        "Low"
    )

RETURN Level
```

---

## Copilot Metrics

### Basic Copilot Metrics

```dax
Copilot Suggestions Offered = 
SUM(fact_copilot_usage[suggestions_offered])
```

```dax
Copilot Suggestions Accepted = 
SUM(fact_copilot_usage[suggestions_accepted])
```

```dax
Copilot Acceptance Rate = 
DIVIDE(
    [Copilot Suggestions Accepted],
    [Copilot Suggestions Offered],
    0
)
```

```dax
Copilot Lines Accepted = 
SUM(fact_copilot_usage[lines_accepted])
```

```dax
Copilot Lines Suggested = 
SUM(fact_copilot_usage[lines_suggested])
```

### Copilot Adoption Metrics

```dax
Active Copilot Users = 
CALCULATE(
    DISTINCTCOUNT(dim_copilot_seat[user_id]),
    dim_copilot_seat[is_current] = TRUE()
)
```

```dax
Total Developers = 
DISTINCTCOUNT(dim_user[user_id])
```

```dax
Copilot Adoption Rate = 
DIVIDE(
    [Active Copilot Users],
    [Total Developers],
    0
)
```

```dax
Copilot Adoption by Team = 
VAR TeamUsers = DISTINCTCOUNT(bridge_team_user[user_id])
VAR CopilotUsersInTeam = 
    CALCULATE(
        DISTINCTCOUNT(bridge_team_user[user_id]),
        bridge_team_user[user_id] IN VALUES(dim_copilot_seat[user_id])
    )
RETURN
    DIVIDE(CopilotUsersInTeam, TeamUsers, 0)
```

### Copilot ROI Metrics

```dax
Copilot Time Saved (hours) = 
VAR AvgLinesPerHour = 50
VAR LinesAccepted = [Copilot Lines Accepted]
RETURN
    DIVIDE(LinesAccepted, AvgLinesPerHour, 0)
```

```dax
Copilot Cost Savings = 
VAR TimesSaved = [Copilot Time Saved (hours)]
VAR AvgCostPerHour = 75
RETURN
    TimesSaved * AvgCostPerHour
```

```dax
Copilot Monthly Cost = 
VAR SeatsActive = [Active Copilot Users]
VAR CostPerSeat = 19
RETURN
    SeatsActive * CostPerSeat
```

```dax
Copilot ROI % = 
VAR Cost = [Copilot Monthly Cost]
VAR Savings = [Copilot Cost Savings]
RETURN
    DIVIDE(Savings - Cost, Cost, 0) * 100
```

### Copilot Usage by Language/Editor

```dax
Top Language by Acceptance = 
VAR MaxAcceptance = 
    MAXX(
        SUMMARIZE(
            fact_copilot_usage,
            fact_copilot_usage[language],
            "Accepted", SUM(fact_copilot_usage[suggestions_accepted])
        ),
        [Accepted]
    )
RETURN
    CALCULATE(
        SELECTEDVALUE(fact_copilot_usage[language]),
        FILTER(
            fact_copilot_usage,
            SUM(fact_copilot_usage[suggestions_accepted]) = MaxAcceptance
        )
    )
```

---

## Code Review Metrics

### Basic PR Metrics

```dax
Total PRs = COUNTROWS(fact_pr)
```

```dax
Open PRs = 
CALCULATE(
    COUNTROWS(fact_pr),
    fact_pr[state] = "open"
)
```

```dax
Merged PRs = 
CALCULATE(
    COUNTROWS(fact_pr),
    fact_pr[merged_at] <> BLANK()
)
```

```dax
PR Merge Rate = 
DIVIDE([Merged PRs], [Total PRs], 0)
```

### Review Time Metrics

```dax
Avg Time to First Review (hours) = 
AVERAGE(fact_pr[review_time_hours])
```

```dax
Median Time to First Review (hours) = 
MEDIAN(fact_pr[review_time_hours])
```

```dax
PRs Reviewed in < 2 Hours = 
CALCULATE(
    COUNTROWS(fact_pr),
    fact_pr[review_time_hours] < 2
)
```

```dax
Stale PRs (Open > 7 days) = 
VAR SevenDaysAgo = TODAY() - 7
RETURN
    CALCULATE(
        COUNTROWS(fact_pr),
        fact_pr[state] = "open",
        fact_pr[created_at] < SevenDaysAgo
    )
```

---

## Security & Compliance Metrics

### Security Alert Metrics

```dax
Total Security Alerts = COUNTROWS(fact_ghas_alert)
```

```dax
Open Security Alerts = 
CALCULATE(
    COUNTROWS(fact_ghas_alert),
    fact_ghas_alert[fixed_at] = BLANK()
)
```

```dax
Critical Alerts = 
CALCULATE(
    COUNTROWS(fact_ghas_alert),
    fact_ghas_alert[severity] = "critical",
    fact_ghas_alert[fixed_at] = BLANK()
)
```

```dax
High Alerts = 
CALCULATE(
    COUNTROWS(fact_ghas_alert),
    fact_ghas_alert[severity] = "high",
    fact_ghas_alert[fixed_at] = BLANK()
)
```

```dax
SLA Breach Rate (Security) = 
DIVIDE(
    CALCULATE(
        COUNTROWS(fact_ghas_alert),
        fact_ghas_alert[sla_breached] = TRUE()
    ),
    COUNTROWS(fact_ghas_alert),
    0
)
```

### Mean Time to Remediate (MTTR)

```dax
MTTR Security Alerts (days) = 
AVERAGEX(
    FILTER(
        fact_ghas_alert,
        fact_ghas_alert[fixed_at] <> BLANK()
    ),
    DATEDIFF(
        fact_ghas_alert[created_at],
        fact_ghas_alert[fixed_at],
        DAY
    )
)
```

### Vulnerability Trends

```dax
Alerts This Month = 
CALCULATE(
    COUNTROWS(fact_ghas_alert),
    DATESMTD(dim_date[calendar_date])
)
```

```dax
Alerts Last Month = 
CALCULATE(
    COUNTROWS(fact_ghas_alert),
    DATEADD(dim_date[calendar_date], -1, MONTH)
)
```

```dax
Alert Trend (MoM %) = 
VAR Current = [Alerts This Month]
VAR Previous = [Alerts Last Month]
RETURN
    DIVIDE(Current - Previous, Previous, 0) * 100
```

---

## CI/CD & Automation Metrics

### Workflow Success Metrics

```dax
Total Workflow Runs = COUNTROWS(fact_workflow_run)
```

```dax
Successful Workflows = 
CALCULATE(
    COUNTROWS(fact_workflow_run),
    fact_workflow_run[conclusion] = "success"
)
```

```dax
Failed Workflows = 
CALCULATE(
    COUNTROWS(fact_workflow_run),
    fact_workflow_run[conclusion] = "failure"
)
```

```dax
Workflow Success Rate = 
DIVIDE(
    [Successful Workflows],
    [Total Workflow Runs],
    0
)
```

### Build Time Metrics

```dax
Avg Build Time (minutes) = 
DIVIDE(
    AVERAGE(fact_workflow_run[duration_seconds]),
    60,
    0
)
```

```dax
Median Build Time (minutes) = 
DIVIDE(
    MEDIAN(fact_workflow_run[duration_seconds]),
    60,
    0
)
```

```dax
Slowest Builds (> 30 min) = 
CALCULATE(
    COUNTROWS(fact_workflow_run),
    fact_workflow_run[duration_seconds] > 1800
)
```

### CI/CD Adoption

```dax
Repos with CI/CD = 
CALCULATE(
    DISTINCTCOUNT(fact_workflow_run[repo_id])
)
```

```dax
Total Repos = DISTINCTCOUNT(dim_repo[id])
```

```dax
CI/CD Adoption Rate = 
DIVIDE(
    [Repos with CI/CD],
    [Total Repos],
    0
)
```

---

## Repository Health Metrics

### Activity Metrics

```dax
Active Repos (commits in last 30 days) = 
VAR ThirtyDaysAgo = TODAY() - 30
RETURN
    CALCULATE(
        DISTINCTCOUNT(fact_commit[repo_id]),
        fact_commit[committed_at] >= ThirtyDaysAgo
    )
```

```dax
Stale Repos (no commits in 90 days) = 
VAR NinetyDaysAgo = TODAY() - 90
RETURN
    CALCULATE(
        DISTINCTCOUNT(dim_repo[id]),
        NOT(
            dim_repo[id] IN 
            CALCULATETABLE(
                VALUES(fact_commit[repo_id]),
                fact_commit[committed_at] >= NinetyDaysAgo
            )
        )
    )
```

### Issue Metrics

```dax
Total Issues = COUNTROWS(fact_issue)
```

```dax
Open Issues = 
CALCULATE(
    COUNTROWS(fact_issue),
    fact_issue[state] = "open"
)
```

```dax
Closed Issues = 
CALCULATE(
    COUNTROWS(fact_issue),
    fact_issue[state] = "closed"
)
```

```dax
Issue Close Rate = 
DIVIDE([Closed Issues], [Total Issues], 0)
```

```dax
Issues SLA Breach Rate = 
DIVIDE(
    CALCULATE(
        COUNTROWS(fact_issue),
        fact_issue[sla_breached] = TRUE()
    ),
    COUNTROWS(fact_issue),
    0
)
```

---

## Trend & Comparison Metrics

### Month-over-Month Comparisons

```dax
PRs This Month = 
CALCULATE(
    COUNTROWS(fact_pr),
    DATESMTD(dim_date[calendar_date])
)
```

```dax
PRs Last Month = 
CALCULATE(
    COUNTROWS(fact_pr),
    DATEADD(dim_date[calendar_date], -1, MONTH)
)
```

```dax
PR Trend (MoM %) = 
VAR Current = [PRs This Month]
VAR Previous = [PRs Last Month]
RETURN
    DIVIDE(Current - Previous, Previous, 0) * 100
```

### Year-over-Year Comparisons

```dax
Commits This Year = 
CALCULATE(
    COUNTROWS(fact_commit),
    DATESYTD(dim_date[calendar_date])
)
```

```dax
Commits Last Year = 
CALCULATE(
    COUNTROWS(fact_commit),
    DATEADD(dim_date[calendar_date], -1, YEAR)
)
```

```dax
Commit Trend (YoY %) = 
VAR Current = [Commits This Year]
VAR Previous = [Commits Last Year]
RETURN
    DIVIDE(Current - Previous, Previous, 0) * 100
```

### Rolling Averages

```dax
Rolling 7-Day Avg Commits = 
CALCULATE(
    AVERAGEX(
        DATESINPERIOD(
            dim_date[calendar_date],
            LASTDATE(dim_date[calendar_date]),
            -7,
            DAY
        ),
        CALCULATE(COUNTROWS(fact_commit))
    )
)
```

```dax
Rolling 30-Day Avg Deployments = 
CALCULATE(
    AVERAGEX(
        DATESINPERIOD(
            dim_date[calendar_date],
            LASTDATE(dim_date[calendar_date]),
            -30,
            DAY
        ),
        CALCULATE(COUNTROWS(fact_deployment))
    )
)
```

---

## Usage Instructions

### How to Add These Measures to Power BI

1. **Open Power BI Desktop** with your GHCP Dashboard file
2. **Switch to Report View**
3. **Click on "New Measure"** in the Home ribbon
4. **Copy and paste** the DAX code for each measure
5. **Press Enter** to create the measure
6. **Organize measures** into display folders for better organization:
   - Right-click measure → Properties → Display Folder
   - Use folders: "Developer Metrics", "Team Metrics", "DORA Metrics", etc.

### Best Practices

- **Use measure groups** to organize related calculations
- **Add descriptions** to each measure (right-click → Properties)
- **Format measures** appropriately:
  - Percentages: Format as Percentage with 1-2 decimal places
  - Hours/Days: Format as Whole Number or Decimal Number
  - Counts: Format as Whole Number
  - Currency: Format as Currency (for ROI calculations)
- **Test measures** with different filter contexts
- **Document assumptions** (e.g., cost per developer hour, lines per hour)

### Customization

Many measures include assumptions that can be customized:

- **Copilot ROI**: Adjust `AvgCostPerHour` and `CostPerSeat`
- **DORA Levels**: Adjust thresholds based on your organization
- **SLA Thresholds**: Modify days in SLA calculations
- **Productivity Score**: Adjust weights in the formula

---

## Related Documentation

- [model.md](model.md) - Complete data model documentation
- [DASHBOARD_GUIDE.md](DASHBOARD_GUIDE.md) - Dashboard creation guide
- [ANALYSIS_AND_IMPROVEMENTS.md](../docs/ANALYSIS_AND_IMPROVEMENTS.md) - Full analysis and implementation plan

---

**Version:** 1.0  
**Last Updated:** December 2024  
**Author:** GHCP Dashboard Enhancement Project
