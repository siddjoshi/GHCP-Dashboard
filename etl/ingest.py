import json
import os
import pathlib
from datetime import datetime, timedelta

import requests
from etl.common import fetch_paginated, gh_get
from etl.storage import put_raw


def load_config():
    cfg_path = os.environ.get("ENTERPRISE_CONFIG", "config/enterprises.json")
    secrets_path = os.environ.get("SECRETS", "config/secrets.example.json")
    enterprises = json.loads(pathlib.Path(cfg_path).read_text())
    secrets = json.loads(pathlib.Path(secrets_path).read_text())
    return enterprises, secrets


def fetch_copilot_metrics_report(base, slug, token, report_type="enterprise-28-day", day=None):
    """
    Fetch Copilot usage metrics using the new reports API.
    
    report_type options:
    - "enterprise-28-day" - Latest 28-day enterprise metrics
    - "enterprise-1-day" - Daily enterprise metrics (requires day param)
    - "users-28-day" - Latest 28-day user-level metrics
    - "users-1-day" - Daily user-level metrics (requires day param)
    """
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    
    if report_type in ["enterprise-1-day", "users-1-day"]:
        if not day:
            # Default to 3 days ago (data freshness is ~3 days)
            day = (datetime.utcnow() - timedelta(days=3)).strftime("%Y-%m-%d")
        url = f"{base}/enterprises/{slug}/copilot/metrics/reports/{report_type}?day={day}"
    else:
        url = f"{base}/enterprises/{slug}/copilot/metrics/reports/{report_type}/latest"
    
    resp = requests.get(url, headers=headers, timeout=30)
    
    if resp.status_code == 404:
        return None, f"Report not available (404)"
    
    resp.raise_for_status()
    report_info = resp.json()
    
    # Download the actual report data from the download links
    all_data = []
    download_links = report_info.get("download_links", [])
    
    for link in download_links:
        # Download links are pre-signed URLs, no auth needed
        data_resp = requests.get(link, timeout=60)
        data_resp.raise_for_status()
        
        # The report is in NDJSON format (newline-delimited JSON)
        for line in data_resp.text.strip().split('\n'):
            if line:
                all_data.append(json.loads(line))
    
    return all_data, report_info


def ingest_enterprise(ent_cfg, token, storage_cfg):
    slug = ent_cfg["slug"]
    base = ent_cfg.get("api_url", "https://api.github.com")
    ent_type = ent_cfg.get("type", "ghec")  # "ghec" for full, "copilot-only" for seats only
    backend = storage_cfg.get("backend", "local")
    storage_args = {
        "bucket": storage_cfg.get("s3_bucket"),
        "conn_str": storage_cfg.get("conn_str"),
        "container": storage_cfg.get("container", "github-raw"),
    }

    def put(path, obj):
        put_raw(path, obj, backend=backend, **storage_args)

    # Try to fetch enterprise info (may not be available for all token types)
    try:
        ent, _ = gh_get(f"{base}/enterprises/{slug}", token)
        put(f"raw/enterprise/{slug}/enterprise.json", ent)
    except Exception as e:
        print(f"Note: Could not fetch enterprise info for {slug} (this is OK): {e}")
        put(f"raw/enterprise/{slug}/enterprise.json", {"slug": slug, "name": slug})

    # Always fetch Copilot seats (this is the primary data we need)
    print(f"Fetching Copilot seats for {slug}...")
    seats = fetch_paginated(f"{base}/enterprises/{slug}/copilot/billing/seats", token)
    put(f"raw/enterprise/{slug}/copilot_seats.json", seats)
    print(f"  Found {len(seats)} Copilot seats")

    # Fetch Copilot usage metrics using the new reports API
    print(f"Fetching Copilot usage metrics for {slug}...")
    
    # Try 28-day enterprise metrics
    try:
        enterprise_usage, report_info = fetch_copilot_metrics_report(
            base, slug, token, "enterprise-28-day"
        )
        if enterprise_usage:
            put(f"raw/enterprise/{slug}/copilot_usage_enterprise.json", enterprise_usage)
            print(f"  Found {len(enterprise_usage)} enterprise usage records")
            if report_info:
                put(f"raw/enterprise/{slug}/copilot_usage_enterprise_meta.json", report_info)
        else:
            print(f"  Note: Enterprise usage metrics not available: {report_info}")
            put(f"raw/enterprise/{slug}/copilot_usage_enterprise.json", [])
    except Exception as e:
        print(f"  Note: Could not fetch enterprise usage metrics: {e}")
        put(f"raw/enterprise/{slug}/copilot_usage_enterprise.json", [])

    # Try 28-day user-level metrics
    try:
        user_usage, report_info = fetch_copilot_metrics_report(
            base, slug, token, "users-28-day"
        )
        if user_usage:
            put(f"raw/enterprise/{slug}/copilot_usage_users.json", user_usage)
            print(f"  Found {len(user_usage)} user-level usage records")
            if report_info:
                put(f"raw/enterprise/{slug}/copilot_usage_users_meta.json", report_info)
        else:
            print(f"  Note: User-level usage metrics not available: {report_info}")
            put(f"raw/enterprise/{slug}/copilot_usage_users.json", [])
    except Exception as e:
        print(f"  Note: Could not fetch user-level usage metrics: {e}")
        put(f"raw/enterprise/{slug}/copilot_usage_users.json", [])

    # If copilot-only mode, skip org/repo data
    if ent_type == "copilot-only":
        print(f"  Copilot-only mode: skipping org/repo data for {slug}")
        return

    # Try to fetch organizations
    try:
        orgs = fetch_paginated(f"{base}/enterprises/{slug}/organizations", token)
        put(f"raw/enterprise/{slug}/orgs.json", orgs)
    except Exception as e:
        print(f"  Note: Could not fetch organizations (this is OK): {e}")
        print(f"  Skipping org/repo ingestion for {slug}")
        put(f"raw/enterprise/{slug}/orgs.json", [])
        return

    # Try to fetch audit log
    try:
        audit = fetch_paginated(
            f"{base}/enterprises/{slug}/audit-log", token, params={"per_page": 100}
        )
        put(f"raw/enterprise/{slug}/audit_log.json", audit)
    except Exception:
        put(f"raw/enterprise/{slug}/audit_log.json", [])

    for org in orgs:
        org_login = org["login"]
        if ent_cfg.get("org_allow") and "*" not in ent_cfg["org_allow"]:
            if org_login not in ent_cfg["org_allow"]:
                continue
        if org_login in ent_cfg.get("org_deny", []):
            continue

        # Fetch organization teams
        teams = fetch_paginated(f"{base}/orgs/{org_login}/teams", token)
        put(f"raw/orgs/{org_login}/teams.json", teams)
        
        # Fetch team members for each team
        for team in teams:
            team_slug = team["slug"]
            members = fetch_paginated(
                f"{base}/orgs/{org_login}/teams/{team_slug}/members", token
            )
            put(f"raw/orgs/{org_login}/teams/{team_slug}_members.json", members)

        repos = fetch_paginated(f"{base}/orgs/{org_login}/repos", token)
        put(f"raw/orgs/{org_login}/repos.json", repos)
        for repo in repos:
            full = repo["full_name"]
            default_branch = repo.get("default_branch", "main")
            
            # Existing data
            prs = fetch_paginated(f"{base}/repos/{full}/pulls?state=all", token)
            commits = fetch_paginated(f"{base}/repos/{full}/commits", token)
            issues = fetch_paginated(f"{base}/repos/{full}/issues?state=all", token)
            cs_alerts = fetch_paginated(
                f"{base}/repos/{full}/code-scanning/alerts", token
            )
            dep_alerts = fetch_paginated(
                f"{base}/repos/{full}/dependabot/alerts", token
            )
            
            # New: Deployments
            deployments = fetch_paginated(
                f"{base}/repos/{full}/deployments", token,
                params={"per_page": 100}
            )
            put(f"raw/repos/{full}/deployments.json", deployments)
            
            # New: Workflow runs (GitHub Actions)
            workflow_runs = fetch_paginated(
                f"{base}/repos/{full}/actions/runs", token,
                params={"per_page": 100}
            )
            put(f"raw/repos/{full}/workflow_runs.json", workflow_runs)
            
            # New: Branch protection (for default branch)
            try:
                protection, _ = gh_get(
                    f"{base}/repos/{full}/branches/{default_branch}/protection", token
                )
                put(f"raw/repos/{full}/branch_protection.json", protection)
            except Exception:
                # Branch protection might not be configured
                put(f"raw/repos/{full}/branch_protection.json", {})
            
            # Store existing data
            put(f"raw/repos/{full}/pulls.json", prs)
            put(f"raw/repos/{full}/commits.json", commits)
            put(f"raw/repos/{full}/issues.json", issues)
            put(f"raw/repos/{full}/code_scanning_alerts.json", cs_alerts)
            put(f"raw/repos/{full}/dependabot_alerts.json", dep_alerts)
            
            # New: PR reviews and comments (for recent PRs to avoid rate limits)
            for pr in prs[:50]:  # Limit to most recent 50 PRs
                pr_number = pr["number"]
                try:
                    reviews = fetch_paginated(
                        f"{base}/repos/{full}/pulls/{pr_number}/reviews", token
                    )
                    comments = fetch_paginated(
                        f"{base}/repos/{full}/pulls/{pr_number}/comments", token
                    )
                    put(f"raw/repos/{full}/pulls/{pr_number}_reviews.json", reviews)
                    put(f"raw/repos/{full}/pulls/{pr_number}_comments.json", comments)
                except Exception:
                    # PR might be too old or deleted
                    pass


def main():
    enterprises, secrets = load_config()
    tokens = secrets["ent_tokens"]
    for ent in enterprises:
        token = tokens[ent["slug"]]
        ingest_enterprise(ent, token, secrets["storage"])


if __name__ == "__main__":
    main()

