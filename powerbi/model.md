# Power BI Semantic Model

Complete data model documentation for the Multi-Enterprise GitHub & Copilot Analytics Dashboard.

## Table of Contents

1. [Table Overview](#table-overview)
2. [Dimension Tables](#dimension-tables)
3. [Fact Tables](#fact-tables)
4. [Relationships](#relationships)
5. [DAX Measures](#dax-measures)
6. [Date Table](#date-table)
7. [Row-Level Security](#row-level-security)

---

## Table Overview

The data model follows a **star schema** design:

- **Dimensions**: Descriptive attributes (enterprise, org, repo, user, date)
- **Facts**: Measurable events (PRs, commits, issues, Copilot usage, security alerts)
- **Bridges**: Optional mapping tables (team_user, security_user_org)

### Table List

| Table Name | Type | Description | Row Count Estimate |
|------------|------|-------------|-------------------|
| dim_enterprise | Dimension | GitHub Enterprise instances | 1-10 |
| dim_org | Dimension | Organizations within enterprises | 10-100 |
| dim_repo | Dimension | Repositories | 100-10,000 |
| dim_user | Dimension | GitHub users | 100-10,000 |
| dim_team | Dimension | Teams within organizations | 50-500 |
| dim_copilot_seat | Dimension | Copilot seat assignments (SCD2) | 100-5,000 |
| dim_date | Dimension | Calendar date table | ~1,800 (5 years) |
| fact_copilot_usage | Fact | Daily Copilot usage metrics | 10,000-1M |
| fact_pr | Fact | Pull request events | 10,000-1M |
| fact_commit | Fact | Code commits | 100,000-10M |
| fact_issue | Fact | Issue tracking | 10,000-1M |
| fact_ghas_alert | Fact | Security alerts (GHAS) | 1,000-100,000 |

---

## Dimension Tables

### dim_enterprise

Enterprise-level metadata.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| ent_id | BigInt | Primary key | 12345 |
| slug | Text | Enterprise slug | "acme-corp" |
| name | Text | Enterprise name | "Acme Corporation" |
| plan | Text | Subscription plan | "enterprise-cloud" |
| created_at | DateTime | Creation timestamp | 2020-01-15 10:30:00 |

**Usage**: Filter by enterprise for multi-enterprise comparisons.

### dim_org

Organization-level metadata with SCD2 support.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| org_id | BigInt | Primary key | 67890 |
| ent_id | BigInt | Foreign key → dim_enterprise | 12345 |
| login | Text | Organization login | "engineering" |
| name | Text | Organization name | "Engineering Division" |
| copilot_enabled | Boolean | Copilot enabled flag | TRUE |
| ghas_enabled | Boolean | GHAS enabled flag | TRUE |
| effective_from | DateTime | SCD2 start date | 2024-01-01 |
| effective_to | DateTime | SCD2 end date | 2099-12-31 |
| is_current | Boolean | Current record flag | TRUE |

**SCD2 Note**: Use `is_current = TRUE` filter for current state only.

### dim_repo

Repository metadata with SCD2 support.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| repo_id | BigInt | Primary key | 111222 |
| org_id | BigInt | Foreign key → dim_org | 67890 |
| name | Text | Repository name | "api-service" |
| full_name | Text | Full name (org/repo) | "engineering/api-service" |
| visibility | Text | Visibility level | "private" |
| default_branch | Text | Default branch | "main" |
| secret_scanning_enabled | Boolean | Secret scanning enabled | TRUE |
| code_scanning_enabled | Boolean | Code scanning enabled | TRUE |
| effective_from | DateTime | SCD2 start date | 2024-01-01 |
| effective_to | DateTime | SCD2 end date | 2099-12-31 |
| is_current | Boolean | Current record flag | TRUE |

### dim_user

User/developer metadata with SCD2 support.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| user_id | BigInt | Primary key | 333444 |
| login | Text | GitHub username | "johndoe" |
| user_type | Text | User type | "User" |
| created_at | DateTime | Account creation date | 2019-05-20 |
| email_hash | Text | Hashed email (optional) | SHA256 hash |
| effective_from | DateTime | SCD2 start date | 2024-01-01 |
| effective_to | DateTime | SCD2 end date | 2099-12-31 |
| is_current | Boolean | Current record flag | TRUE |

### dim_team

Team metadata (optional, if team data is collected).

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| team_id | BigInt | Primary key | 555666 |
| org_id | BigInt | Foreign key → dim_org | 67890 |
| name | Text | Team name | "Backend Team" |
| slug | Text | Team slug | "backend-team" |
| effective_from | DateTime | SCD2 start date | 2024-01-01 |
| effective_to | DateTime | SCD2 end date | 2099-12-31 |
| is_current | Boolean | Current record flag | TRUE |

### dim_copilot_seat

Copilot seat assignment history (SCD2).

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| seat_id | BigInt | Primary key | 777888 |
| user_id | BigInt | Foreign key → dim_user | 333444 |
| ent_id | BigInt | Foreign key → dim_enterprise | 12345 |
| org_id | BigInt | Foreign key → dim_org | 67890 |
| assigned_at | DateTime | Assignment timestamp | 2024-01-15 |
| unassigned_at | DateTime | Unassignment timestamp | NULL |
| effective_from | DateTime | SCD2 start date | 2024-01-15 |
| effective_to | DateTime | SCD2 end date | 2099-12-31 |
| is_current | Boolean | Current record flag | TRUE |

**Usage**: Track seat assignment history and current assignments.

### dim_date

Calendar date dimension for time-based analysis.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| date_id | Integer | Primary key (YYYYMMDD) | 20240115 |
| calendar_date | Date | Calendar date | 2024-01-15 |
| year | Integer | Year | 2024 |
| month | Integer | Month (1-12) | 1 |
| day | Integer | Day (1-31) | 15 |
| week | Integer | ISO week number | 3 |

**Usage**: 
- Join to fact tables via `date_id` (for fact_copilot_usage)
- Join via `calendar_date` to datetime columns (for other facts)

---

## Fact Tables

### fact_copilot_usage

Daily Copilot usage metrics aggregated by date, enterprise, org, editor, and language.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| date_id | Integer | Foreign key → dim_date | 20240115 |
| ent_id | BigInt | Foreign key → dim_enterprise | 12345 |
| org_id | BigInt | Foreign key → dim_org | 67890 |
| repo_id | BigInt | Foreign key → dim_repo (nullable) | 111222 |
| user_id | BigInt | Foreign key → dim_user (nullable) | 333444 |
| editor | Text | IDE/editor name | "vscode" |
| language | Text | Programming language | "python" |
| suggestions_offered | BigInt | Total suggestions shown | 1500 |
| suggestions_accepted | BigInt | Total suggestions accepted | 1200 |
| suggestions_rejected | BigInt | Total suggestions rejected | 300 |
| lines_suggested | BigInt | Total lines suggested | 50000 |
| lines_accepted | BigInt | Total lines accepted | 40000 |
| total_engaged_users | BigInt | Unique users (if aggregated) | 25 |

**Note**: `user_id` may be NULL if data is aggregated at org/enterprise level.

### fact_pr

Pull request events and metrics.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| pr_id | BigInt | Primary key | 999888 |
| repo_id | BigInt | Foreign key → dim_repo | 111222 |
| author_id | BigInt | Foreign key → dim_user | 333444 |
| created_at | DateTime | PR creation timestamp | 2024-01-15 09:00:00 |
| merged_at | DateTime | Merge timestamp (nullable) | 2024-01-16 14:30:00 |
| closed_at | DateTime | Close timestamp (nullable) | 2024-01-16 14:30:00 |
| first_review_at | DateTime | First review timestamp (nullable) | 2024-01-15 11:00:00 |
| lead_time_hours | Decimal | Hours from creation to merge | 29.5 |
| review_time_hours | Decimal | Hours from creation to first review | 2.0 |
| merge_time_hours | Decimal | Hours from last commit to merge | 5.0 |
| state | Text | PR state | "closed" |
| date_id | Integer | Foreign key → dim_date (derived) | 20240115 |

**Metrics**:
- `lead_time_hours`: Time from PR creation to merge (only for merged PRs)
- `review_time_hours`: Time from creation to first review
- `merge_time_hours`: Time from last commit to merge

### fact_commit

Code commit events.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| commit_sha | Text | Primary key (SHA hash) | "abc123..." |
| repo_id | BigInt | Foreign key → dim_repo | 111222 |
| author_id | BigInt | Foreign key → dim_user | 333444 |
| committed_at | DateTime | Commit timestamp | 2024-01-15 10:00:00 |
| files_changed | Integer | Number of files changed | 5 |
| additions | Integer | Lines added | 150 |
| deletions | Integer | Lines deleted | 50 |
| date_id | Integer | Foreign key → dim_date (derived) | 20240115 |

### fact_issue

Issue tracking events.

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| issue_id | BigInt | Primary key | 777666 |
| repo_id | BigInt | Foreign key → dim_repo | 111222 |
| author_id | BigInt | Foreign key → dim_user | 333444 |
| state | Text | Issue state | "open" |
| created_at | DateTime | Creation timestamp | 2024-01-10 08:00:00 |
| closed_at | DateTime | Close timestamp (nullable) | 2024-01-12 16:00:00 |
| sla_breached | Boolean | SLA breach flag | FALSE |
| date_id | Integer | Foreign key → dim_date (derived) | 20240110 |

**SLA Logic**: 
- Open issues: Breached if age > 7 days
- Closed issues: Breached if resolution time > 7 days

### fact_ghas_alert

GitHub Advanced Security alerts (code scanning and Dependabot).

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| alert_id | Text | Primary key (type_id) | "code_scanning_123" |
| repo_id | BigInt | Foreign key → dim_repo | 111222 |
| type | Text | Alert type | "code_scanning" |
| severity | Text | Severity level | "high" |
| created_at | DateTime | Alert creation timestamp | 2024-01-05 12:00:00 |
| fixed_at | DateTime | Fix timestamp (nullable) | 2024-01-08 10:00:00 |
| sla_breached | Boolean | SLA breach flag | FALSE |
| date_id | Integer | Foreign key → dim_date (derived) | 20240105 |

**SLA Logic**:
- High/Critical: Breached if age > 30 days
- Medium/Low: Breached if age > 90 days

---

## Relationships

Complete relationship matrix for the data model.

### Primary Relationships

| From Table | From Column | To Table | To Column | Cardinality | Cross Filter | Active |
|-----------|-------------|----------|-----------|-------------|--------------|--------|
| dim_enterprise | ent_id | dim_org | ent_id | One-to-Many | Single | Yes |
| dim_org | org_id | dim_repo | org_id | One-to-Many | Single | Yes |
| dim_repo | repo_id | fact_pr | repo_id | One-to-Many | Single | Yes |
| dim_repo | repo_id | fact_commit | repo_id | One-to-Many | Single | Yes |
| dim_repo | repo_id | fact_issue | repo_id | One-to-Many | Single | Yes |
| dim_repo | repo_id | fact_ghas_alert | repo_id | One-to-Many | Single | Yes |
| dim_user | user_id | fact_pr | author_id | One-to-Many | Single | Yes |
| dim_user | user_id | fact_commit | author_id | One-to-Many | Single | Yes |
| dim_user | user_id | fact_issue | author_id | One-to-Many | Single | Yes |
| dim_user | user_id | dim_copilot_seat | user_id | One-to-Many | Single | Yes |
| dim_enterprise | ent_id | dim_copilot_seat | ent_id | One-to-Many | Single | Yes |
| dim_org | org_id | dim_copilot_seat | org_id | One-to-Many | Single | Yes |
| dim_enterprise | ent_id | fact_copilot_usage | ent_id | One-to-Many | Single | Yes |
| dim_org | org_id | fact_copilot_usage | org_id | One-to-Many | Single | Yes |
| dim_date | date_id | fact_copilot_usage | date_id | One-to-Many | Single | Yes |

### Date Relationships (Many-to-One)

For time-based filtering, create relationships between `dim_date[calendar_date]` and datetime columns:

| From Table | From Column | To Table | To Column | Cardinality | Cross Filter | Active |
|-----------|-------------|----------|-----------|-------------|--------------|--------|
| dim_date | calendar_date | fact_pr | created_at | Many-to-One | Single | Yes |
| dim_date | calendar_date | fact_commit | committed_at | Many-to-One | Single | Yes |
| dim_date | calendar_date | fact_issue | created_at | Many-to-One | Single | Yes |
| dim_date | calendar_date | fact_ghas_alert | created_at | Many-to-One | Single | Yes |

**Note**: Many-to-One relationships allow multiple date rows to map to a single fact row (for date filtering).

### Optional Relationships

| From Table | From Column | To Table | To Column | Cardinality | Cross Filter | Active |
|-----------|-------------|----------|-----------|-------------|--------------|--------|
| dim_org | org_id | dim_team | org_id | One-to-Many | Single | Optional |
| dim_team | team_id | (bridge) | team_id | One-to-Many | Single | Optional |
| (bridge) | user_id | dim_user | user_id | Many-to-One | Single | Optional |

**Bridge Table**: For team-based slicing, create a `team_user` bridge table mapping teams to users.

---

## DAX Measures

Complete list of recommended DAX measures with descriptions.

### PR Metrics

#### PR Lead Time (Average Hours)
```dax
PR Lead Time (hrs) = 
AVERAGEX(
    FILTER(fact_pr, fact_pr[merged_at] <> BLANK()),
    fact_pr[lead_time_hours]
)
```
**Description**: Average time from PR creation to merge. Only includes merged PRs.

#### PR Lead Time (Median)
```dax
PR Lead Time (Median) = 
MEDIANX(
    FILTER(fact_pr, fact_pr[merged_at] <> BLANK()),
    fact_pr[lead_time_hours]
)
```
**Description**: Median lead time (less sensitive to outliers).

#### Time to First Review
```dax
Time to First Review = 
AVERAGEX(
    FILTER(fact_pr, fact_pr[review_time_hours] <> BLANK()),
    fact_pr[review_time_hours]
)
```
**Description**: Average time from PR creation to first review.

#### Total PRs
```dax
Total PRs = COUNTROWS(fact_pr)
```

#### Merged PRs
```dax
Merged PRs = 
CALCULATE(
    COUNTROWS(fact_pr),
    fact_pr[state] = "closed",
    fact_pr[merged_at] <> BLANK()
)
```

#### PR Merge Rate
```dax
PR Merge Rate = 
DIVIDE(
    [Merged PRs],
    [Total PRs],
    0
)
```

#### Open PRs
```dax
Open PRs = 
CALCULATE(
    COUNTROWS(fact_pr),
    fact_pr[state] = "open"
)
```

### Copilot Metrics

#### Copilot Acceptance Rate
```dax
Copilot Acceptance Rate = 
DIVIDE(
    SUM(fact_copilot_usage[suggestions_accepted]),
    SUM(fact_copilot_usage[suggestions_offered]),
    0
)
```
**Description**: Percentage of Copilot suggestions that were accepted.

#### Active Copilot Users (30 Days)
```dax
Active Copilot Users 30d = 
CALCULATE(
    DISTINCTCOUNT(fact_copilot_usage[user_id]),
    DATESINPERIOD(
        dim_date[calendar_date],
        MAX(dim_date[calendar_date]),
        -30,
        DAY
    ),
    fact_copilot_usage[user_id] <> BLANK()
)
```
**Note**: If `user_id` is NULL (aggregated data), use:
```dax
Active Copilot Users 30d (Aggregated) = 
CALCULATE(
    SUM(fact_copilot_usage[total_engaged_users]),
    DATESINPERIOD(
        dim_date[calendar_date],
        MAX(dim_date[calendar_date]),
        -30,
        DAY
    )
)
```

#### Copilot Suggestions Offered
```dax
Copilot Suggestions Offered = SUM(fact_copilot_usage[suggestions_offered])
```

#### Copilot Suggestions Accepted
```dax
Copilot Suggestions Accepted = SUM(fact_copilot_usage[suggestions_accepted])
```

#### Copilot Lines Accepted
```dax
Copilot Lines Accepted = SUM(fact_copilot_usage[lines_accepted])
```

#### Copilot Usage by Language
```dax
Copilot Usage by Language = 
SUMMARIZE(
    fact_copilot_usage,
    fact_copilot_usage[language],
    "Suggestions", SUM(fact_copilot_usage[suggestions_accepted])
)
```

### Commit Metrics

#### Total Commits
```dax
Total Commits = COUNTROWS(fact_commit)
```

#### Commits This Month
```dax
Commits This Month = 
CALCULATE(
    [Total Commits],
    DATESMTD(dim_date[calendar_date])
)
```

#### Average Files Changed per Commit
```dax
Avg Files Changed = 
AVERAGE(fact_commit[files_changed])
```

### Issue Metrics

#### Total Issues
```dax
Total Issues = COUNTROWS(fact_issue)
```

#### Open Issues
```dax
Open Issues = 
CALCULATE(
    COUNTROWS(fact_issue),
    fact_issue[state] = "open"
)
```

#### Issue SLA Breach Rate
```dax
Issue SLA Breach % = 
DIVIDE(
    CALCULATE(
        COUNTROWS(fact_issue),
        fact_issue[sla_breached] = TRUE()
    ),
    COUNTROWS(fact_issue),
    0
)
```

#### Average Issue Resolution Time
```dax
Avg Issue Resolution Time (Days) = 
AVERAGEX(
    FILTER(
        fact_issue,
        fact_issue[closed_at] <> BLANK()
    ),
    DATEDIFF(
        fact_issue[created_at],
        fact_issue[closed_at],
        DAY
    )
)
```

### Security Metrics

#### Total Security Alerts
```dax
Total Security Alerts = COUNTROWS(fact_ghas_alert)
```

#### Open Security Alerts
```dax
Open Security Alerts = 
CALCULATE(
    COUNTROWS(fact_ghas_alert),
    fact_ghas_alert[fixed_at] = BLANK()
)
```

#### Vulnerability Reduction Trend
```dax
Vulnerability Reduction Trend = 
VAR CurrentCount = COUNTROWS(fact_ghas_alert)
VAR PreviousCount = 
    CALCULATE(
        COUNTROWS(fact_ghas_alert),
        DATEADD(dim_date[calendar_date], -30, DAY)
    )
RETURN
    PreviousCount - CurrentCount
```
**Description**: Change in vulnerability count over last 30 days (positive = reduction).

#### Open Critical Vulnerabilities
```dax
Open Critical Vulnerabilities = 
CALCULATE(
    COUNTROWS(fact_ghas_alert),
    fact_ghas_alert[severity] = "critical",
    fact_ghas_alert[fixed_at] = BLANK()
)
```

#### Open High Vulnerabilities
```dax
Open High Vulnerabilities = 
CALCULATE(
    COUNTROWS(fact_ghas_alert),
    fact_ghas_alert[severity] = "high",
    fact_ghas_alert[fixed_at] = BLANK()
)
```

### Aggregated Metrics

#### Team Velocity (PRs per Week)
```dax
PRs per Week = 
DIVIDE(
    [Total PRs],
    DISTINCTCOUNT(dim_date[week]),
    0
)
```

#### Deployment Frequency (Approximation)
```dax
Deployment Frequency = 
DIVIDE(
    [Merged PRs],
    DISTINCTCOUNT(dim_date[calendar_date]),
    0
)
```

---

## Date Table

The `dim_date` table is essential for time-based analysis. It should include:

- **Date range**: From earliest data date to current date + future dates
- **Granularity**: Daily
- **Columns**: date_id, calendar_date, year, month, day, week

### Creating Date Table in DAX (Alternative)

If you prefer to generate the date table in Power BI instead of CSV:

```dax
DateTable = 
ADDCOLUMNS(
    CALENDAR(DATE(2020, 1, 1), TODAY()),
    "date_id", FORMAT([Date], "YYYYMMDD") * 1,
    "year", YEAR([Date]),
    "month", MONTH([Date]),
    "day", DAY([Date]),
    "week", WEEKNUM([Date])
)
```

Rename the table to `dim_date` and set `calendar_date` as the date column.

---

## Row-Level Security

RLS restricts data access based on user identity. See [DASHBOARD_GUIDE.md](DASHBOARD_GUIDE.md#row-level-security-rls) for detailed setup instructions.

### RLS Pattern

1. **Create mapping table**: `security_user_org` with columns:
   - `UserPrincipalName` (email)
   - `Enterprise` (enterprise slug)
   - `Organization` (org login)

2. **Create relationships**:
   - `security_user_org[Enterprise]` → `dim_enterprise[slug]`
   - `security_user_org[Organization]` → `dim_org[login]`

3. **Create RLS role** with DAX filter:
```dax
dim_enterprise[slug] IN VALUES(security_user_org[Enterprise])
```

4. **Assign users** to role in Power BI Service.

---

## Best Practices

### Model Design

- **Hide unused columns** in Report view
- **Set appropriate data types** (Date, Whole Number, Decimal Number, Text)
- **Add descriptions** to tables and columns (right-click → Properties)
- **Organize tables** in star schema layout (facts center, dimensions around)

### Performance

- **Use Import mode** for datasets < 1GB
- **Use DirectQuery** for large datasets (requires Premium)
- **Aggregate at source** when possible
- **Partition fact tables** for incremental refresh

### Maintenance

- **Document measures** with descriptions
- **Version control** .pbix files
- **Monitor refresh failures**
- **Update relationships** as schema evolves

---

## Related Documentation

- **[DASHBOARD_GUIDE.md](DASHBOARD_GUIDE.md)**: Step-by-step dashboard creation instructions
- **[SETUP.md](../docs/SETUP.md)**: ETL pipeline setup and data import
- **[API.md](../docs/API.md)**: Python ETL API documentation

---

**Last Updated**: 2024
**Version**: 2.0
