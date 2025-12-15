# User Usage Transform

## Overview

The `transform_user_usage.py` module creates user-level aggregated Copilot usage summaries from the raw daily usage data. This produces a CSV file with one row per user showing their total usage statistics across all days.

## Output Format

The generated CSV (`copilot-user-usage.csv`) contains the following columns:

| Column | Description |
|--------|-------------|
| `Date ` | Empty date column (for compatibility) |
| `user_login` | GitHub username |
| `interactions` | Total user-initiated interactions (chat, agent requests) |
| `completions` | Total code completions offered |
| `acceptances` | Total code completions accepted |
| `acceptance_rate` | Percentage of completions accepted (%) |
| `days_active` | Number of unique days user was active |
| `loc_suggested_add` | Total lines of code suggested to add |
| `loc_added` | Total lines of code actually added |
| `loc_deleted` | Total lines of code deleted |
| `top_model` | Most frequently used AI model |
| `top_language` | Most frequently used programming language |
| `top_feature` | Most frequently used Copilot feature |

## Usage

### Command Line

```bash
# Transform for specific enterprise
python etl/transform_user_usage.py <enterprise-slug> [output-file]

# Examples
python etl/transform_user_usage.py octodemo
python etl/transform_user_usage.py avocado-corp copilot-user-summary.csv
```

### Programmatic Usage

```python
from etl.transform_user_usage import transform_user_usage

# Generate user usage summary
count = transform_user_usage('octodemo', 'user-usage.csv')
print(f"Generated {count} user records")
```

## Data Source

- **Input**: `raw/enterprise/<slug>/copilot_usage_users.json`
- **Format**: Daily user-level usage records from GitHub Copilot Metrics API
- **Output**: Aggregated CSV with one row per user

## Aggregation Logic

The transform performs the following aggregations:

1. **Groups by user_login** - All daily records for each user are combined
2. **Sums numeric metrics** - Interactions, completions, acceptances, LOC metrics
3. **Counts unique days** - Tracks distinct dates where user had activity
4. **Calculates acceptance rate** - `(acceptances / completions) * 100`
5. **Determines top usage** - Most common model, language, and feature by activity count

## Feature Mappings

The transform maps internal feature names to user-friendly display names:

| Internal Name | Display Name |
|---------------|--------------|
| `code_completion` | Code Completion |
| `chat` | Ask |
| `agent` | Agent |
| `inline_chat` | Inline Chat |
| `edits` | Edit |

## Example Output

```csv
Date ,user_login,interactions,completions,acceptances,acceptance_rate,days_active,loc_suggested_add,loc_added,loc_deleted,top_model,top_language,top_feature
,developer1,352,1074,77,7.17,17,8377,11151,3151,unknown,javascript,Agent
,developer2,80,236,10,4.24,10,232,1354,550,unknown,typescriptreact,Agent
,developer3,24,50,15,30.0,5,521,102,0,unknown,yaml,Ask
```

## Use Cases

1. **User-Level Analysis** - Identify power users and adoption patterns
2. **Performance Benchmarking** - Compare acceptance rates across developers
3. **Language Insights** - Understand which languages benefit most from Copilot
4. **Feature Adoption** - Track usage of chat, agent, and completion features
5. **Engagement Metrics** - Monitor days active and interaction patterns

## Integration with Power BI

This CSV can be imported directly into Power BI to create:

- User leaderboards
- Acceptance rate distributions
- Language and feature adoption charts
- Activity heatmaps
- Cohort analysis

## Notes

- Users with zero activity across all days are excluded
- The `Date ` column is intentionally empty for compatibility with existing reports
- Model information defaults to "unknown" if not provided in the API response
- Acceptance rate is rounded to 2 decimal places
- Records are sorted alphabetically by user_login
