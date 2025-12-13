import json
import os
import pathlib

from etl.common import fetch_paginated, gh_get
from etl.storage import put_raw


def load_config():
    cfg_path = os.environ.get("ENTERPRISE_CONFIG", "config/enterprises.json")
    secrets_path = os.environ.get("SECRETS", "config/secrets.example.json")
    enterprises = json.loads(pathlib.Path(cfg_path).read_text())
    secrets = json.loads(pathlib.Path(secrets_path).read_text())
    return enterprises, secrets


def ingest_enterprise(ent_cfg, token, storage_cfg):
    slug = ent_cfg["slug"]
    base = ent_cfg.get("api_url", "https://api.github.com")
    backend = storage_cfg.get("backend", "local")
    storage_args = {
        "bucket": storage_cfg.get("s3_bucket"),
        "conn_str": storage_cfg.get("conn_str"),
        "container": storage_cfg.get("container", "github-raw"),
    }

    def put(path, obj):
        put_raw(path, obj, backend=backend, **storage_args)

    ent, _ = gh_get(f"{base}/enterprises/{slug}", token)
    put(f"raw/enterprise/{slug}/enterprise.json", ent)

    orgs = fetch_paginated(f"{base}/enterprises/{slug}/organizations", token)
    put(f"raw/enterprise/{slug}/orgs.json", orgs)

    seats = fetch_paginated(f"{base}/enterprises/{slug}/copilot/billing/seats", token)
    usage = fetch_paginated(f"{base}/enterprises/{slug}/copilot/metrics/usage", token)
    put(f"raw/enterprise/{slug}/copilot_seats.json", seats)
    put(f"raw/enterprise/{slug}/copilot_usage.json", usage)

    audit = fetch_paginated(
        f"{base}/enterprises/{slug}/audit-log", token, params={"per_page": 100}
    )
    put(f"raw/enterprise/{slug}/audit_log.json", audit)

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

