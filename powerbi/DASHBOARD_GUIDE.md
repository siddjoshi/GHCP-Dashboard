# Power BI Dashboard Creation Guide

This comprehensive guide provides step-by-step instructions for creating professional dashboards in Power BI using the GHCP Dashboard data model.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Data Import](#data-import)
3. [Data Model Setup](#data-model-setup)
4. [Creating Relationships](#creating-relationships)
5. [Building DAX Measures](#building-dax-measures)
6. [Creating Visualizations](#creating-visualizations)
7. [Executive Dashboard](#executive-dashboard)
8. [Engineering Manager Dashboard](#engineering-manager-dashboard)
9. [Developer Dashboard](#developer-dashboard)
10. [Row-Level Security (RLS)](#row-level-security-rls)
11. [Incremental Refresh](#incremental-refresh)
12. [Publishing and Sharing](#publishing-and-sharing)

---

## Prerequisites

Before starting, ensure you have:

- **Power BI Desktop** installed (latest version recommended)
- **Power BI Service** account (for publishing)
- **Curated CSV files** from the ETL pipeline in the `curated/` directory:
  - `dim_enterprise.csv`
  - `dim_org.csv`
  - `dim_repo.csv`
  - `dim_user.csv`
  - `dim_copilot_seat.csv`
  - `dim_date.csv`
  - `fact_copilot_usage.csv`
  - `fact_pr.csv`
  - `fact_commit.csv`
  - `fact_issue.csv`
  - `fact_ghas_alert.csv`

---

## Data Import

### Option A: Import from CSV Files (Recommended for Initial Setup)

1. **Open Power BI Desktop**
   - Launch Power BI Desktop application

2. **Get Data**
   - Click **Home** → **Get Data** → **Text/CSV**
   - Navigate to your `curated/` directory
   - Select all CSV files (hold Ctrl/Cmd to select multiple)
   - Click **Open**

3. **Load Data**
   - In the preview window, verify data looks correct
   - Click **Load** (not Transform Data, unless you need to clean data)
   - Repeat for all CSV files

4. **Verify Import**
   - In the **Fields** pane (right side), you should see all tables listed
   - Expand each table to verify columns are present

### Option B: Import from Azure SQL Database (Production)

1. **Load CSVs to SQL**
   - Use `sql/schema.sql` to create tables
   - Import CSVs into SQL tables using your preferred method (bcp, SSIS, Azure Data Factory, etc.)

2. **Connect from Power BI**
   - Click **Home** → **Get Data** → **Azure** → **Azure SQL Database**
   - Enter server name and database name
   - Choose authentication method (Database, Azure AD, etc.)
   - Select all tables from the list
   - Click **Load**

---

## Data Model Setup

### 1. Switch to Model View

- Click the **Model** icon in the left navigation (looks like three connected boxes)
- You should see all tables displayed as boxes

### 2. Organize Tables

**Best Practice**: Organize tables in a star schema layout:
- **Center**: Fact tables (fact_copilot_usage, fact_pr, fact_commit, fact_issue, fact_ghas_alert)
- **Surrounding**: Dimension tables (dim_enterprise, dim_org, dim_repo, dim_user, dim_date, etc.)

**To organize:**
- Click and drag tables to reposition them
- Group related tables together

### 3. Set Table Properties

For each dimension table, set **Hide in Report View** if desired:
- Right-click table → **Properties**
- Check **Hide in Report View** (optional - hides from Fields pane in Report view)

---

## Creating Relationships

Power BI may auto-detect some relationships, but you should verify and create all required relationships manually.

### Complete Relationship Matrix

| From Table | From Column | To Table | To Column | Cardinality | Cross Filter Direction |
|-----------|------------|----------|-----------|-------------|----------------------|
| dim_enterprise | ent_id | dim_org | ent_id | One-to-Many | Single |
| dim_org | org_id | dim_repo | org_id | One-to-Many | Single |
| dim_repo | repo_id | fact_pr | repo_id | One-to-Many | Single |
| dim_repo | repo_id | fact_commit | repo_id | One-to-Many | Single |
| dim_repo | repo_id | fact_issue | repo_id | One-to-Many | Single |
| dim_repo | repo_id | fact_ghas_alert | repo_id | One-to-Many | Single |
| dim_user | user_id | fact_pr | author_id | One-to-Many | Single |
| dim_user | user_id | fact_commit | author_id | One-to-Many | Single |
| dim_user | user_id | fact_issue | author_id | One-to-Many | Single |
| dim_user | user_id | dim_copilot_seat | user_id | One-to-Many | Single |
| dim_enterprise | ent_id | dim_copilot_seat | ent_id | One-to-Many | Single |
| dim_org | org_id | dim_copilot_seat | org_id | One-to-Many | Single |
| dim_enterprise | ent_id | fact_copilot_usage | ent_id | One-to-Many | Single |
| dim_org | org_id | fact_copilot_usage | org_id | One-to-Many | Single |
| dim_date | date_id | fact_copilot_usage | date_id | One-to-Many | Single |
| dim_date | calendar_date | fact_pr | created_at | Many-to-One | Single |
| dim_date | calendar_date | fact_commit | committed_at | Many-to-One | Single |
| dim_date | calendar_date | fact_issue | created_at | Many-to-One | Single |
| dim_date | calendar_date | fact_ghas_alert | created_at | Many-to-One | Single |

### How to Create a Relationship

1. **Drag and Drop Method** (Easiest)
   - In Model view, click and drag from `dim_enterprise[ent_id]` to `dim_org[ent_id]`
   - A line will appear connecting the tables
   - Double-click the line to edit properties

2. **Manage Relationships Dialog**
   - Click **Manage Relationships** button (Home ribbon)
   - Click **New**
   - Select tables and columns from dropdowns
   - Set cardinality: **One-to-Many** (dimension → fact)
   - Set cross-filter direction: **Single**
   - Click **OK**

3. **Verify Relationships**
   - Check that all relationships show a **1** on the dimension side and **∞** on the fact side
   - Ensure no broken relationships (red lines or warnings)

### Date Relationships (Special Handling)

For date filtering to work correctly, create relationships between `dim_date[calendar_date]` and datetime columns in fact tables:

1. Create relationship: `dim_date[calendar_date]` → `fact_pr[created_at]`
2. Set cardinality: **Many-to-One** (many dates can map to one fact row)
3. Set cross-filter direction: **Single**
4. Repeat for: `fact_commit[committed_at]`, `fact_issue[created_at]`, `fact_ghas_alert[created_at]`

**Note**: For `fact_copilot_usage`, use the `date_id` relationship (integer join) instead of date join.

---

## Building DAX Measures

DAX measures enable calculations and aggregations. Create these in the **Fields** pane.

### How to Create a Measure

1. Right-click a table (e.g., `fact_pr`) → **New measure**
2. Enter the DAX formula in the formula bar
3. Press Enter or click the checkmark
4. Rename the measure in the Properties pane if needed

### Core DAX Measures

#### 1. PR Lead Time (Average Hours)

```dax
PR Lead Time (hrs) = 
AVERAGEX(
    FILTER(fact_pr, fact_pr[merged_at] <> BLANK()),
    fact_pr[lead_time_hours]
)
```

**Description**: Average time from PR creation to merge (in hours). Only includes merged PRs.

#### 2. PR Lead Time (Median Hours)

```dax
PR Lead Time (Median) = 
MEDIANX(
    FILTER(fact_pr, fact_pr[merged_at] <> BLANK()),
    fact_pr[lead_time_hours]
)
```

**Description**: Median lead time (less sensitive to outliers).

#### 3. Time to First Review

```dax
Time to First Review = 
AVERAGEX(
    FILTER(fact_pr, fact_pr[review_time_hours] <> BLANK()),
    fact_pr[review_time_hours]
)
```

**Description**: Average time from PR creation to first review.

#### 4. Total PRs

```dax
Total PRs = COUNTROWS(fact_pr)
```

**Description**: Total number of pull requests.

#### 5. Merged PRs

```dax
Merged PRs = 
CALCULATE(
    COUNTROWS(fact_pr),
    fact_pr[state] = "closed",
    fact_pr[merged_at] <> BLANK()
)
```

**Description**: Count of successfully merged PRs.

#### 6. PR Merge Rate

```dax
PR Merge Rate = 
DIVIDE(
    [Merged PRs],
    [Total PRs],
    0
)
```

**Description**: Percentage of PRs that were merged.

#### 7. Copilot Acceptance Rate

```dax
Copilot Acceptance Rate = 
DIVIDE(
    SUM(fact_copilot_usage[suggestions_accepted]),
    SUM(fact_copilot_usage[suggestions_offered]),
    0
)
```

**Description**: Percentage of Copilot suggestions that were accepted.

#### 8. Active Copilot Users (Last 30 Days)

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

**Description**: Count of unique users who used Copilot in the last 30 days.

**Note**: If `user_id` is NULL in your data (aggregated Copilot metrics), use this alternative:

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

#### 9. Copilot Suggestions Offered

```dax
Copilot Suggestions Offered = SUM(fact_copilot_usage[suggestions_offered])
```

#### 10. Copilot Suggestions Accepted

```dax
Copilot Suggestions Accepted = SUM(fact_copilot_usage[suggestions_accepted])
```

#### 11. Copilot Lines Accepted

```dax
Copilot Lines Accepted = SUM(fact_copilot_usage[lines_accepted])
```

#### 12. Total Commits

```dax
Total Commits = COUNTROWS(fact_commit)
```

#### 13. Issue SLA Breach Rate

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

**Description**: Percentage of issues that breached SLA (default: 7 days).

#### 14. Open Issues

```dax
Open Issues = 
CALCULATE(
    COUNTROWS(fact_issue),
    fact_issue[state] = "open"
)
```

#### 15. Vulnerability Reduction Trend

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

#### 16. Open Vulnerabilities by Severity

```dax
Open Critical Vulnerabilities = 
CALCULATE(
    COUNTROWS(fact_ghas_alert),
    fact_ghas_alert[severity] = "critical",
    fact_ghas_alert[fixed_at] = BLANK()
)
```

Repeat for "high", "medium", "low" severities.

#### 17. Average Issue Resolution Time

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

#### 18. Team Velocity (PRs per Week)

```dax
PRs per Week = 
DIVIDE(
    [Total PRs],
    DISTINCTCOUNT(dim_date[week]),
    0
)
```

---

## Creating Visualizations

### Basic Visualization Types

1. **Card**: Single number (KPI)
2. **Line Chart**: Trends over time
3. **Bar Chart**: Comparisons
4. **Column Chart**: Similar to bar chart (vertical)
5. **Pie Chart**: Proportions
6. **Table**: Detailed data
7. **Matrix**: Pivot table-like
8. **Map**: Geographic data (if applicable)

### How to Create a Visualization

1. Click a visualization type in the **Visualizations** pane
2. Drag fields from **Fields** pane to:
   - **Axis**: X-axis (categories)
   - **Values**: Y-axis (measures/aggregations)
   - **Legend**: Color coding
   - **Filters**: Filter pane
3. Format using the **Format** icon (paint roller)

---

## Executive Dashboard

**Purpose**: High-level overview for C-level executives and business stakeholders.

### Layout (Recommended Grid)

```
┌─────────────────┬─────────────────┬─────────────────┐
│   KPI Cards     │   KPI Cards     │   KPI Cards     │
├─────────────────┼─────────────────┼─────────────────┤
│  Copilot ROI    │  Productivity   │  Security       │
│  Line Chart     │  Line Chart     │  Line Chart     │
├─────────────────┴─────────────────┴─────────────────┤
│         Enterprise Comparison (Bar Chart)         │
├────────────────────────────────────────────────────┤
│    Copilot Adoption by Organization (Bar Chart)   │
└────────────────────────────────────────────────────┘
```

### Visual 1: Copilot ROI Summary Cards

**Type**: Card (4 cards)

1. **Total Copilot Seats**
   - Measure: `COUNTROWS(dim_copilot_seat)`
   - Format: Large number, title "Total Seats"

2. **Active Users (30d)**
   - Measure: `[Active Copilot Users 30d]`
   - Format: Large number, title "Active Users"

3. **Acceptance Rate**
   - Measure: `[Copilot Acceptance Rate]`
   - Format: Percentage, title "Acceptance Rate"

4. **Lines Accepted**
   - Measure: `[Copilot Lines Accepted]`
   - Format: Large number with K/M suffix, title "Lines Generated"

### Visual 2: Copilot Usage Trend

**Type**: Line Chart

- **Axis**: `dim_date[calendar_date]` (Month)
- **Values**: 
  - `[Copilot Suggestions Offered]` (line 1)
  - `[Copilot Suggestions Accepted]` (line 2)
- **Legend**: Auto (two series)
- **Title**: "Copilot Usage Trend"
- **Format**: 
  - Show data labels
  - Y-axis: Thousands format

### Visual 3: Productivity Metrics

**Type**: Line Chart

- **Axis**: `dim_date[calendar_date]` (Month)
- **Values**:
  - `[PR Lead Time (hrs)]` (line 1)
  - `[Time to First Review]` (line 2)
- **Title**: "Engineering Productivity"
- **Format**: Y-axis in hours

### Visual 4: Security Posture

**Type**: Column Chart

- **Axis**: `dim_date[calendar_date]` (Month)
- **Values**: `COUNTROWS(fact_ghas_alert)` (filtered to open alerts)
- **Title**: "Open Security Vulnerabilities"
- **Format**: Red color scheme

### Visual 5: Enterprise Comparison

**Type**: Clustered Bar Chart

- **Axis**: `dim_enterprise[name]`
- **Values**:
  - `[Total PRs]`
  - `[Merged PRs]`
- **Title**: "PR Activity by Enterprise"
- **Format**: Two colors for comparison

### Visual 6: Copilot Adoption by Organization

**Type**: Stacked Bar Chart

- **Axis**: `dim_org[login]`
- **Values**: `[Active Copilot Users 30d]`
- **Color**: `dim_org[login]`
- **Title**: "Copilot Adoption by Organization"
- **Sort**: Descending by value

### Filters (Page Level)

- **Date Range**: `dim_date[calendar_date]` (Date slicer)
- **Enterprise**: `dim_enterprise[name]` (Slicer)
- **Organization**: `dim_org[login]` (Slicer)

---

## Engineering Manager Dashboard

**Purpose**: Team performance metrics for engineering managers.

### Layout

```
┌─────────────────┬─────────────────┬─────────────────┐
│  Team Velocity  │  Lead Time      │  Review Time    │
│  (Cards)        │  (Cards)        │  (Cards)        │
├─────────────────┼─────────────────┼─────────────────┤
│  PR Velocity    │  Lead Time      │  Copilot        │
│  (Line Chart)   │  (Box Plot)     │  Adoption       │
│                 │                 │  (Bar Chart)    │
├─────────────────┴─────────────────┴─────────────────┤
│         Team Performance Matrix                    │
├────────────────────────────────────────────────────┤
│    GHAS Alerts by Severity (Stacked Column)       │
└────────────────────────────────────────────────────┘
```

### Visual 1: Team Velocity Cards

**Type**: Card (3 cards)

1. **PRs This Month**
   ```dax
   PRs This Month = 
   CALCULATE(
       [Total PRs],
       DATESMTD(dim_date[calendar_date])
   )
   ```

2. **Avg Lead Time**
   - Measure: `[PR Lead Time (hrs)]`
   - Format: Hours with 1 decimal

3. **Merge Rate**
   - Measure: `[PR Merge Rate]`
   - Format: Percentage

### Visual 2: PR Velocity Trend

**Type**: Line and Clustered Column Chart

- **Axis**: `dim_date[calendar_date]` (Week)
- **Column Values**: `[Total PRs]` (count)
- **Line Values**: `[PR Lead Time (hrs)]` (average)
- **Title**: "PR Velocity and Lead Time"
- **Format**: Dual Y-axis (left: count, right: hours)

### Visual 3: Lead Time Distribution

**Type**: Box and Whisker Chart (if available) or Histogram

- **Values**: `fact_pr[lead_time_hours]`
- **Category**: `dim_org[login]`
- **Title**: "PR Lead Time Distribution by Team"
- **Filter**: Only merged PRs

### Visual 4: Copilot Adoption by Team

**Type**: Stacked Bar Chart

- **Axis**: `dim_org[login]`
- **Values**: 
  - `[Copilot Suggestions Offered]`
  - `[Copilot Suggestions Accepted]`
- **Title**: "Copilot Usage by Team"
- **Format**: Stacked, two colors

### Visual 5: Team Performance Matrix

**Type**: Matrix

- **Rows**: `dim_org[login]`
- **Columns**: `dim_date[calendar_date]` (Month)
- **Values**:
  - `[Total PRs]`
  - `[PR Lead Time (hrs)]`
  - `[Merged PRs]`
- **Format**: Conditional formatting (green/yellow/red for lead time)

### Visual 6: GHAS Alerts by Severity

**Type**: Stacked Column Chart

- **Axis**: `dim_date[calendar_date]` (Month)
- **Values**: `COUNTROWS(fact_ghas_alert)`
- **Legend**: `fact_ghas_alert[severity]`
- **Title**: "Security Alerts by Severity Over Time"
- **Filter**: Only open alerts (`fixed_at = BLANK()`)

### Filters

- **Date Range**: `dim_date[calendar_date]`
- **Organization**: `dim_org[login]` (Multi-select)
- **Repository**: `dim_repo[full_name]` (Multi-select)

---

## Developer Dashboard

**Purpose**: Personal productivity and Copilot usage insights for individual developers.

### Layout

```
┌─────────────────┬─────────────────┐
│  My PRs         │  My Commits     │
│  (Cards)        │  (Cards)        │
├─────────────────┼─────────────────┤
│  My Copilot     │  My PR          │
│  Usage          │  Performance    │
│  (Line Chart)   │  (Bar Chart)    │
├─────────────────┴─────────────────┤
│    My Contribution Timeline       │
│    (Area Chart)                   │
└────────────────────────────────────┘
```

### Visual 1: Personal PR Metrics

**Type**: Card (4 cards)

1. **My PRs This Month**
   ```dax
   My PRs This Month = 
   CALCULATE(
       [Total PRs],
       DATESMTD(dim_date[calendar_date]),
       USERPRINCIPALNAME() = RELATED(dim_user[login])
   )
   ```
   **Note**: Requires RLS setup (see RLS section)

2. **My Avg Lead Time**
   ```dax
   My Avg Lead Time = 
   CALCULATE(
       [PR Lead Time (hrs)],
       USERPRINCIPALNAME() = RELATED(dim_user[login])
   )
   ```

3. **My Merge Rate**
   ```dax
   My Merge Rate = 
   CALCULATE(
       [PR Merge Rate],
       USERPRINCIPALNAME() = RELATED(dim_user[login])
   )
   ```

4. **My Commits**
   ```dax
   My Commits = 
   CALCULATE(
       [Total Commits],
       USERPRINCIPALNAME() = RELATED(dim_user[login])
   )
   ```

### Visual 2: My Copilot Usage

**Type**: Line Chart

- **Axis**: `dim_date[calendar_date]` (Day)
- **Values**:
  - `[Copilot Suggestions Offered]` (filtered to current user)
  - `[Copilot Suggestions Accepted]` (filtered to current user)
- **Title**: "My Copilot Usage Over Time"

### Visual 3: My PR Performance vs Team

**Type**: Clustered Bar Chart

- **Axis**: `dim_date[calendar_date]` (Month)
- **Values**:
  - `[My Avg Lead Time]` (my performance)
  - `[PR Lead Time (hrs)]` (team average)
- **Title**: "My Lead Time vs Team Average"

### Visual 4: My Contribution Timeline

**Type**: Area Chart

- **Axis**: `dim_date[calendar_date]` (Week)
- **Values**: `COUNTROWS(fact_commit)` (filtered to current user)
- **Title**: "My Commit Activity"

### Filters

- **Date Range**: `dim_date[calendar_date]`
- **Auto-filtered by RLS**: Only shows current user's data

---

## Row-Level Security (RLS)

RLS restricts data access based on user identity. Essential for multi-enterprise deployments.

### Step 1: Create User-Organization Mapping Table

1. **Create a new table** in Power Query:
   - Click **Transform Data**
   - **New Source** → **Blank Query**
   - Rename to `security_user_org`
   - Enter data:

   | UserPrincipalName | Enterprise | Organization |
   |-------------------|------------|--------------|
   | user1@company.com | ent-a       | org1         |
   | user2@company.com | ent-a       | org2         |

2. **Load the table** (don't hide it - needed for RLS)

### Step 2: Create Relationships

- `security_user_org[Enterprise]` → `dim_enterprise[slug]` (Many-to-One)
- `security_user_org[Organization]` → `dim_org[login]` (Many-to-One)

### Step 3: Create RLS Roles

1. Click **Modeling** → **Manage Roles**
2. Click **Create**
3. Name: `OrgViewer`
4. Add DAX filter:

```dax
dim_enterprise[slug] IN 
VALUES(security_user_org[Enterprise])
```

5. Add filter for `dim_org`:

```dax
dim_org[login] IN 
VALUES(security_user_org[Organization])
```

6. Click **Save**

### Step 4: Test RLS

1. Click **Modeling** → **View As**
2. Select role: `OrgViewer`
3. Enter test user: `user1@company.com`
4. Click **OK**
5. Verify data is filtered correctly

### Step 5: Assign Users to Roles (Power BI Service)

1. Publish report to Power BI Service
2. Go to **Dataset** → **Security**
3. Add users/groups to `OrgViewer` role
4. Users will only see data for their assigned orgs

---

## Incremental Refresh

Incremental refresh improves performance by only refreshing recent data.

### Prerequisites

- Power BI Premium or Premium Per User license
- Data source supports query folding (SQL, not CSV)

### Setup

1. **Switch to Data View**
   - Click **Data** icon (left navigation)

2. **Configure Incremental Refresh**
   - Right-click `fact_pr` → **Incremental refresh**
   - Enable: **On**
   - **Incremental refresh settings**:
     - **Archive rows older than**: 12 months
     - **Incrementally refresh rows in the last**: 1 month
   - **RangeStart** and **RangeEnd** parameters are auto-created

3. **Apply to Other Fact Tables**
   - Repeat for: `fact_commit`, `fact_issue`, `fact_ghas_alert`
   - For `fact_copilot_usage`, use `date_id` instead of `created_at`

4. **Publish and Configure**
   - Publish to Power BI Service
   - Go to **Dataset** → **Settings** → **Incremental refresh**
   - Set refresh schedule (e.g., daily at 2 AM)

---

## Publishing and Sharing

### Step 1: Publish to Power BI Service

1. Click **Home** → **Publish**
2. Select workspace (or create new)
3. Click **Select**
4. Wait for upload to complete
5. Click **Open 'Your Report' in Power BI** (or go to powerbi.com)

### Step 2: Configure Data Refresh

1. Go to **Workspace** → **Datasets**
2. Click **...** (more options) → **Schedule refresh**
3. Configure:
   - **Refresh frequency**: Daily, Weekly, etc.
   - **Time**: Choose time
   - **Data source credentials**: Enter credentials
4. Click **Apply**

### Step 3: Share Dashboard

1. Open the report in Power BI Service
2. Click **Share** (top right)
3. Enter email addresses
4. Choose permissions:
   - **Viewer**: Read-only
   - **Contributor**: Can edit
5. Click **Share**

### Step 4: Create App (Optional)

For enterprise distribution:

1. Go to **Workspace** → **Create app**
2. Configure:
   - App name
   - Description
   - Access permissions
3. **Publish** app
4. Share app link with users

---

## Best Practices

### Performance

- Use **Import mode** for small datasets (< 1GB)
- Use **DirectQuery** for large datasets (requires Premium)
- **Hide unused columns** in Model view
- **Aggregate data** at the source when possible

### Design

- **Consistent color scheme** across visuals
- **Clear titles** for all visuals
- **Appropriate chart types** (don't use pie charts for > 5 categories)
- **Responsive layout** (test on different screen sizes)

### Security

- **Always implement RLS** for multi-tenant scenarios
- **Review permissions** regularly
- **Use Azure AD groups** for role assignments
- **Audit access** using Power BI audit logs

### Maintenance

- **Document measures** (add descriptions)
- **Version control** (export .pbix files to Git)
- **Monitor refresh failures**
- **Update data model** as schema evolves

---

## Troubleshooting

### Issue: Relationships Not Working

**Solution**: 
- Verify cardinality is correct (One-to-Many)
- Check for data type mismatches
- Ensure no duplicate keys in dimension tables

### Issue: Measures Return Blank

**Solution**:
- Check filter context (may be filtering out all rows)
- Verify relationships are active
- Check for NULL values in key columns

### Issue: Date Filtering Not Working

**Solution**:
- Verify date relationships are created
- Check `dim_date` table has all required dates
- Ensure fact table dates are within `dim_date` range

### Issue: RLS Not Filtering

**Solution**:
- Verify user is assigned to role in Power BI Service
- Check DAX filter syntax
- Test using "View As" feature

---

## Additional Resources

- [Power BI Documentation](https://docs.microsoft.com/power-bi/)
- [DAX Function Reference](https://docs.microsoft.com/dax/)
- [Power BI Community](https://community.powerbi.com/)

---

**Last Updated**: 2024
**Version**: 1.0


