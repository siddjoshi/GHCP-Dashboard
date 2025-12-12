# Power BI Semantic Model

## Tables
- Dimensions: dim_enterprise, dim_org, dim_repo, dim_user, dim_team, dim_copilot_seat, dim_date.
- Facts: fact_copilot_usage, fact_pr, fact_commit, fact_issue, fact_ghas_alert.
- Bridges: optional team_user mapping for team slicing; security_user_org for RLS.

## Relationships
- dim_enterprise 1-* dim_org 1-* dim_repo 1-* fact tables.
- dim_user 1-* facts by user_id; dim_team via bridge.
- dim_date 1-* facts via date_id or created_at (after adding date_id in transform).

## DAX Measures
- PR Lead Time (hrs)  
  `PR Lead Time (hrs) = AVERAGEX(fact_pr, fact_pr[lead_time_hours])`
- Time to First Review  
  `Time to First Review = AVERAGEX(fact_pr, fact_pr[review_time_hours])`
- Copilot Acceptance Rate  
  `Copilot Acceptance Rate = DIVIDE(SUM(fact_copilot_usage[suggestions_accepted]), SUM(fact_copilot_usage[suggestions_offered]))`
- Active Copilot Users 30d  
  `Active Copilot Users 30d = CALCULATE(DISTINCTCOUNT(fact_copilot_usage[user_id]), DATESINPERIOD(dim_date[calendar_date], MAX(dim_date[calendar_date]), -30, DAY))`
- Issue SLA Breach %  
  `Issue SLA Breach % = DIVIDE(CALCULATE(COUNTROWS(fact_issue), fact_issue[sla_breached]=TRUE()), COUNTROWS(fact_issue))`
- Vulnerability Reduction Trend  
  ```
  Vulnerability Reduction Trend =
    VAR Prev = CALCULATE(COUNTROWS(fact_ghas_alert), DATEADD(dim_date[calendar_date], -30, DAY))
    RETURN Prev - COUNTROWS(fact_ghas_alert)
  ```

## Incremental Refresh
- Partition fact tables by month on date_id/calendar_date.
- Keep hot window (6–12 months) + historical archive.

## RLS
- Filter dim_enterprise or dim_org by current user using `security_user_org` mapping (UserPrincipalName -> org/enterprise list).

## Dashboards
- Executive: enterprise comparison, Copilot ROI, productivity and security posture.
- Engineering Manager: team PR/commit velocity, lead time, first review time, Copilot adoption by team/repo, GHAS alerts by severity.
- Developer: personal usage trend, suggestions offered/accepted, PRs merged, review responsiveness, benchmarks vs org.

