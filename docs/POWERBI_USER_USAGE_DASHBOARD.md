# Power BI Dashboard Guide - Copilot User Usage Analytics

## Overview

This guide provides step-by-step instructions for creating a comprehensive Power BI dashboard using the `copilot-user-usage.csv` data. The dashboard will help visualize user adoption, productivity metrics, and engagement patterns for GitHub Copilot.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Data Import](#data-import)
3. [Data Modeling](#data-modeling)
4. [DAX Measures](#dax-measures)
5. [Visualizations](#visualizations)
6. [Dashboard Layout](#dashboard-layout)
7. [Interactivity](#interactivity)
8. [Best Practices](#best-practices)
9. [Sample Reports](#sample-reports)

---

## Prerequisites

### Required Tools
- **Power BI Desktop** (latest version recommended)
- Generated `copilot-user-usage.csv` file

### Skills Needed
- Basic Power BI knowledge
- Understanding of DAX formulas (provided in this guide)
- Familiarity with data visualization concepts

---

## Data Import

### Step 1: Import CSV Data

1. Open **Power BI Desktop**
2. Click **Home** → **Get Data** → **Text/CSV**
3. Navigate to `copilot-user-usage.csv`
4. Click **Load**

### Step 2: Review Data Types

In **Power Query Editor** (Transform Data), verify column types:

| Column | Type | Action |
|--------|------|--------|
| Date | Text | Keep as is (empty column) |
| user_login | Text | No change |
| interactions | Whole Number | No change |
| completions | Whole Number | No change |
| acceptances | Whole Number | No change |
| acceptance_rate | Decimal Number | No change |
| days_active | Whole Number | No change |
| loc_suggested_add | Whole Number | No change |
| loc_added | Whole Number | No change |
| loc_deleted | Whole Number | No change |
| top_model | Text | No change |
| top_language | Text | No change |
| top_feature | Text | No change |

3. Click **Close & Apply**

### Step 3: Add Calculated Columns (Optional)

In the **Data** view, add helpful calculated columns:

```DAX
// Net Lines of Code
net_loc = [loc_added] - [loc_deleted]

// Activity Level (segmentation)
Activity Level = 
SWITCH(
    TRUE(),
    [days_active] >= 15, "Highly Active",
    [days_active] >= 7, "Moderately Active",
    [days_active] >= 3, "Low Activity",
    "Minimal Activity"
)

// Acceptance Rate Category
Acceptance Category = 
SWITCH(
    TRUE(),
    [acceptance_rate] >= 30, "High Acceptor (30%+)",
    [acceptance_rate] >= 15, "Medium Acceptor (15-30%)",
    [acceptance_rate] >= 5, "Low Acceptor (5-15%)",
    "Very Low (<5%)"
)

// Productivity Score (weighted metric)
Productivity Score = 
([acceptances] * 2) + ([interactions] * 0.5) + [days_active]
```

---

## Data Modeling

### Create Supporting Tables

#### 1. Date Table (for time intelligence)

Although the Date column is empty, you may want a date table for future expansions:

```DAX
DateTable = 
CALENDAR(DATE(2025, 1, 1), DATE(2025, 12, 31))
```

Add columns:
```DAX
Year = YEAR([Date])
Month = FORMAT([Date], "MMM")
MonthNumber = MONTH([Date])
Quarter = "Q" & QUARTER([Date])
```

#### 2. Feature Dimension Table

Create a separate table for feature analysis:

```DAX
Features = 
DISTINCT(
    UNION(
        SELECTCOLUMNS(
            'copilot-user-usage',
            "Feature", [top_feature]
        )
    )
)
```

#### 3. Language Dimension Table

```DAX
Languages = 
DISTINCT(
    SELECTCOLUMNS(
        'copilot-user-usage',
        "Language", [top_language]
    )
)
```

#### 4. Model Dimension Table

```DAX
Models = 
DISTINCT(
    SELECTCOLUMNS(
        'copilot-user-usage',
        "Model", [top_model]
    )
)
```

---

## DAX Measures

Create these measures for your dashboard:

### Summary Metrics

```DAX
// Total Users
Total Users = COUNTROWS('copilot-user-usage')

// Active Users (with any activity)
Active Users = 
CALCULATE(
    COUNTROWS('copilot-user-usage'),
    'copilot-user-usage'[completions] > 0 || 
    'copilot-user-usage'[interactions] > 0
)

// Highly Active Users (15+ days)
Highly Active Users = 
CALCULATE(
    COUNTROWS('copilot-user-usage'),
    'copilot-user-usage'[days_active] >= 15
)

// Total Interactions
Total Interactions = SUM('copilot-user-usage'[interactions])

// Total Completions
Total Completions = SUM('copilot-user-usage'[completions])

// Total Acceptances
Total Acceptances = SUM('copilot-user-usage'[acceptances])

// Average Acceptance Rate
Avg Acceptance Rate = AVERAGE('copilot-user-usage'[acceptance_rate])

// Overall Acceptance Rate (calculated)
Overall Acceptance Rate = 
DIVIDE(
    SUM('copilot-user-usage'[acceptances]),
    SUM('copilot-user-usage'[completions]),
    0
) * 100

// Total LOC Added
Total LOC Added = SUM('copilot-user-usage'[loc_added])

// Total LOC Suggested
Total LOC Suggested = SUM('copilot-user-usage'[loc_suggested_add])

// Average Days Active
Avg Days Active = AVERAGE('copilot-user-usage'[days_active])

// Total Active Days (sum)
Total Active Days = SUM('copilot-user-usage'[days_active])
```

### Productivity Metrics

```DAX
// LOC Acceptance Rate
LOC Acceptance Rate = 
DIVIDE(
    SUM('copilot-user-usage'[loc_added]),
    SUM('copilot-user-usage'[loc_suggested_add]),
    0
) * 100

// Net LOC
Net LOC = 
SUM('copilot-user-usage'[loc_added]) - SUM('copilot-user-usage'[loc_deleted])

// Avg Completions per User
Avg Completions per User = 
DIVIDE(
    SUM('copilot-user-usage'[completions]),
    COUNTROWS('copilot-user-usage'),
    0
)

// Avg Acceptances per User
Avg Acceptances per User = 
DIVIDE(
    SUM('copilot-user-usage'[acceptances]),
    COUNTROWS('copilot-user-usage'),
    0
)

// Avg LOC Added per User
Avg LOC per User = 
DIVIDE(
    SUM('copilot-user-usage'[loc_added]),
    COUNTROWS('copilot-user-usage'),
    0
)

// Completion Efficiency (completions per day active)
Completion Efficiency = 
DIVIDE(
    SUM('copilot-user-usage'[completions]),
    SUM('copilot-user-usage'[days_active]),
    0
)
```

### Engagement Metrics

```DAX
// Engagement Score (custom formula)
Engagement Score = 
DIVIDE(
    SUM('copilot-user-usage'[interactions]) + 
    SUM('copilot-user-usage'[acceptances]),
    COUNTROWS('copilot-user-usage'),
    0
)

// % Users with High Acceptance
% High Acceptance Users = 
DIVIDE(
    CALCULATE(
        COUNTROWS('copilot-user-usage'),
        'copilot-user-usage'[acceptance_rate] >= 30
    ),
    COUNTROWS('copilot-user-usage'),
    0
) * 100

// % Highly Active Users
% Highly Active = 
DIVIDE(
    [Highly Active Users],
    [Total Users],
    0
) * 100

// Adoption Rate (users with 3+ days active)
Adoption Rate = 
DIVIDE(
    CALCULATE(
        COUNTROWS('copilot-user-usage'),
        'copilot-user-usage'[days_active] >= 3
    ),
    COUNTROWS('copilot-user-usage'),
    0
) * 100
```

### Comparison Metrics

```DAX
// Median Acceptance Rate
Median Acceptance Rate = 
MEDIAN('copilot-user-usage'[acceptance_rate])

// 75th Percentile Acceptance
P75 Acceptance Rate = 
PERCENTILEX.INC(
    'copilot-user-usage',
    'copilot-user-usage'[acceptance_rate],
    0.75
)

// 25th Percentile Acceptance
P25 Acceptance Rate = 
PERCENTILEX.INC(
    'copilot-user-usage',
    'copilot-user-usage'[acceptance_rate],
    0.25
)
```

---

## Visualizations

### Page 1: Executive Overview

#### KPI Cards (Top Row)
Create **Card** visuals for:

1. **Total Users**
   - Measure: `Total Users`
   - Format: Number, no decimals
   - Callout Value: Large, bold

2. **Active Users**
   - Measure: `Active Users`
   - Format: Include percentage: `Active Users` / `Total Users`

3. **Overall Acceptance Rate**
   - Measure: `Overall Acceptance Rate`
   - Format: Percentage with 1 decimal
   - Conditional Formatting: Green if >20%, Orange if 10-20%, Red if <10%

4. **Total LOC Added**
   - Measure: `Total LOC Added`
   - Format: Number with thousands separator

5. **Avg Days Active**
   - Measure: `Avg Days Active`
   - Format: Decimal with 1 place

#### Clustered Bar Chart - Top 20 Users by Acceptance Rate
- **Visualization**: Clustered Bar Chart
- **Y-axis**: `user_login` (Top 20 by Acceptance Rate)
- **X-axis**: `acceptance_rate`
- **Data Labels**: On
- **Title**: "Top 20 Users by Acceptance Rate"
- **Sort By**: Descending acceptance rate

#### Donut Chart - Activity Distribution
- **Visualization**: Donut Chart
- **Legend**: `Activity Level` (calculated column)
- **Values**: `Total Users`
- **Data Labels**: Percentage
- **Title**: "User Activity Distribution"

#### Stacked Column Chart - Feature Usage
- **Visualization**: Stacked Column Chart
- **X-axis**: `top_feature`
- **Y-axis**: `Total Users`
- **Legend**: `Acceptance Category`
- **Title**: "Feature Usage by Acceptance Level"

### Page 2: User Adoption & Engagement

#### Scatter Plot - Engagement Analysis
- **Visualization**: Scatter Chart
- **X-axis**: `days_active`
- **Y-axis**: `acceptance_rate`
- **Size**: `completions`
- **Legend**: `top_feature`
- **Play Axis**: (optional if you add time dimension)
- **Title**: "User Engagement: Days Active vs Acceptance Rate"

#### Histogram - Acceptance Rate Distribution
- **Visualization**: Column Chart with custom bins
- **X-axis**: Create bins for acceptance_rate (0-10%, 10-20%, 20-30%, 30-40%, 40%+)
- **Y-axis**: Count of users
- **Title**: "Distribution of Acceptance Rates"

**Create bins with DAX:**
```DAX
Acceptance Bin = 
SWITCH(
    TRUE(),
    [acceptance_rate] >= 40, "40%+",
    [acceptance_rate] >= 30, "30-40%",
    [acceptance_rate] >= 20, "20-30%",
    [acceptance_rate] >= 10, "10-20%",
    "0-10%"
)
```

#### Table - User Details
- **Visualization**: Table
- **Columns**: 
  - `user_login`
  - `days_active`
  - `completions`
  - `acceptances`
  - `acceptance_rate`
  - `top_feature`
  - `top_language`
- **Conditional Formatting**: 
  - Green bars for high acceptance_rate
  - Color scale for days_active
- **Filters**: Top 100 users

### Page 3: Productivity Insights

#### Gauge - Overall Acceptance Rate
- **Visualization**: Gauge
- **Value**: `Overall Acceptance Rate`
- **Min**: 0
- **Max**: 100
- **Target**: 25 (industry benchmark)
- **Color Bands**:
  - Red: 0-10
  - Yellow: 10-25
  - Green: 25-100

#### Line Chart - Acceptance Rate Trends (by user quintile)
Create calculated columns for quintiles:
```DAX
User Quintile = 
VAR CurrentUser = [user_login]
VAR TotalUsers = COUNTROWS(ALL('copilot-user-usage'))
VAR CurrentRank = 
    RANKX(
        ALL('copilot-user-usage'),
        [acceptance_rate],
        ,
        DESC
    )
VAR Quintile = ROUNDUP(CurrentRank / (TotalUsers / 5), 0)
RETURN
    "Q" & Quintile
```

- **Visualization**: Line Chart
- **X-axis**: `User Quintile` (Q1-Q5)
- **Y-axis**: `Avg Acceptance Rate`
- **Title**: "Acceptance Rate by User Quintile"

#### Clustered Bar Chart - Language Performance
- **Visualization**: Clustered Bar Chart
- **Y-axis**: `top_language` (Top 15)
- **X-axis**: 
  - `Avg Acceptance Rate`
  - `Avg Completions per User`
- **Data Labels**: On
- **Title**: "Language Performance Metrics"

#### Matrix - Detailed Productivity
- **Visualization**: Matrix
- **Rows**: `top_feature`
- **Columns**: `top_language`
- **Values**: 
  - `Avg Acceptance Rate`
  - `Total LOC Added`
- **Conditional Formatting**: Heatmap style

### Page 4: Technology Stack Analysis

#### Treemap - Language Distribution
- **Visualization**: Treemap
- **Group**: `top_language`
- **Values**: `Total Users`
- **Tooltips**: 
  - `Avg Acceptance Rate`
  - `Total Completions`
- **Title**: "Programming Language Distribution"

#### Clustered Column Chart - Model Usage
- **Visualization**: Clustered Column Chart
- **X-axis**: `top_model`
- **Y-axis**: `Total Users`
- **Legend**: None
- **Data Labels**: On
- **Title**: "AI Model Adoption"
- **Sort By**: Descending user count

#### Stacked Bar Chart - Feature by Model
- **Visualization**: Stacked Bar Chart
- **Y-axis**: `top_model`
- **X-axis**: `Total Users`
- **Legend**: `top_feature`
- **Title**: "Feature Usage by AI Model"

#### Pie Chart - Feature Distribution
- **Visualization**: Pie Chart
- **Legend**: `top_feature`
- **Values**: `Total Users`
- **Data Labels**: Percentage + Category
- **Title**: "Copilot Feature Distribution"

### Page 5: Power Users & Insights

#### Table - Top 50 Power Users
- **Visualization**: Table
- **Columns**:
  - `user_login`
  - `days_active`
  - `interactions`
  - `completions`
  - `acceptances`
  - `acceptance_rate`
  - `loc_added`
  - `net_loc` (calculated)
  - `Productivity Score` (calculated)
- **Sorting**: By Productivity Score (descending)
- **Conditional Formatting**:
  - Data bars for numeric columns
  - Color scale for acceptance_rate
- **Filter**: Top 50 by Productivity Score

#### Scatter Plot - Completion vs Acceptance
- **Visualization**: Scatter Chart
- **X-axis**: `completions`
- **Y-axis**: `acceptances`
- **Size**: `days_active`
- **Legend**: `Activity Level`
- **Add Trend Line**: Yes
- **Title**: "Completion vs Acceptance Patterns"

#### Funnel Chart - Engagement Funnel
Create a calculated table for funnel:
```DAX
EngagementFunnel = 
UNION(
    ROW("Stage", "All Users", "Count", [Total Users]),
    ROW("Stage", "3+ Days Active", "Count", 
        CALCULATE(COUNTROWS('copilot-user-usage'), 
                  'copilot-user-usage'[days_active] >= 3)),
    ROW("Stage", "10+ Completions", "Count", 
        CALCULATE(COUNTROWS('copilot-user-usage'), 
                  'copilot-user-usage'[completions] >= 10)),
    ROW("Stage", "5+ Acceptances", "Count", 
        CALCULATE(COUNTROWS('copilot-user-usage'), 
                  'copilot-user-usage'[acceptances] >= 5)),
    ROW("Stage", "15%+ Acceptance Rate", "Count", 
        CALCULATE(COUNTROWS('copilot-user-usage'), 
                  'copilot-user-usage'[acceptance_rate] >= 15))
)
```

- **Visualization**: Funnel Chart
- **Group**: `Stage`
- **Values**: `Count`
- **Title**: "User Engagement Funnel"

---

## Dashboard Layout

### Color Scheme
Use GitHub-inspired colors for consistency:

- **Primary**: #0969DA (GitHub blue)
- **Success**: #1F883D (Green)
- **Warning**: #BF8700 (Orange)
- **Danger**: #CF222E (Red)
- **Neutral**: #656D76 (Gray)
- **Background**: #F6F8FA (Light gray)

### Typography
- **Titles**: Segoe UI Bold, 14-16pt
- **KPIs**: Segoe UI Bold, 36-48pt
- **Labels**: Segoe UI Regular, 10-12pt

### Layout Best Practices

1. **Executive Page**: 
   - KPIs at top
   - Key charts in 2x2 grid below
   - Most important metrics first

2. **Detail Pages**:
   - Use consistent spacing (20px margins)
   - Align visuals to grid
   - Group related metrics

3. **Navigation**:
   - Add page navigation buttons
   - Use bookmarks for key insights
   - Include "Reset Filters" button

---

## Interactivity

### Slicers

Add these slicers to filter the dashboard:

1. **Activity Level Slicer**
   - Type: Dropdown or Checkbox
   - Field: `Activity Level`
   - Position: Top-left of each page

2. **Feature Slicer**
   - Type: Dropdown
   - Field: `top_feature`
   - Position: Top-center

3. **Language Slicer**
   - Type: Dropdown
   - Field: `top_language`
   - Position: Top-right

4. **Days Active Range Slicer**
   - Type: Between slider
   - Field: `days_active`
   - Position: Below other slicers

5. **Acceptance Rate Range**
   - Type: Between slider
   - Field: `acceptance_rate`
   - Position: Below days active

### Cross-Filtering

Configure interactions:
- **KPI cards**: No interaction (static)
- **Charts**: Enable cross-filter for related visuals
- **Tables**: Enable highlight for charts

### Drill-Through Pages

Create a drill-through page for user details:

1. Create new page "User Details"
2. Add drill-through filter: `user_login`
3. Add visuals:
   - User summary card
   - Activity breakdown
   - Language/feature mix
   - Comparison to averages

---

## Best Practices

### Performance Optimization

1. **Limit Visual Count**: Max 10-12 visuals per page
2. **Use Aggregations**: Pre-calculate metrics in DAX
3. **Filter Early**: Apply filters at data source when possible
4. **Reduce Cardinality**: Bin continuous variables
5. **Use Calculated Columns Sparingly**: Prefer measures

### Design Principles

1. **F-Pattern Layout**: Place key metrics top-left
2. **3-Second Rule**: Users should grasp main insight in 3 seconds
3. **Consistent Colors**: Use color meaningfully (red=bad, green=good)
4. **White Space**: Don't overcrowd pages
5. **Progressive Disclosure**: High-level → detailed across pages

### Data Quality

1. **Handle Nulls**: Replace with 0 or "Unknown"
2. **Validate Metrics**: Cross-check totals
3. **Document Assumptions**: Add text boxes explaining calculations
4. **Version Control**: Save report versions with dates

### Accessibility

1. **Alt Text**: Add descriptions to all visuals
2. **Color Blind Safe**: Use patterns in addition to colors
3. **Keyboard Navigation**: Ensure tab order is logical
4. **High Contrast**: Support high contrast mode

---

## Sample Reports

### Executive Summary Template

**Page Title**: "GitHub Copilot - Executive Summary"

**Layout**:
```
┌─────────────────────────────────────────────────────┐
│  GitHub Copilot Usage Dashboard                     │
│  Last Updated: [Today's Date]                       │
└─────────────────────────────────────────────────────┘

┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐
│ 540     │ │ 498     │ │ 18.4%   │ │ 234.5K  │ │ 9.2     │
│ Total   │ │ Active  │ │ Avg     │ │ LOC     │ │ Avg Days│
│ Users   │ │ Users   │ │ Accept  │ │ Added   │ │ Active  │
└─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘

┌────────────────────┐  ┌────────────────────┐
│ Top Users by       │  │ Activity           │
│ Acceptance Rate    │  │ Distribution       │
│ [Bar Chart]        │  │ [Donut Chart]      │
└────────────────────┘  └────────────────────┘

┌────────────────────┐  ┌────────────────────┐
│ Feature Usage      │  │ Language           │
│ [Column Chart]     │  │ Performance        │
│                    │  │ [Bar Chart]        │
└────────────────────┘  └────────────────────┘
```

### User Adoption Template

**Page Title**: "User Adoption & Engagement Analysis"

**Key Metrics**:
- Adoption Rate: % users with 3+ days active
- Power Users: Top 10% by activity
- Engagement Score: Custom weighted metric

**Insights to Highlight**:
- Which features drive highest engagement?
- What's the acceptance rate distribution?
- Correlation between days active and acceptance rate

### Technology Stack Template

**Page Title**: "Technology Stack Insights"

**Questions to Answer**:
- Which languages have highest Copilot adoption?
- Which AI models are most popular?
- How does feature usage vary by language?

---

## Export and Sharing

### Publishing Options

1. **Power BI Service**: Publish to workspace for web access
2. **PDF Export**: For offline reports
3. **PowerPoint**: Export visuals for presentations
4. **Excel**: Export data for further analysis

### Scheduled Refresh

If connected to live data source:
1. Publish to Power BI Service
2. Configure data source credentials
3. Set refresh schedule (daily/weekly)
4. Enable email notifications on failure

### Sharing Best Practices

1. **Create App**: Package dashboard as Power BI app
2. **Row-Level Security**: Filter data by org/team if needed
3. **Usage Metrics**: Enable to track dashboard usage
4. **Q&A**: Enable natural language queries

---

## Troubleshooting

### Common Issues

**Issue**: Acceptance rate shows >100%
- **Solution**: Check data quality; acceptances shouldn't exceed completions

**Issue**: Slow performance with slicers
- **Solution**: Use DAX measures instead of calculated columns; reduce visual count

**Issue**: Blank values in top_model
- **Solution**: Replace with "Unknown" using DAX: `IF(ISBLANK([top_model]), "Unknown", [top_model])`

**Issue**: Users with 0 days active
- **Solution**: Apply filter: `days_active > 0`

---

## Next Steps

1. **Automate Data Refresh**: Schedule daily transform runs
2. **Add Time Series**: Incorporate historical data for trend analysis
3. **Benchmark Data**: Add industry averages for comparison
4. **Custom Metrics**: Create team-specific KPIs
5. **Alerts**: Set up data-driven alerts for key thresholds

---

## Additional Resources

- [Power BI Documentation](https://docs.microsoft.com/power-bi/)
- [DAX Function Reference](https://docs.microsoft.com/dax/)
- [Power BI Community](https://community.powerbi.com/)
- [GitHub Copilot Metrics API](https://docs.github.com/en/rest/copilot)

---

## Appendix: Complete DAX Collection

See [DAX_MEASURES_COMPREHENSIVE.md](DAX_MEASURES_COMPREHENSIVE.md) for additional measures and formulas.

---

**Document Version**: 1.0  
**Last Updated**: December 16, 2025  
**Author**: GitHub Copilot Dashboard Team
