import json
import pathlib
from typing import List

import pandas as pd


def _load_json(path: str):
    return json.loads(pathlib.Path(path).read_text())


def build_dim_repo(repos_json: List[dict]):
    df = pd.DataFrame(repos_json)
    if df.empty:
        return pd.DataFrame(columns=[
            "id",
            "name",
            "full_name",
            "visibility",
            "default_branch",
            "allow_security_and_analysis",
            "effective_from",
            "effective_to",
            "is_current",
        ])
    df["effective_from"] = pd.Timestamp.utcnow()
    df["effective_to"] = pd.Timestamp.max
    df["is_current"] = True
    cols = [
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
    return df[cols]


def build_fact_pr(prs_json: List[dict]):
    df = pd.DataFrame(prs_json)
    if df.empty:
        return df
    df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    df["merged_at"] = pd.to_datetime(df["merged_at"], utc=True)
    df["closed_at"] = pd.to_datetime(df["closed_at"], utc=True)
    df["lead_time_hours"] = (df["merged_at"] - df["created_at"]).dt.total_seconds() / 3600
    return df[
        [
            "id",
            "number",
            "state",
            "user",
            "created_at",
            "merged_at",
            "closed_at",
            "lead_time_hours",
        ]
    ]


def example_transform():
    repos = _load_json("raw/orgs/example/repos.json")
    prs = _load_json("raw/repos/example/repo/pulls.json")
    dim_repo = build_dim_repo(repos)
    fact_pr = build_fact_pr(prs)
    dim_repo.to_csv("curated/dim_repo.csv", index=False)
    fact_pr.to_csv("curated/fact_pr.csv", index=False)


if __name__ == "__main__":
    example_transform()

