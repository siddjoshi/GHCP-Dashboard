"""Tests for Copilot-related transformation functions."""
import pandas as pd
import pytest

from etl.transform import (
    build_dim_enterprise,
    build_dim_org,
    build_dim_user,
    build_dim_copilot_seat,
    build_fact_copilot_usage,
    build_fact_commit,
    build_fact_issue,
    build_fact_ghas_alert,
    build_dim_date,
)


class TestBuildDimEnterprise:
    """Test cases for build_dim_enterprise function."""

    def test_single_enterprise(self):
        """Test transformation of a single enterprise record."""
        enterprise_data = {
            "id": 12345,
            "slug": "test-ent",
            "name": "Test Enterprise",
            "plan": "enterprise",
            "created_at": "2020-01-01T00:00:00Z"
        }
        
        result = build_dim_enterprise(enterprise_data)
        
        assert len(result) == 1
        assert result.iloc[0]["ent_id"] == 12345
        assert result.iloc[0]["slug"] == "test-ent"
        assert result.iloc[0]["name"] == "Test Enterprise"

    def test_empty_enterprise(self):
        """Test handling of empty enterprise data."""
        result = build_dim_enterprise({})
        
        assert result.empty
        assert list(result.columns) == ["ent_id", "slug", "name", "plan", "created_at"]


class TestBuildDimOrg:
    """Test cases for build_dim_org function."""

    def test_basic_transformation(self):
        """Test transformation of organization data."""
        orgs_data = [
            {"id": 1001, "login": "org1", "name": "Organization 1"},
            {"id": 1002, "login": "org2", "name": "Organization 2"}
        ]
        
        result = build_dim_org(orgs_data, ent_id=12345)
        
        assert len(result) == 2
        assert result.iloc[0]["org_id"] == 1001
        assert result.iloc[0]["ent_id"] == 12345
        assert result.iloc[0]["login"] == "org1"
        assert result.iloc[0]["is_current"] == True

    def test_empty_orgs_list(self):
        """Test handling of empty organizations list."""
        result = build_dim_org([])
        
        assert result.empty

    def test_default_boolean_flags(self):
        """Test that boolean flags have default values."""
        orgs_data = [{"id": 1001, "login": "org1"}]
        
        result = build_dim_org(orgs_data)
        
        assert result.iloc[0]["copilot_enabled"] == False
        assert result.iloc[0]["ghas_enabled"] == False


class TestBuildDimUser:
    """Test cases for build_dim_user function."""

    def test_basic_transformation(self):
        """Test transformation of user data."""
        users_data = [
            {"id": 4001, "login": "user1", "type": "User", "created_at": "2020-01-01T00:00:00Z"},
            {"id": 4002, "login": "user2", "type": "Bot", "created_at": "2020-02-01T00:00:00Z"}
        ]
        
        result = build_dim_user(users_data)
        
        assert len(result) == 2
        assert result.iloc[0]["user_id"] == 4001
        assert result.iloc[0]["login"] == "user1"
        assert result.iloc[0]["user_type"] == "User"

    def test_empty_users_list(self):
        """Test handling of empty users list."""
        result = build_dim_user([])
        
        assert result.empty


class TestBuildDimCopilotSeat:
    """Test cases for build_dim_copilot_seat function."""

    def test_seats_with_assignee(self):
        """Test transformation of Copilot seats with assignee field."""
        seats_data = [
            {
                "assignee": {"id": 4001, "login": "developer1"},
                "last_activity_at": "2023-12-01T10:00:00Z"
            },
            {
                "assignee": {"id": 4002, "login": "developer2"},
                "last_activity_at": "2023-11-15T15:30:00Z"
            }
        ]
        
        result = build_dim_copilot_seat(seats_data, ent_id=12345, org_id=1001)
        
        assert len(result) == 2
        assert result.iloc[0]["user_id"] == 4001
        assert result.iloc[0]["ent_id"] == 12345
        assert result.iloc[0]["org_id"] == 1001
        assert result.iloc[0]["is_current"] == True

    def test_seats_with_user_field(self):
        """Test transformation when user field is present instead of assignee."""
        seats_data = [
            {
                "user": {"id": 4001, "login": "developer1"},
                "last_activity_at": "2023-12-01T10:00:00Z"
            }
        ]
        
        result = build_dim_copilot_seat(seats_data, ent_id=12345)
        
        assert len(result) == 1
        assert result.iloc[0]["user_id"] == 4001

    def test_empty_seats_list(self):
        """Test handling of empty seats list."""
        result = build_dim_copilot_seat([])
        
        assert result.empty


class TestBuildFactCopilotUsage:
    """Test cases for build_fact_copilot_usage function."""

    def test_nested_usage_data(self):
        """Test transformation of nested Copilot usage data from GitHub API."""
        usage_data = [
            {
                "date": "2024-06-24",
                "total_active_users": 24,
                "copilot_ide_code_completions": {
                    "total_engaged_users": 20,
                    "editors": [
                        {
                            "name": "vscode",
                            "total_engaged_users": 13,
                            "models": [
                                {
                                    "name": "default",
                                    "languages": [
                                        {
                                            "name": "python",
                                            "total_engaged_users": 6,
                                            "total_code_suggestions": 249,
                                            "total_code_acceptances": 123,
                                            "total_code_lines_suggested": 225,
                                            "total_code_lines_accepted": 135
                                        }
                                    ]
                                }
                            ]
                        }
                    ]
                }
            }
        ]
        
        result = build_fact_copilot_usage(usage_data, ent_id=12345)
        
        assert len(result) == 1
        assert result.iloc[0]["editor"] == "vscode"
        assert result.iloc[0]["language"] == "python"
        assert result.iloc[0]["suggestions_offered"] == 249
        assert result.iloc[0]["suggestions_accepted"] == 123
        assert result.iloc[0]["lines_suggested"] == 225
        assert result.iloc[0]["lines_accepted"] == 135
        assert result.iloc[0]["ent_id"] == 12345

    def test_multiple_editors_and_languages(self):
        """Test transformation with multiple editors and languages."""
        usage_data = [
            {
                "date": "2024-06-24",
                "copilot_ide_code_completions": {
                    "editors": [
                        {
                            "name": "vscode",
                            "models": [
                                {
                                    "languages": [
                                        {"name": "python", "total_code_suggestions": 100, "total_code_acceptances": 50,
                                         "total_code_lines_suggested": 120, "total_code_lines_accepted": 60},
                                        {"name": "javascript", "total_code_suggestions": 200, "total_code_acceptances": 100,
                                         "total_code_lines_suggested": 220, "total_code_lines_accepted": 110}
                                    ]
                                }
                            ]
                        },
                        {
                            "name": "neovim",
                            "models": [
                                {
                                    "languages": [
                                        {"name": "go", "total_code_suggestions": 150, "total_code_acceptances": 75,
                                         "total_code_lines_suggested": 180, "total_code_lines_accepted": 90}
                                    ]
                                }
                            ]
                        }
                    ]
                }
            }
        ]
        
        result = build_fact_copilot_usage(usage_data, ent_id=12345)
        
        assert len(result) == 3  # 2 languages in vscode + 1 in neovim
        assert set(result["editor"].unique()) == {"vscode", "neovim"}
        assert set(result["language"].unique()) == {"python", "javascript", "go"}

    def test_empty_usage_data(self):
        """Test handling of empty usage data."""
        result = build_fact_copilot_usage([])
        
        assert result.empty

    def test_rejection_calculation(self):
        """Test that rejection rate is calculated correctly."""
        usage_data = [
            {
                "date": "2024-06-24",
                "copilot_ide_code_completions": {
                    "editors": [
                        {
                            "name": "vscode",
                            "models": [
                                {
                                    "languages": [
                                        {"name": "python", "total_code_suggestions": 100, "total_code_acceptances": 60,
                                         "total_code_lines_suggested": 100, "total_code_lines_accepted": 60}
                                    ]
                                }
                            ]
                        }
                    ]
                }
            }
        ]
        
        result = build_fact_copilot_usage(usage_data, ent_id=12345)
        
        assert result.iloc[0]["suggestions_rejected"] == 40  # 100 - 60


class TestBuildFactCommit:
    """Test cases for build_fact_commit function."""

    def test_basic_transformation(self):
        """Test transformation of commit data."""
        commits_data = [
            {
                "sha": "abc123",
                "author": {"id": 4001, "login": "user1"},
                "commit": {
                    "author": {"date": "2024-01-01T10:00:00Z"},
                    "message": "Initial commit"
                },
                "stats": {"additions": 100, "deletions": 10, "total": 5}
            }
        ]
        
        result = build_fact_commit(commits_data)
        
        assert len(result) == 1
        assert result.iloc[0]["commit_sha"] == "abc123"
        assert result.iloc[0]["author_id"] == 4001
        assert result.iloc[0]["additions"] == 100
        assert result.iloc[0]["deletions"] == 10

    def test_empty_commits_list(self):
        """Test handling of empty commits list."""
        result = build_fact_commit([])
        
        assert result.empty


class TestBuildFactIssue:
    """Test cases for build_fact_issue function."""

    def test_basic_transformation(self):
        """Test transformation of issue data."""
        issues_data = [
            {
                "id": 5001,
                "state": "open",
                "user": {"id": 4001, "login": "user1"},
                "created_at": "2024-01-01T10:00:00Z",
                "closed_at": None
            }
        ]
        
        result = build_fact_issue(issues_data)
        
        assert len(result) == 1
        assert result.iloc[0]["issue_id"] == 5001
        assert result.iloc[0]["author_id"] == 4001
        assert result.iloc[0]["state"] == "open"

    def test_filters_out_pull_requests(self):
        """Test that pull requests are filtered out from issues."""
        issues_data = [
            {
                "id": 5001,
                "state": "open",
                "user": {"id": 4001},
                "created_at": "2024-01-01T10:00:00Z"
            },
            {
                "id": 5002,
                "state": "closed",
                "user": {"id": 4002},
                "created_at": "2024-01-02T10:00:00Z",
                "pull_request": {"url": "https://api.github.com/repos/test/test/pulls/1"}
            }
        ]
        
        result = build_fact_issue(issues_data)
        
        assert len(result) == 1  # Only the issue, not the PR
        assert result.iloc[0]["issue_id"] == 5001

    def test_sla_breach_calculation(self):
        """Test that SLA breach is calculated correctly."""
        issues_data = [
            {
                "id": 5001,
                "state": "closed",
                "user": {"id": 4001},
                "created_at": "2024-01-01T00:00:00Z",
                "closed_at": "2024-01-09T00:00:00Z"  # 8 days later, breaches 7-day SLA
            }
        ]
        
        result = build_fact_issue(issues_data)
        
        assert result.iloc[0]["sla_breached"] == True


class TestBuildFactGhasAlert:
    """Test cases for build_fact_ghas_alert function."""

    def test_code_scanning_alerts(self):
        """Test transformation of code scanning alerts."""
        alerts_data = [
            {
                "number": 1,
                "state": "open",
                "rule": {"security_severity_level": "high"},
                "created_at": "2024-01-01T10:00:00Z"
            }
        ]
        
        result = build_fact_ghas_alert(alerts_data, "code_scanning")
        
        assert len(result) == 1
        assert result.iloc[0]["alert_id"] == "code_scanning_1"
        assert result.iloc[0]["type"] == "code_scanning"
        assert result.iloc[0]["severity"] == "high"

    def test_dependabot_alerts(self):
        """Test transformation of Dependabot alerts."""
        alerts_data = [
            {
                "number": 2,
                "state": "open",
                "security_advisory": {"severity": "critical"},
                "created_at": "2024-01-01T10:00:00Z"
            }
        ]
        
        result = build_fact_ghas_alert(alerts_data, "dependabot")
        
        assert len(result) == 1
        assert result.iloc[0]["alert_id"] == "dependabot_2"
        assert result.iloc[0]["type"] == "dependabot"
        assert result.iloc[0]["severity"] == "critical"

    def test_empty_alerts_list(self):
        """Test handling of empty alerts list."""
        result = build_fact_ghas_alert([])
        
        assert result.empty


class TestBuildDimDate:
    """Test cases for build_dim_date function."""

    def test_date_range_creation(self):
        """Test creation of date dimension."""
        result = build_dim_date("2024-01-01", "2024-01-31")
        
        assert len(result) == 31  # January has 31 days
        assert result.iloc[0]["date_id"] == 20240101
        assert result.iloc[0]["year"] == 2024
        assert result.iloc[0]["month"] == 1
        assert result.iloc[0]["day"] == 1

    def test_includes_all_date_parts(self):
        """Test that all date parts are included."""
        result = build_dim_date("2024-01-01", "2024-01-02")
        
        expected_columns = ["date_id", "calendar_date", "year", "month", "day", "week"]
        assert list(result.columns) == expected_columns
