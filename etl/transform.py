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
    
    Handles the nested structure from GitHub's Copilot usage API which includes:
    - date
    - total_active_users
    - copilot_ide_code_completions with nested editors, models, and languages
    """
    if not usage_json:
        logger.info("No Copilot usage data to transform")
        return pd.DataFrame()
    
    records = []
    
    for day_data in usage_json:
        date = day_data.get("date")
        
        # Navigate through the nested structure
        code_completions = day_data.get("copilot_ide_code_completions", {})
        editors = code_completions.get("editors", [])
        
        for editor in editors:
            editor_name = editor.get("name")
            models = editor.get("models", [])
            
            for model in models:
                languages = model.get("languages", [])
                
                for lang in languages:
                    record = {
                        "date": date,
                        "ent_id": ent_id,
                        "org_id": None,  # Will be populated if available
                        "repo_id": None,  # Will be populated if available
                        "user_id": None,  # Aggregated data doesn't have individual users
                        "editor": editor_name,
                        "language": lang.get("name"),
                        "suggestions_offered": lang.get("total_code_suggestions", 0),
                        "suggestions_accepted": lang.get("total_code_acceptances", 0),
                        "lines_suggested": lang.get("total_code_lines_suggested", 0),
                        "lines_accepted": lang.get("total_code_lines_accepted", 0),
                        "total_engaged_users": lang.get("total_engaged_users", 0),
                    }
                    records.append(record)
    
    if not records:
        logger.info("No Copilot usage records extracted from data")
        return pd.DataFrame()
    
    df = pd.DataFrame(records)
    
    # Convert date to datetime
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], utc=True)
    
    # Calculate rejection rate
    df["suggestions_rejected"] = df["suggestions_offered"] - df["suggestions_accepted"]
    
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
    
    # Transform Copilot seats
    copilot_seats_data = _load_json(f"raw/enterprise/{enterprise_slug}/copilot_seats.json")
    dim_copilot_seat = build_dim_copilot_seat(copilot_seats_data, ent_id)
    if not dim_copilot_seat.empty:
        dim_copilot_seat.to_csv(f"{output_dir}/dim_copilot_seat.csv", index=False)
        stats["dim_copilot_seat"] = len(dim_copilot_seat)
        logger.info(f"✓ Transformed {stats['dim_copilot_seat']} Copilot seat records")
    else:
        stats["dim_copilot_seat"] = 0
    
    # Transform Copilot usage metrics
    copilot_usage_data = _load_json(f"raw/enterprise/{enterprise_slug}/copilot_usage.json")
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
    
    # Build date dimension first (needed for date_id mapping)
    dim_date = build_dim_date()
    if not dim_date.empty:
        dim_date.to_csv(f"{output_dir}/dim_date.csv", index=False)
        stats["dim_date"] = len(dim_date)
        logger.info(f"✓ Created date dimension with {stats['dim_date']} dates")
    
    # Process organization-level data
    all_repos = []
    all_prs = []
    all_commits = []
    all_issues = []
    all_code_scanning = []
    all_dependabot = []
    
    # Create mapping of repo full_name to repo_id for lookups
    repo_id_map = {}
    
    for org_record in orgs_data if isinstance(orgs_data, list) else []:
        org_login = org_record.get("login")
        if not org_login:
            continue
            
        logger.info(f"Processing organization: {org_login}")
        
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

