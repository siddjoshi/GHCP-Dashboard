import json
import logging
import os
import pathlib
import sys
from typing import List, Dict, Any, Optional

import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Column definitions
DIM_REPO_COLUMNS = [
    "id",
    "name",
    "full_name",
    "visibility",
    "default_branch",
    "allow_security_and_analysis",
    "effective_from",
    "effective_to",
    "is_current",
]

DIM_ENTERPRISE_COLUMNS = [
    "ent_id",
    "slug",
    "name",
    "plan",
    "created_at",
]

DIM_ORG_COLUMNS = [
    "org_id",
    "ent_id",
    "login",
    "name",
    "copilot_enabled",
    "ghas_enabled",
    "effective_from",
    "effective_to",
    "is_current",
]

DIM_USER_COLUMNS = [
    "user_id",
    "login",
    "user_type",
    "created_at",
    "effective_from",
    "effective_to",
    "is_current",
]

DIM_COPILOT_SEAT_COLUMNS = [
    "seat_id",
    "user_id",
    "user_login",
    "ent_id",
    "org_id",
    "assigned_at",
    "effective_from",
    "effective_to",
    "is_current",
]


def _load_json(path: str):
    """Load JSON file from path."""
    try:
        return json.loads(pathlib.Path(path).read_text())
    except FileNotFoundError:
        logger.warning(f"File not found: {path}")
        return []
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in file {path}: {e}")
        return []


def build_dim_repo(repos_json: List[dict]):
    df = pd.DataFrame(repos_json)
    if df.empty:
        return pd.DataFrame(columns=DIM_REPO_COLUMNS)
    df["effective_from"] = pd.Timestamp.utcnow()
    df["effective_to"] = pd.Timestamp('2099-12-31')
    df["is_current"] = True
    return df[DIM_REPO_COLUMNS]


def build_fact_pr(prs_json: List[dict]):
    """Transform pull request data into fact table format."""
    df = pd.DataFrame(prs_json)
    if df.empty:
        return df
    
    # Extract repository ID from metadata (added in transform_all) or from PR structure
    if "_repo_id" in df.columns:
        df["repo_id"] = df["_repo_id"]
    elif "head" in df.columns:
        df["repo_id"] = df["head"].apply(
            lambda x: x.get("repo", {}).get("id") if isinstance(x, dict) and x.get("repo") else None
        )
    elif "base" in df.columns:
        df["repo_id"] = df["base"].apply(
            lambda x: x.get("repo", {}).get("id") if isinstance(x, dict) and x.get("repo") else None
        )
    
    # Extract author ID from user object
    if "user" in df.columns:
        df["author_id"] = df["user"].apply(
            lambda x: x.get("id") if isinstance(x, dict) and x else None
        )
    
    # Extract first review time (from timeline events if available)
    # Note: This would require additional API calls to get PR reviews
    # For now, we'll calculate review_time_hours as time from created to merged
    # In production, you'd fetch PR reviews separately
    
    # Convert timestamps
    df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    df["merged_at"] = pd.to_datetime(df["merged_at"], utc=True)
    df["closed_at"] = pd.to_datetime(df["closed_at"], utc=True)
    
    # Calculate lead time (creation to merge)
    df["lead_time_hours"] = (df["merged_at"] - df["created_at"]).dt.total_seconds() / 3600
    
    # Calculate review time (approximation: time from created to merged)
    # In production, replace with actual first review time
    df["review_time_hours"] = df["lead_time_hours"]
    
    # Calculate merge time (time from last commit to merge, approximated as lead time)
    df["merge_time_hours"] = df["lead_time_hours"]
    
    # Rename id to pr_id
    if "id" in df.columns:
        df = df.rename(columns={"id": "pr_id"})
    
    # Select columns matching schema
    columns = [
        "pr_id",
        "repo_id",
        "author_id",
        "created_at",
        "merged_at",
        "closed_at",
        "review_time_hours",
        "lead_time_hours",
        "merge_time_hours",
        "state",
    ]
    available_cols = [col for col in columns if col in df.columns]
    
    return df[available_cols] if available_cols else df


def build_dim_enterprise(enterprise_json: Dict[str, Any]) -> pd.DataFrame:
    """Transform enterprise data into dimension table format."""
    if not enterprise_json:
        return pd.DataFrame(columns=DIM_ENTERPRISE_COLUMNS)
    
    # Convert single dict to list for consistent processing
    data = [enterprise_json] if isinstance(enterprise_json, dict) else enterprise_json
    df = pd.DataFrame(data)
    
    if df.empty:
        return pd.DataFrame(columns=DIM_ENTERPRISE_COLUMNS)
    
    # Rename id to ent_id
    if "id" in df.columns:
        df = df.rename(columns={"id": "ent_id"})
    
    # Convert timestamps
    if "created_at" in df.columns:
        df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    
    # Select and return columns
    available_cols = [col for col in DIM_ENTERPRISE_COLUMNS if col in df.columns]
    return df[available_cols]


def build_dim_org(orgs_json: List[dict], ent_id: Optional[int] = None) -> pd.DataFrame:
    """Transform organization data into dimension table format."""
    if not orgs_json:
        return pd.DataFrame(columns=DIM_ORG_COLUMNS)
    
    df = pd.DataFrame(orgs_json)
    if df.empty:
        return pd.DataFrame(columns=DIM_ORG_COLUMNS)
    
    # Rename id to org_id
    if "id" in df.columns:
        df = df.rename(columns={"id": "org_id"})
    
    # Add enterprise ID if provided
    if ent_id is not None:
        df["ent_id"] = ent_id
    
    # Add default values for boolean flags if not present
    if "copilot_enabled" not in df.columns:
        df["copilot_enabled"] = False
    if "ghas_enabled" not in df.columns:
        df["ghas_enabled"] = False
    
    # Add SCD2 fields
    df["effective_from"] = pd.Timestamp.utcnow()
    df["effective_to"] = pd.Timestamp('2099-12-31')
    df["is_current"] = True
    
    # Select available columns
    available_cols = [col for col in DIM_ORG_COLUMNS if col in df.columns]
    return df[available_cols]


def build_dim_user(users_data: List[dict]) -> pd.DataFrame:
    """Transform user data into dimension table format."""
    if not users_data:
        return pd.DataFrame(columns=DIM_USER_COLUMNS)
    
    df = pd.DataFrame(users_data)
    if df.empty:
        return pd.DataFrame(columns=DIM_USER_COLUMNS)
    
    # Rename id to user_id
    if "id" in df.columns:
        df = df.rename(columns={"id": "user_id"})
    
    # Add default user_type if not present
    if "user_type" not in df.columns and "type" in df.columns:
        df["user_type"] = df["type"]
    elif "user_type" not in df.columns:
        df["user_type"] = "User"
    
    # Convert timestamps
    if "created_at" in df.columns:
        df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    
    # Add SCD2 fields
    df["effective_from"] = pd.Timestamp.utcnow()
    df["effective_to"] = pd.Timestamp('2099-12-31')
    df["is_current"] = True
    
    # Select available columns
    available_cols = [col for col in DIM_USER_COLUMNS if col in df.columns]
    return df[available_cols]


def build_dim_copilot_seat(seats_json: List[dict], ent_id: Optional[int] = None, org_id: Optional[int] = None) -> pd.DataFrame:
    """Transform Copilot seat assignment data into dimension table format."""
    if not seats_json:
        return pd.DataFrame(columns=DIM_COPILOT_SEAT_COLUMNS)
    
    df = pd.DataFrame(seats_json)
    if df.empty:
        return pd.DataFrame(columns=DIM_COPILOT_SEAT_COLUMNS)
    
    # Extract user information from nested structures using vectorized operations
    if "assignee" in df.columns:
        # Use json_normalize for better performance with nested data
        assignee_data = pd.json_normalize(df["assignee"].dropna())
        if not assignee_data.empty and "id" in assignee_data.columns:
            df["user_id"] = assignee_data["id"].values
            df["login"] = assignee_data.get("login", pd.Series([None] * len(assignee_data))).values
        else:
            df["user_id"] = None
            df["login"] = None
    elif "user" in df.columns:
        # Use json_normalize for better performance with nested data
        user_data = pd.json_normalize(df["user"].dropna())
        if not user_data.empty and "id" in user_data.columns:
            df["user_id"] = user_data["id"].values
            df["login"] = user_data.get("login", pd.Series([None] * len(user_data))).values
        else:
            df["user_id"] = None
            df["login"] = None
    
    # Generate seat_id (composite of user_id and assignment time)
    if "user_id" in df.columns:
        df["seat_id"] = df["user_id"]
    
    # Add enterprise and org IDs if provided
    if ent_id is not None:
        df["ent_id"] = ent_id
    if org_id is not None:
        df["org_id"] = org_id
    
    # Handle timestamps
    if "last_activity_at" in df.columns:
        df["assigned_at"] = pd.to_datetime(df["last_activity_at"], utc=True)
    elif "created_at" in df.columns:
        df["assigned_at"] = pd.to_datetime(df["created_at"], utc=True)
    else:
        df["assigned_at"] = pd.Timestamp.utcnow()
    
    # Add SCD2 fields
    df["effective_from"] = pd.Timestamp.utcnow()
    df["effective_to"] = pd.Timestamp('2099-12-31')
    df["is_current"] = True
    
    # Select available columns
    available_cols = [col for col in DIM_COPILOT_SEAT_COLUMNS if col in df.columns]
    return df[available_cols]


def build_fact_copilot_usage(usage_json: List[dict], ent_id: Optional[int] = None) -> pd.DataFrame:
    """Transform Copilot usage metrics into fact table format.
    
    Handles the new Copilot metrics reports API format which includes:
    - Enterprise-level aggregated metrics (from enterprise-28-day reports)
    - User-level detailed metrics (from users-28-day reports)
    
    The new format has day_totals with nested totals_by_ide, totals_by_feature, etc.
    """
    if not usage_json:
        logger.info("No Copilot usage data to transform")
        return pd.DataFrame()
    
    records = []
    
    for record in usage_json:
        # Handle enterprise-level report format (has day_totals array)
        if "day_totals" in record:
            day_totals = record.get("day_totals", [])
            for day_data in day_totals:
                date = day_data.get("day")
                
                # Create a base record for each day with aggregated metrics
                base_record = {
                    "date": date,
                    "ent_id": ent_id or record.get("enterprise_id"),
                    "org_id": None,
                    "repo_id": None,
                    "user_id": None,
                    "daily_active_users": day_data.get("daily_active_users", 0),
                    "weekly_active_users": day_data.get("weekly_active_users", 0),
                    "monthly_active_users": day_data.get("monthly_active_users", 0),
                    "interactions": day_data.get("user_initiated_interaction_count", 0),
                    "suggestions_offered": day_data.get("code_generation_activity_count", 0),
                    "suggestions_accepted": day_data.get("code_acceptance_activity_count", 0),
                }
                
                # Add IDE-level breakdown
                totals_by_ide = day_data.get("totals_by_ide", [])
                for ide_data in totals_by_ide:
                    ide_record = base_record.copy()
                    ide_record["editor"] = ide_data.get("ide")
                    ide_record["language"] = None  # Aggregated across languages
                    ide_record["interactions"] = ide_data.get("user_initiated_interaction_count", 0)
                    ide_record["suggestions_offered"] = ide_data.get("code_generation_activity_count", 0)
                    ide_record["suggestions_accepted"] = ide_data.get("code_acceptance_activity_count", 0)
                    ide_record["lines_suggested"] = ide_data.get("loc_suggested_to_add_sum", 0)
                    ide_record["lines_accepted"] = ide_data.get("loc_added_sum", 0)
                    ide_record["lines_deleted"] = ide_data.get("loc_deleted_sum", 0)
                    records.append(ide_record)
                
                # If no IDE breakdown, add the base record
                if not totals_by_ide:
                    base_record["editor"] = "all"
                    base_record["language"] = None
                    records.append(base_record)
        
        # Handle user-level report format (has user_id directly)
        elif "user_id" in record:
            date = record.get("day")
            user_id = record.get("user_id")
            user_login = record.get("user_login")
            
            base_record = {
                "date": date,
                "ent_id": ent_id or record.get("enterprise_id"),
                "org_id": None,
                "repo_id": None,
                "user_id": user_id,
                "user_login": user_login,
                "interactions": record.get("user_initiated_interaction_count", 0),
                "suggestions_offered": record.get("code_generation_activity_count", 0),
                "suggestions_accepted": record.get("code_acceptance_activity_count", 0),
                "lines_suggested": record.get("loc_suggested_to_add_sum", 0),
                "lines_accepted": record.get("loc_added_sum", 0),
                "lines_deleted": record.get("loc_deleted_sum", 0),
                "used_agent": record.get("used_agent", False),
                "used_chat": record.get("used_chat", False),
            }
            
            # Add IDE-level breakdown for user
            totals_by_ide = record.get("totals_by_ide", [])
            for ide_data in totals_by_ide:
                ide_record = base_record.copy()
                ide_record["editor"] = ide_data.get("ide")
                ide_record["language"] = None
                ide_record["interactions"] = ide_data.get("user_initiated_interaction_count", 0)
                ide_record["suggestions_offered"] = ide_data.get("code_generation_activity_count", 0)
                ide_record["suggestions_accepted"] = ide_data.get("code_acceptance_activity_count", 0)
                ide_record["lines_suggested"] = ide_data.get("loc_suggested_to_add_sum", 0)
                ide_record["lines_accepted"] = ide_data.get("loc_added_sum", 0)
                ide_record["lines_deleted"] = ide_data.get("loc_deleted_sum", 0)
                # Preserve user_id in IDE-level records
                ide_record["user_id"] = user_id
                ide_record["user_login"] = user_login
                records.append(ide_record)
            
            # If no IDE breakdown, add the base record
            if not totals_by_ide:
                base_record["editor"] = "all"
                base_record["language"] = None
                records.append(base_record)
        
        # Handle legacy format (nested copilot_ide_code_completions)
        elif "copilot_ide_code_completions" in record:
            date = record.get("date")
            code_completions = record.get("copilot_ide_code_completions", {})
            editors = code_completions.get("editors", [])
            
            for editor in editors:
                editor_name = editor.get("name")
                models = editor.get("models", [])
                
                for model in models:
                    languages = model.get("languages", [])
                    
                    for lang in languages:
                        legacy_record = {
                            "date": date,
                            "ent_id": ent_id,
                            "org_id": None,
                            "repo_id": None,
                            "user_id": None,
                            "editor": editor_name,
                            "language": lang.get("name"),
                            "suggestions_offered": lang.get("total_code_suggestions", 0),
                            "suggestions_accepted": lang.get("total_code_acceptances", 0),
                            "lines_suggested": lang.get("total_code_lines_suggested", 0),
                            "lines_accepted": lang.get("total_code_lines_accepted", 0),
                            "total_engaged_users": lang.get("total_engaged_users", 0),
                        }
                        records.append(legacy_record)
    
    if not records:
        logger.info("No Copilot usage records extracted from data")
        return pd.DataFrame()
    
    df = pd.DataFrame(records)
    
    # Convert date to datetime
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], utc=True)
    
    # Convert user_id to nullable integer (from float)
    if "user_id" in df.columns:
        df["user_id"] = df["user_id"].astype('Int64')
    
    # Calculate rejection rate
    if "suggestions_offered" in df.columns and "suggestions_accepted" in df.columns:
        df["suggestions_rejected"] = df["suggestions_offered"] - df["suggestions_accepted"]
    
    # Calculate acceptance rate
    if "suggestions_offered" in df.columns and "suggestions_accepted" in df.columns:
        df["acceptance_rate"] = df.apply(
            lambda row: row["suggestions_accepted"] / row["suggestions_offered"] 
            if row["suggestions_offered"] > 0 else 0, 
            axis=1
        )
    
    logger.info(f"Transformed {len(df)} Copilot usage records")
    return df


def build_fact_commit(commits_json: List[dict], repo_id: Optional[int] = None) -> pd.DataFrame:
    """Transform commit data into fact table format."""
    if not commits_json:
        return pd.DataFrame()
    
    df = pd.DataFrame(commits_json)
    if df.empty:
        return df
    
    # Extract repository ID (commits API response doesn't include repo, so we pass it)
    if repo_id is not None:
        df["repo_id"] = repo_id
    elif "url" in df.columns:
        # Try to extract from URL if available
        df["repo_id"] = None  # Will be populated during transform_all
    
    # Extract author information
    if "author" in df.columns:
        df["author_id"] = df["author"].apply(lambda x: x.get("id") if isinstance(x, dict) and x else None)
    
    # Extract commit details
    if "commit" in df.columns:
        df["committed_at"] = df["commit"].apply(
            lambda x: x.get("author", {}).get("date") if isinstance(x, dict) else None
        )
        df["message"] = df["commit"].apply(
            lambda x: x.get("message") if isinstance(x, dict) else None
        )
    
    # Rename sha to commit_sha
    if "sha" in df.columns:
        df = df.rename(columns={"sha": "commit_sha"})
    
    # Convert timestamps
    if "committed_at" in df.columns:
        df["committed_at"] = pd.to_datetime(df["committed_at"], utc=True)
    
    # Extract stats
    if "stats" in df.columns:
        df["additions"] = df["stats"].apply(lambda x: x.get("additions", 0) if isinstance(x, dict) else 0)
        df["deletions"] = df["stats"].apply(lambda x: x.get("deletions", 0) if isinstance(x, dict) else 0)
        df["files_changed"] = df["stats"].apply(lambda x: x.get("total", 0) if isinstance(x, dict) else 0)
    
    # Select available columns
    columns = ["commit_sha", "repo_id", "author_id", "committed_at", "files_changed", "additions", "deletions"]
    available_cols = [col for col in columns if col in df.columns]
    
    return df[available_cols] if available_cols else df


def build_fact_issue(issues_json: List[dict], repo_id: Optional[int] = None) -> pd.DataFrame:
    """Transform issue data into fact table format."""
    if not issues_json:
        return pd.DataFrame()
    
    df = pd.DataFrame(issues_json)
    if df.empty:
        return df
    
    # Filter out pull requests (issues API includes PRs)
    if "pull_request" in df.columns:
        df = df[df["pull_request"].isna()]
    
    # Extract repository ID (issues API response includes repository_url)
    if repo_id is not None:
        df["repo_id"] = repo_id
    elif "repository_url" in df.columns:
        # Extract from URL if available (format: https://api.github.com/repos/org/repo)
        df["repo_id"] = None  # Will be populated during transform_all
    
    # Rename id to issue_id
    if "id" in df.columns:
        df = df.rename(columns={"id": "issue_id"})
    
    # Extract author information
    if "user" in df.columns:
        df["author_id"] = df["user"].apply(lambda x: x.get("id") if isinstance(x, dict) and x else None)
    
    # Convert timestamps
    if "created_at" in df.columns:
        df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    if "closed_at" in df.columns:
        df["closed_at"] = pd.to_datetime(df["closed_at"], utc=True)
    
    # Calculate SLA breach (example: 7 days for issues)
    if "created_at" in df.columns:
        now = pd.Timestamp.utcnow()
        # Calculate age for all issues
        df["age_days"] = (now - df["created_at"]).dt.total_seconds() / (3600 * 24)
        
        # For closed issues, calculate resolution time
        if "closed_at" in df.columns:
            df["resolution_time_hours"] = (df["closed_at"] - df["created_at"]).dt.total_seconds() / 3600
            # Closed issues breach SLA if resolution time > 7 days
            closed_breach = df["closed_at"].notna() & (df["resolution_time_hours"] > (7 * 24))
        else:
            closed_breach = pd.Series([False] * len(df))
        
        # Open issues breach SLA if age > 7 days
        if "state" in df.columns:
            open_breach = (df["state"] == "open") & (df["age_days"] > 7)
        else:
            # If no state column, check if closed_at is null for open issues
            open_breach = df.get("closed_at", pd.Series([pd.NaT] * len(df))).isna() & (df["age_days"] > 7)
        
        df["sla_breached"] = closed_breach | open_breach
    else:
        df["sla_breached"] = False
    
    # Select available columns
    columns = ["issue_id", "repo_id", "author_id", "state", "created_at", "closed_at", "sla_breached"]
    available_cols = [col for col in columns if col in df.columns]
    
    return df[available_cols] if available_cols else df


def build_fact_ghas_alert(alerts_json: List[dict], alert_type: str = "code_scanning", repo_id: Optional[int] = None) -> pd.DataFrame:
    """Transform GHAS (code scanning or Dependabot) alerts into fact table format."""
    if not alerts_json:
        return pd.DataFrame()
    
    df = pd.DataFrame(alerts_json)
    if df.empty:
        return df
    
    # Extract repository ID
    if repo_id is not None:
        df["repo_id"] = repo_id
    elif "repository" in df.columns:
        # Extract from nested repository object if available
        df["repo_id"] = df["repository"].apply(
            lambda x: x.get("id") if isinstance(x, dict) and x else None
        )
    
    # Rename number to alert_id and add type prefix
    if "number" in df.columns:
        df["alert_id"] = alert_type + "_" + df["number"].astype(str)
    elif "id" in df.columns:
        df["alert_id"] = alert_type + "_" + df["id"].astype(str)
    
    # Add alert type
    df["type"] = alert_type
    
    # Extract severity
    if "rule" in df.columns and alert_type == "code_scanning":
        df["severity"] = df["rule"].apply(
            lambda x: x.get("security_severity_level", "unknown") if isinstance(x, dict) else "unknown"
        )
    elif "security_advisory" in df.columns and alert_type == "dependabot":
        df["severity"] = df["security_advisory"].apply(
            lambda x: x.get("severity", "unknown") if isinstance(x, dict) else "unknown"
        )
    else:
        df["severity"] = "unknown"
    
    # Convert timestamps
    if "created_at" in df.columns:
        df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    if "fixed_at" in df.columns:
        df["fixed_at"] = pd.to_datetime(df["fixed_at"], utc=True)
    elif "dismissed_at" in df.columns:
        df["fixed_at"] = pd.to_datetime(df["dismissed_at"], utc=True)
    
    # Calculate SLA breach (example: 30 days for high/critical, 90 days for others)
    if "created_at" in df.columns:
        now = pd.Timestamp.utcnow()
        df["age_days"] = (now - df["created_at"]).dt.total_seconds() / (3600 * 24)
        # Vectorized SLA breach calculation for better performance
        high_critical_breach = (df["severity"].isin(["high", "critical"])) & (df["age_days"] > 30)
        medium_low_breach = (df["severity"].isin(["medium", "low"])) & (df["age_days"] > 90)
        df["sla_breached"] = (high_critical_breach | medium_low_breach) & df["age_days"].notna()
    else:
        df["sla_breached"] = False
    
    # Select available columns
    columns = ["alert_id", "type", "severity", "created_at", "fixed_at", "sla_breached"]
    available_cols = [col for col in columns if col in df.columns]
    
    return df[available_cols] if available_cols else df


def build_dim_date(start_date: str = "2020-01-01", end_date: Optional[str] = None) -> pd.DataFrame:
    """Build a date dimension table for time-based analysis."""
    if end_date is None:
        end_date = pd.Timestamp.utcnow().strftime("%Y-%m-%d")
    
    dates = pd.date_range(start=start_date, end=end_date, freq="D")
    
    df = pd.DataFrame({
        "date_id": dates.strftime("%Y%m%d").astype(int),
        "calendar_date": dates.date,
        "year": dates.year,
        "month": dates.month,
        "day": dates.day,
        "week": dates.isocalendar().week,
    })
    
    return df


def build_dim_team(teams_json: List[dict], org_id: Optional[int] = None) -> pd.DataFrame:
    """Transform team data into dimension table format."""
    if not teams_json:
        return pd.DataFrame()
    
    df = pd.DataFrame(teams_json)
    if df.empty:
        return df
    
    # Rename id to team_id
    if "id" in df.columns:
        df = df.rename(columns={"id": "team_id"})
    
    # Add org_id if provided
    if org_id is not None:
        df["org_id"] = org_id
    
    # Add SCD2 fields
    df["effective_from"] = pd.Timestamp.utcnow()
    df["effective_to"] = pd.Timestamp('2099-12-31')
    df["is_current"] = True
    
    # Select relevant columns
    columns = ["team_id", "org_id", "name", "slug", "description", "privacy", 
               "effective_from", "effective_to", "is_current"]
    available_cols = [col for col in columns if col in df.columns]
    
    return df[available_cols] if available_cols else df


def build_bridge_team_user(teams_data: List[dict], members_data: Dict[str, List[dict]], 
                            org_id: Optional[int] = None) -> pd.DataFrame:
    """Build bridge table for many-to-many team-user relationships."""
    records = []
    
    for team in teams_data:
        team_id = team.get("id")
        team_slug = team.get("slug")
        
        # Get members for this team
        team_members = members_data.get(team_slug, [])
        
        for member in team_members:
            records.append({
                "team_id": team_id,
                "user_id": member.get("id"),
                "org_id": org_id,
                "role": member.get("role", "member"),
                "added_at": pd.Timestamp.utcnow(),  # GitHub API doesn't provide this
            })
    
    if not records:
        return pd.DataFrame()
    
    return pd.DataFrame(records)


def build_fact_developer_activity_daily(commits_df: pd.DataFrame, prs_df: pd.DataFrame, 
                                       issues_df: pd.DataFrame) -> pd.DataFrame:
    """Build daily aggregated developer activity metrics.
    
    This creates a daily rollup of developer activity including:
    - Commits, PRs opened/merged, issues opened
    - Lines of code added/deleted
    - Files changed
    """
    records = []
    
    # Process commits by date and author
    if not commits_df.empty and "author_id" in commits_df.columns and "committed_at" in commits_df.columns:
        commits_df["date"] = pd.to_datetime(commits_df["committed_at"]).dt.date
        
        commit_agg = commits_df.groupby(["date", "author_id", "repo_id"]).agg({
            "commit_sha": "count",  # Number of commits
            "additions": "sum",
            "deletions": "sum",
            "files_changed": "sum",
        }).reset_index()
        
        commit_agg = commit_agg.rename(columns={"commit_sha": "commits"})
        
        for _, row in commit_agg.iterrows():
            records.append({
                "date": row["date"],
                "user_id": row["author_id"],
                "repo_id": row["repo_id"],
                "commits": int(row["commits"]),
                "lines_added": int(row["additions"]) if pd.notna(row["additions"]) else 0,
                "lines_deleted": int(row["deletions"]) if pd.notna(row["deletions"]) else 0,
                "files_changed": int(row["files_changed"]) if pd.notna(row["files_changed"]) else 0,
                "prs_opened": 0,
                "prs_merged": 0,
                "issues_opened": 0,
            })
    
    # Process PRs by date and author
    if not prs_df.empty and "author_id" in prs_df.columns and "created_at" in prs_df.columns:
        prs_df["date"] = pd.to_datetime(prs_df["created_at"]).dt.date
        
        pr_opened_agg = prs_df.groupby(["date", "author_id", "repo_id"]).size().reset_index(name="prs_opened")
        
        # Merge with existing records or create new
        for _, row in pr_opened_agg.iterrows():
            # Find existing record
            existing = next(
                (r for r in records if r["date"] == row["date"] and 
                 r["user_id"] == row["author_id"] and r["repo_id"] == row["repo_id"]), 
                None
            )
            
            if existing:
                existing["prs_opened"] = int(row["prs_opened"])
            else:
                records.append({
                    "date": row["date"],
                    "user_id": row["author_id"],
                    "repo_id": row["repo_id"],
                    "commits": 0,
                    "lines_added": 0,
                    "lines_deleted": 0,
                    "files_changed": 0,
                    "prs_opened": int(row["prs_opened"]),
                    "prs_merged": 0,
                    "issues_opened": 0,
                })
        
        # Count merged PRs
        merged_prs = prs_df[prs_df["merged_at"].notna()].copy()
        if not merged_prs.empty:
            merged_prs["merge_date"] = pd.to_datetime(merged_prs["merged_at"]).dt.date
            pr_merged_agg = merged_prs.groupby(["merge_date", "author_id", "repo_id"]).size().reset_index(name="prs_merged")
            
            for _, row in pr_merged_agg.iterrows():
                # Find existing record by merge date
                existing = next(
                    (r for r in records if r["date"] == row["merge_date"] and 
                     r["user_id"] == row["author_id"] and r["repo_id"] == row["repo_id"]), 
                    None
                )
                
                if existing:
                    existing["prs_merged"] = int(row["prs_merged"])
                else:
                    records.append({
                        "date": row["merge_date"],
                        "user_id": row["author_id"],
                        "repo_id": row["repo_id"],
                        "commits": 0,
                        "lines_added": 0,
                        "lines_deleted": 0,
                        "files_changed": 0,
                        "prs_opened": 0,
                        "prs_merged": int(row["prs_merged"]),
                        "issues_opened": 0,
                    })
    
    # Process issues by date and author
    if not issues_df.empty and "author_id" in issues_df.columns and "created_at" in issues_df.columns:
        issues_df["date"] = pd.to_datetime(issues_df["created_at"]).dt.date
        
        issue_agg = issues_df.groupby(["date", "author_id", "repo_id"]).size().reset_index(name="issues_opened")
        
        for _, row in issue_agg.iterrows():
            # Find existing record
            existing = next(
                (r for r in records if r["date"] == row["date"] and 
                 r["user_id"] == row["author_id"] and r["repo_id"] == row["repo_id"]), 
                None
            )
            
            if existing:
                existing["issues_opened"] = int(row["issues_opened"])
            else:
                records.append({
                    "date": row["date"],
                    "user_id": row["author_id"],
                    "repo_id": row["repo_id"],
                    "commits": 0,
                    "lines_added": 0,
                    "lines_deleted": 0,
                    "files_changed": 0,
                    "prs_opened": 0,
                    "prs_merged": 0,
                    "issues_opened": int(row["issues_opened"]),
                })
    
    if not records:
        return pd.DataFrame()
    
    df = pd.DataFrame(records)
    
    # Calculate net lines
    df["net_lines"] = df["lines_added"] - df["lines_deleted"]
    
    # Convert date to date_id (YYYYMMDD)
    df["date_id"] = pd.to_datetime(df["date"]).dt.strftime("%Y%m%d").astype(int)
    
    logger.info(f"Built {len(df)} developer activity daily records")
    return df


def build_fact_deployment(deployments_json: List[dict], repo_id: Optional[int] = None) -> pd.DataFrame:
    """Transform deployment data into fact table format."""
    if not deployments_json:
        return pd.DataFrame()
    
    df = pd.DataFrame(deployments_json)
    if df.empty:
        return df
    
    # Add repo_id if provided
    if repo_id is not None:
        df["repo_id"] = repo_id
    
    # Rename id to deployment_id
    if "id" in df.columns:
        df = df.rename(columns={"id": "deployment_id"})
    
    # Extract creator ID
    if "creator" in df.columns:
        df["creator_id"] = df["creator"].apply(
            lambda x: x.get("id") if isinstance(x, dict) and x else None
        )
    
    # Convert timestamps
    if "created_at" in df.columns:
        df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    if "updated_at" in df.columns:
        df["updated_at"] = pd.to_datetime(df["updated_at"], utc=True)
    
    # Select columns
    columns = ["deployment_id", "repo_id", "environment", "ref", "created_at", 
               "updated_at", "creator_id", "task"]
    available_cols = [col for col in columns if col in df.columns]
    
    return df[available_cols] if available_cols else df


def build_fact_workflow_run(runs_json: List[dict], repo_id: Optional[int] = None) -> pd.DataFrame:
    """Transform GitHub Actions workflow run data into fact table format."""
    if not runs_json:
        return pd.DataFrame()
    
    # Handle paginated response structure
    if isinstance(runs_json, dict) and "workflow_runs" in runs_json:
        runs_list = runs_json["workflow_runs"]
    else:
        runs_list = runs_json
    
    df = pd.DataFrame(runs_list)
    if df.empty:
        return df
    
    # Add repo_id if provided
    if repo_id is not None:
        df["repo_id"] = repo_id
    
    # Rename id to run_id
    if "id" in df.columns:
        df = df.rename(columns={"id": "run_id"})
    
    # Extract actor ID
    if "triggering_actor" in df.columns:
        df["triggering_actor_id"] = df["triggering_actor"].apply(
            lambda x: x.get("id") if isinstance(x, dict) and x else None
        )
    
    # Convert timestamps
    timestamp_cols = ["created_at", "updated_at", "run_started_at"]
    for col in timestamp_cols:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], utc=True)
    
    # Calculate duration if both timestamps exist
    if "run_started_at" in df.columns and "updated_at" in df.columns:
        df["duration_seconds"] = (
            pd.to_datetime(df["updated_at"]) - pd.to_datetime(df["run_started_at"])
        ).dt.total_seconds()
    
    # Select columns
    columns = ["run_id", "workflow_id", "repo_id", "name", "status", "conclusion", 
               "created_at", "run_started_at", "updated_at", "duration_seconds", 
               "triggering_actor_id"]
    available_cols = [col for col in columns if col in df.columns]
    
    return df[available_cols] if available_cols else df


def transform_all(enterprise_slug: str, output_dir: str = "curated") -> Dict[str, int]:
    """
    Transform all data for an enterprise into curated analytics-ready tables.
    
    Args:
        enterprise_slug: The enterprise slug to process
        output_dir: Directory to write curated CSV files
        
    Returns:
        Dictionary with row counts for each transformed table
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    stats = {}
    
    # Load enterprise data
    logger.info(f"Processing enterprise: {enterprise_slug}")
    enterprise_data = _load_json(f"raw/enterprise/{enterprise_slug}/enterprise.json")
    
    # Transform enterprise dimension
    dim_enterprise = build_dim_enterprise(enterprise_data)
    if not dim_enterprise.empty:
        dim_enterprise.to_csv(f"{output_dir}/dim_enterprise.csv", index=False)
        stats["dim_enterprise"] = len(dim_enterprise)
        ent_id = dim_enterprise.iloc[0]["ent_id"] if "ent_id" in dim_enterprise.columns else None
        logger.info(f"✓ Transformed {stats['dim_enterprise']} enterprise records")
    else:
        ent_id = None
        stats["dim_enterprise"] = 0
        logger.warning("No enterprise data found")
    
    # Transform organizations
    orgs_data = _load_json(f"raw/enterprise/{enterprise_slug}/orgs.json")
    dim_org = build_dim_org(orgs_data, ent_id)
    if not dim_org.empty:
        dim_org.to_csv(f"{output_dir}/dim_org.csv", index=False)
        stats["dim_org"] = len(dim_org)
        logger.info(f"✓ Transformed {stats['dim_org']} organization records")
    else:
        stats["dim_org"] = 0
    
    # Build date dimension FIRST (needed for date_id mapping in fact tables)
    dim_date = build_dim_date()
    if not dim_date.empty:
        dim_date.to_csv(f"{output_dir}/dim_date.csv", index=False)
        stats["dim_date"] = len(dim_date)
        logger.info(f"✓ Created date dimension with {stats['dim_date']} dates")
    else:
        stats["dim_date"] = 0
    
    # Transform Copilot seats
    copilot_seats_raw = _load_json(f"raw/enterprise/{enterprise_slug}/copilot_seats.json")
    # Extract seats array from API response wrapper
    if copilot_seats_raw:
        if isinstance(copilot_seats_raw, list) and copilot_seats_raw and "seats" in copilot_seats_raw[0]:
            # Wrapper format: [{"total_seats": N, "seats": [...]}]
            copilot_seats_data = copilot_seats_raw[0].get("seats", [])
        elif isinstance(copilot_seats_raw, dict) and "seats" in copilot_seats_raw:
            # Wrapper format: {"total_seats": N, "seats": [...]}
            copilot_seats_data = copilot_seats_raw.get("seats", [])
        else:
            # Direct seats array format
            copilot_seats_data = copilot_seats_raw
    else:
        copilot_seats_data = []
    dim_copilot_seat = build_dim_copilot_seat(copilot_seats_data, ent_id)
    if not dim_copilot_seat.empty:
        dim_copilot_seat.to_csv(f"{output_dir}/dim_copilot_seat.csv", index=False)
        stats["dim_copilot_seat"] = len(dim_copilot_seat)
        logger.info(f"✓ Transformed {stats['dim_copilot_seat']} Copilot seat records")
    else:
        stats["dim_copilot_seat"] = 0
    
    # Transform Copilot usage metrics (try new format files first, then legacy)
    copilot_usage_data = []
    
    # Try new enterprise usage format
    enterprise_usage = _load_json(f"raw/enterprise/{enterprise_slug}/copilot_usage_enterprise.json")
    if enterprise_usage:
        copilot_usage_data.extend(enterprise_usage)
        logger.info(f"Loaded {len(enterprise_usage)} enterprise usage records")
    
    # Try new user-level usage format
    user_usage = _load_json(f"raw/enterprise/{enterprise_slug}/copilot_usage_users.json")
    if user_usage:
        copilot_usage_data.extend(user_usage)
        logger.info(f"Loaded {len(user_usage)} user-level usage records")
    
    # Fallback to legacy format if new files don't exist
    if not copilot_usage_data:
        legacy_usage = _load_json(f"raw/enterprise/{enterprise_slug}/copilot_usage.json")
        if legacy_usage:
            copilot_usage_data = legacy_usage
            logger.info(f"Loaded {len(legacy_usage)} legacy usage records")
    
    fact_copilot_usage = build_fact_copilot_usage(copilot_usage_data, ent_id)
    if not fact_copilot_usage.empty:
        # Add date_id for proper date filtering (fact_copilot_usage has "date" column)
        if "date" in fact_copilot_usage.columns and not dim_date.empty:
            fact_copilot_usage["usage_date"] = pd.to_datetime(fact_copilot_usage["date"]).dt.date
            fact_copilot_usage = fact_copilot_usage.merge(
                dim_date[["calendar_date", "date_id"]],
                left_on="usage_date",
                right_on="calendar_date",
                how="left"
            ).drop(columns=["usage_date", "calendar_date"], errors="ignore")
        
        fact_copilot_usage.to_csv(f"{output_dir}/fact_copilot_usage.csv", index=False)
        stats["fact_copilot_usage"] = len(fact_copilot_usage)
        logger.info(f"✓ Transformed {stats['fact_copilot_usage']} Copilot usage records")
    else:
        stats["fact_copilot_usage"] = 0
    
    # Process organization-level data
    all_repos = []
    all_prs = []
    all_commits = []
    all_issues = []
    all_code_scanning = []
    all_dependabot = []
    all_teams = []
    all_team_members = {}
    all_deployments = []
    all_workflow_runs = []
    
    # Create mapping of repo full_name to repo_id for lookups
    repo_id_map = {}
    
    for org_record in orgs_data if isinstance(orgs_data, list) else []:
        org_login = org_record.get("login")
        org_id_val = org_record.get("id")
        if not org_login:
            continue
            
        logger.info(f"Processing organization: {org_login}")
        
        # Load team data
        teams_data = _load_json(f"raw/orgs/{org_login}/teams.json")
        if teams_data:
            all_teams.extend(teams_data)
            
            # Load team members for each team
            for team in teams_data:
                team_slug = team.get("slug")
                if team_slug:
                    members = _load_json(f"raw/orgs/{org_login}/teams/{team_slug}_members.json")
                    if members:
                        all_team_members[team_slug] = members
        
        # Load repository data
        repos_data = _load_json(f"raw/orgs/{org_login}/repos.json")
        if repos_data:
            all_repos.extend(repos_data)
            # Build repo_id mapping
            for repo in repos_data:
                full_name = repo.get("full_name")
                repo_id_val = repo.get("id")
                if full_name and repo_id_val:
                    repo_id_map[full_name] = repo_id_val
            
            # Process each repository
            for repo in repos_data:
                full_name = repo.get("full_name")
                repo_id_val = repo.get("id")
                if not full_name:
                    continue
                
                # Load and collect repo-level data with repo_id context
                prs_data = _load_json(f"raw/repos/{full_name}/pulls.json")
                commits_data = _load_json(f"raw/repos/{full_name}/commits.json")
                issues_data = _load_json(f"raw/repos/{full_name}/issues.json")
                cs_data = _load_json(f"raw/repos/{full_name}/code_scanning_alerts.json")
                dep_data = _load_json(f"raw/repos/{full_name}/dependabot_alerts.json")
                
                # Add repo_id metadata to each record for later processing
                if prs_data:
                    for pr in prs_data:
                        pr["_repo_id"] = repo_id_val
                        pr["_repo_full_name"] = full_name
                    all_prs.extend(prs_data)
                if commits_data:
                    for commit in commits_data:
                        commit["_repo_id"] = repo_id_val
                        commit["_repo_full_name"] = full_name
                    all_commits.extend(commits_data)
                if issues_data:
                    for issue in issues_data:
                        issue["_repo_id"] = repo_id_val
                        issue["_repo_full_name"] = full_name
                    all_issues.extend(issues_data)
                if cs_data:
                    for alert in cs_data:
                        alert["_repo_id"] = repo_id_val
                        alert["_repo_full_name"] = full_name
                    all_code_scanning.extend(cs_data)
                if dep_data:
                    for alert in dep_data:
                        alert["_repo_id"] = repo_id_val
                        alert["_repo_full_name"] = full_name
                    all_dependabot.extend(dep_data)
                
                # Load new data types
                deployments_data = _load_json(f"raw/repos/{full_name}/deployments.json")
                if deployments_data:
                    for deploy in deployments_data:
                        deploy["_repo_id"] = repo_id_val
                    all_deployments.extend(deployments_data)
                
                workflow_runs_data = _load_json(f"raw/repos/{full_name}/workflow_runs.json")
                if workflow_runs_data:
                    # Handle both list and dict with workflow_runs key
                    runs = workflow_runs_data.get("workflow_runs", workflow_runs_data) if isinstance(workflow_runs_data, dict) else workflow_runs_data
                    for run in runs if isinstance(runs, list) else []:
                        run["_repo_id"] = repo_id_val
                    if isinstance(runs, list):
                        all_workflow_runs.extend(runs)
    
    # Transform aggregated repository data
    if all_repos:
        dim_repo = build_dim_repo(all_repos)
        dim_repo.to_csv(f"{output_dir}/dim_repo.csv", index=False)
        stats["dim_repo"] = len(dim_repo)
        logger.info(f"✓ Transformed {stats['dim_repo']} repository records")
    else:
        stats["dim_repo"] = 0
    
    # Transform pull requests
    if all_prs:
        fact_pr = build_fact_pr(all_prs)
        if not fact_pr.empty:
            # Extract repo_id from metadata if not already extracted
            if "repo_id" not in fact_pr.columns or fact_pr["repo_id"].isna().all():
                fact_pr["repo_id"] = pd.Series([pr.get("_repo_id") for pr in all_prs[:len(fact_pr)]])
            
            # Add date_id for date filtering
            if "created_at" in fact_pr.columns and not dim_date.empty:
                fact_pr["created_date"] = pd.to_datetime(fact_pr["created_at"]).dt.date
                fact_pr = fact_pr.merge(
                    dim_date[["calendar_date", "date_id"]],
                    left_on="created_date",
                    right_on="calendar_date",
                    how="left"
                ).drop(columns=["created_date", "calendar_date"], errors="ignore")
            
            fact_pr.to_csv(f"{output_dir}/fact_pr.csv", index=False)
            stats["fact_pr"] = len(fact_pr)
            logger.info(f"✓ Transformed {stats['fact_pr']} pull request records")
        else:
            stats["fact_pr"] = 0
    else:
        stats["fact_pr"] = 0
    
    # Transform commits
    if all_commits:
        # Group commits by repo_id for efficient processing
        commits_by_repo = {}
        for commit in all_commits:
            repo_id = commit.get("_repo_id")
            if repo_id not in commits_by_repo:
                commits_by_repo[repo_id] = []
            commits_by_repo[repo_id].append(commit)
        
        all_fact_commits = []
        for repo_id, commits in commits_by_repo.items():
            fact_commit = build_fact_commit(commits, repo_id=repo_id)
            if not fact_commit.empty:
                all_fact_commits.append(fact_commit)
        
        if all_fact_commits:
            fact_commit = pd.concat(all_fact_commits, ignore_index=True)
            # Add date_id for date filtering
            if "committed_at" in fact_commit.columns and not dim_date.empty:
                fact_commit["committed_date"] = pd.to_datetime(fact_commit["committed_at"]).dt.date
                fact_commit = fact_commit.merge(
                    dim_date[["calendar_date", "date_id"]],
                    left_on="committed_date",
                    right_on="calendar_date",
                    how="left"
                ).drop(columns=["committed_date", "calendar_date"], errors="ignore")
            
            fact_commit.to_csv(f"{output_dir}/fact_commit.csv", index=False)
            stats["fact_commit"] = len(fact_commit)
            logger.info(f"✓ Transformed {stats['fact_commit']} commit records")
        else:
            stats["fact_commit"] = 0
    else:
        stats["fact_commit"] = 0
    
    # Transform issues
    if all_issues:
        # Group issues by repo_id
        issues_by_repo = {}
        for issue in all_issues:
            repo_id = issue.get("_repo_id")
            if repo_id not in issues_by_repo:
                issues_by_repo[repo_id] = []
            issues_by_repo[repo_id].append(issue)
        
        all_fact_issues = []
        for repo_id, issues in issues_by_repo.items():
            fact_issue = build_fact_issue(issues, repo_id=repo_id)
            if not fact_issue.empty:
                all_fact_issues.append(fact_issue)
        
        if all_fact_issues:
            fact_issue = pd.concat(all_fact_issues, ignore_index=True)
            # Add date_id for date filtering
            if "created_at" in fact_issue.columns and not dim_date.empty:
                fact_issue["created_date"] = pd.to_datetime(fact_issue["created_at"]).dt.date
                fact_issue = fact_issue.merge(
                    dim_date[["calendar_date", "date_id"]],
                    left_on="created_date",
                    right_on="calendar_date",
                    how="left"
                ).drop(columns=["created_date", "calendar_date"], errors="ignore")
            
            fact_issue.to_csv(f"{output_dir}/fact_issue.csv", index=False)
            stats["fact_issue"] = len(fact_issue)
            logger.info(f"✓ Transformed {stats['fact_issue']} issue records")
        else:
            stats["fact_issue"] = 0
    else:
        stats["fact_issue"] = 0
    
    # Transform GHAS alerts
    all_alerts = []
    if all_code_scanning:
        # Group by repo_id
        cs_by_repo = {}
        for alert in all_code_scanning:
            repo_id = alert.get("_repo_id")
            if repo_id not in cs_by_repo:
                cs_by_repo[repo_id] = []
            cs_by_repo[repo_id].append(alert)
        
        for repo_id, alerts in cs_by_repo.items():
            cs_alerts = build_fact_ghas_alert(alerts, "code_scanning", repo_id=repo_id)
            if not cs_alerts.empty:
                all_alerts.append(cs_alerts)
    
    if all_dependabot:
        # Group by repo_id
        dep_by_repo = {}
        for alert in all_dependabot:
            repo_id = alert.get("_repo_id")
            if repo_id not in dep_by_repo:
                dep_by_repo[repo_id] = []
            dep_by_repo[repo_id].append(alert)
        
        for repo_id, alerts in dep_by_repo.items():
            dep_alerts = build_fact_ghas_alert(alerts, "dependabot", repo_id=repo_id)
            if not dep_alerts.empty:
                all_alerts.append(dep_alerts)
    
    if all_alerts:
        fact_ghas_alert = pd.concat(all_alerts, ignore_index=True)
        # Add date_id for date filtering
        if "created_at" in fact_ghas_alert.columns and not dim_date.empty:
            fact_ghas_alert["created_date"] = pd.to_datetime(fact_ghas_alert["created_at"]).dt.date
            fact_ghas_alert = fact_ghas_alert.merge(
                dim_date[["calendar_date", "date_id"]],
                left_on="created_date",
                right_on="calendar_date",
                how="left"
            ).drop(columns=["created_date", "calendar_date"], errors="ignore")
        
        fact_ghas_alert.to_csv(f"{output_dir}/fact_ghas_alert.csv", index=False)
        stats["fact_ghas_alert"] = len(fact_ghas_alert)
        logger.info(f"✓ Transformed {stats['fact_ghas_alert']} GHAS alert records")
    else:
        stats["fact_ghas_alert"] = 0
    
    # Transform teams
    if all_teams:
        # Get org_id from first team's organization (assuming single org for now)
        first_org_id = orgs_data[0].get("id") if orgs_data and isinstance(orgs_data, list) else None
        dim_team = build_dim_team(all_teams, org_id=first_org_id)
        if not dim_team.empty:
            dim_team.to_csv(f"{output_dir}/dim_team.csv", index=False)
            stats["dim_team"] = len(dim_team)
            logger.info(f"✓ Transformed {stats['dim_team']} team records")
        else:
            stats["dim_team"] = 0
    else:
        stats["dim_team"] = 0
    
    # Transform team-user bridge table
    if all_teams and all_team_members:
        bridge_team_user = build_bridge_team_user(all_teams, all_team_members)
        if not bridge_team_user.empty:
            bridge_team_user.to_csv(f"{output_dir}/bridge_team_user.csv", index=False)
            stats["bridge_team_user"] = len(bridge_team_user)
            logger.info(f"✓ Transformed {stats['bridge_team_user']} team-user relationships")
        else:
            stats["bridge_team_user"] = 0
    else:
        stats["bridge_team_user"] = 0
    
    # Transform deployments
    if all_deployments:
        deploy_by_repo = {}
        for deploy in all_deployments:
            repo_id = deploy.get("_repo_id")
            if repo_id not in deploy_by_repo:
                deploy_by_repo[repo_id] = []
            deploy_by_repo[repo_id].append(deploy)
        
        all_fact_deploys = []
        for repo_id, deploys in deploy_by_repo.items():
            fact_deploy = build_fact_deployment(deploys, repo_id=repo_id)
            if not fact_deploy.empty:
                all_fact_deploys.append(fact_deploy)
        
        if all_fact_deploys:
            fact_deployment = pd.concat(all_fact_deploys, ignore_index=True)
            if "created_at" in fact_deployment.columns and not dim_date.empty:
                fact_deployment["deploy_date"] = pd.to_datetime(fact_deployment["created_at"]).dt.date
                fact_deployment = fact_deployment.merge(
                    dim_date[["calendar_date", "date_id"]],
                    left_on="deploy_date",
                    right_on="calendar_date",
                    how="left"
                ).drop(columns=["deploy_date", "calendar_date"], errors="ignore")
            
            fact_deployment.to_csv(f"{output_dir}/fact_deployment.csv", index=False)
            stats["fact_deployment"] = len(fact_deployment)
            logger.info(f"✓ Transformed {stats['fact_deployment']} deployment records")
        else:
            stats["fact_deployment"] = 0
    else:
        stats["fact_deployment"] = 0
    
    # Transform workflow runs
    if all_workflow_runs:
        runs_by_repo = {}
        for run in all_workflow_runs:
            repo_id = run.get("_repo_id")
            if repo_id not in runs_by_repo:
                runs_by_repo[repo_id] = []
            runs_by_repo[repo_id].append(run)
        
        all_fact_runs = []
        for repo_id, runs in runs_by_repo.items():
            fact_run = build_fact_workflow_run(runs, repo_id=repo_id)
            if not fact_run.empty:
                all_fact_runs.append(fact_run)
        
        if all_fact_runs:
            fact_workflow_run = pd.concat(all_fact_runs, ignore_index=True)
            if "created_at" in fact_workflow_run.columns and not dim_date.empty:
                fact_workflow_run["run_date"] = pd.to_datetime(fact_workflow_run["created_at"]).dt.date
                fact_workflow_run = fact_workflow_run.merge(
                    dim_date[["calendar_date", "date_id"]],
                    left_on="run_date",
                    right_on="calendar_date",
                    how="left"
                ).drop(columns=["run_date", "calendar_date"], errors="ignore")
            
            fact_workflow_run.to_csv(f"{output_dir}/fact_workflow_run.csv", index=False)
            stats["fact_workflow_run"] = len(fact_workflow_run)
            logger.info(f"✓ Transformed {stats['fact_workflow_run']} workflow run records")
        else:
            stats["fact_workflow_run"] = 0
    else:
        stats["fact_workflow_run"] = 0
    
    # Build developer activity daily aggregations
    logger.info("Building developer activity daily aggregations...")
    if all_commits or all_prs or all_issues:
        # Convert to DataFrames for processing
        commits_df = pd.DataFrame(all_commits) if all_commits else pd.DataFrame()
        prs_df = pd.DataFrame(all_prs) if all_prs else pd.DataFrame()
        issues_df = pd.DataFrame(all_issues) if all_issues else pd.DataFrame()
        
        # Build commit fact first to get additions/deletions
        if not commits_df.empty:
            commits_df = build_fact_commit(all_commits)
        if not prs_df.empty:
            prs_df = build_fact_pr(all_prs)
        if not issues_df.empty:
            issues_df = build_fact_issue(all_issues)
        
        fact_dev_activity = build_fact_developer_activity_daily(commits_df, prs_df, issues_df)
        if not fact_dev_activity.empty:
            fact_dev_activity.to_csv(f"{output_dir}/fact_developer_activity_daily.csv", index=False)
            stats["fact_developer_activity_daily"] = len(fact_dev_activity)
            logger.info(f"✓ Built {stats['fact_developer_activity_daily']} developer activity records")
        else:
            stats["fact_developer_activity_daily"] = 0
    else:
        stats["fact_developer_activity_daily"] = 0
    
    # Print summary
    logger.info("\n" + "=" * 60)
    logger.info("TRANSFORMATION SUMMARY")
    logger.info("=" * 60)
    for table, count in stats.items():
        logger.info(f"  {table:30s}: {count:8d} records")
    logger.info("=" * 60)
    
    return stats


def example_transform():
    """Example transformation for a single enterprise."""
    repos = _load_json("raw/orgs/example/repos.json")
    prs = _load_json("raw/repos/example/repo/pulls.json")
    dim_repo = build_dim_repo(repos)
    fact_pr = build_fact_pr(prs)
    dim_repo.to_csv("curated/dim_repo.csv", index=False)
    fact_pr.to_csv("curated/fact_pr.csv", index=False)


def main():
    """Main entry point for the transformation pipeline."""
    # Get enterprise slug from environment or command line
    if len(sys.argv) > 1:
        enterprise_slug = sys.argv[1]
    else:
        # Try to get from config
        try:
            enterprises = _load_json("config/enterprises.json")
            if isinstance(enterprises, list) and enterprises:
                enterprise_slug = enterprises[0].get("slug")
            else:
                logger.error("No enterprise configuration found")
                sys.exit(1)
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            sys.exit(1)
    
    logger.info(f"Starting transformation for enterprise: {enterprise_slug}")
    stats = transform_all(enterprise_slug)
    
    total_records = sum(stats.values())
    logger.info(f"\n✅ Transformation complete! Total records: {total_records}")


if __name__ == "__main__":
    main()

