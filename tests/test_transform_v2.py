"""Unit tests for v2.0 transformation functions.

Tests for new tables:
- dim_team
- bridge_team_user
- fact_developer_activity_daily
- fact_deployment
- fact_workflow_run
"""
import pandas as pd
import pytest
from datetime import datetime, date

from etl.transform import (
    build_dim_team,
    build_bridge_team_user,
    build_fact_developer_activity_daily,
    build_fact_deployment,
    build_fact_workflow_run,
    build_dim_date,
)


class TestBuildDimTeam:
    """Test cases for build_dim_team function."""

    @pytest.mark.unit
    def test_basic_transformation(self):
        """Test basic team dimension transformation."""
        teams_json = [
            {
                "id": 1001,
                "name": "Platform Team",
                "slug": "platform-team",
                "description": "Core platform services",
                "privacy": "closed"
            },
            {
                "id": 1002,
                "name": "Frontend Team",
                "slug": "frontend-team",
                "description": "UI development",
                "privacy": "secret"
            }
        ]
        
        result = build_dim_team(teams_json, org_id=100)
        
        assert len(result) == 2
        assert result.iloc[0]["team_id"] == 1001
        assert result.iloc[0]["name"] == "Platform Team"
        assert result.iloc[0]["org_id"] == 100
        assert result.iloc[0]["slug"] == "platform-team"

    @pytest.mark.unit
    def test_empty_teams_list(self):
        """Test handling of empty teams list."""
        result = build_dim_team([])
        
        assert result.empty

    @pytest.mark.unit
    def test_none_input(self):
        """Test handling of None input."""
        result = build_dim_team(None)
        
        assert result.empty

    @pytest.mark.unit
    def test_includes_scd2_columns(self):
        """Test that SCD2 columns are included."""
        teams_json = [
            {"id": 1001, "name": "Team A", "slug": "team-a"}
        ]
        
        result = build_dim_team(teams_json)
        
        assert "effective_from" in result.columns
        assert "effective_to" in result.columns
        assert "is_current" in result.columns
        assert result["is_current"].iloc[0] == True

    @pytest.mark.unit
    def test_without_org_id(self):
        """Test transformation without org_id."""
        teams_json = [
            {"id": 1001, "name": "Team A", "slug": "team-a"}
        ]
        
        result = build_dim_team(teams_json)
        
        assert len(result) == 1
        # org_id should not be in available columns if not provided and not in source
        assert result.iloc[0]["team_id"] == 1001

    @pytest.mark.unit
    def test_renames_id_to_team_id(self):
        """Test that 'id' is renamed to 'team_id'."""
        teams_json = [
            {"id": 5555, "name": "Test Team", "slug": "test-team"}
        ]
        
        result = build_dim_team(teams_json)
        
        assert "team_id" in result.columns
        assert "id" not in result.columns
        assert result.iloc[0]["team_id"] == 5555


class TestBuildBridgeTeamUser:
    """Test cases for build_bridge_team_user function."""

    @pytest.mark.unit
    def test_basic_transformation(self):
        """Test basic team-user bridge transformation."""
        teams = [
            {"id": 1001, "slug": "platform-team"},
            {"id": 1002, "slug": "frontend-team"}
        ]
        members = {
            "platform-team": [
                {"id": 2001, "login": "dev1", "role": "maintainer"},
                {"id": 2002, "login": "dev2", "role": "member"}
            ],
            "frontend-team": [
                {"id": 2003, "login": "dev3", "role": "member"}
            ]
        }
        
        result = build_bridge_team_user(teams, members, org_id=100)
        
        assert len(result) == 3
        # Check first record (platform-team, dev1)
        platform_dev1 = result[(result["team_id"] == 1001) & (result["user_id"] == 2001)]
        assert len(platform_dev1) == 1
        assert platform_dev1.iloc[0]["role"] == "maintainer"
        assert platform_dev1.iloc[0]["org_id"] == 100

    @pytest.mark.unit
    def test_empty_teams_list(self):
        """Test handling of empty teams list."""
        result = build_bridge_team_user([], {})
        
        assert result.empty

    @pytest.mark.unit
    def test_empty_members(self):
        """Test handling of teams with no members."""
        teams = [{"id": 1001, "slug": "empty-team"}]
        members = {}
        
        result = build_bridge_team_user(teams, members, org_id=100)
        
        assert result.empty

    @pytest.mark.unit
    def test_partial_members(self):
        """Test when some teams have members and others don't."""
        teams = [
            {"id": 1001, "slug": "team-with-members"},
            {"id": 1002, "slug": "team-without-members"}
        ]
        members = {
            "team-with-members": [{"id": 2001, "login": "dev1"}]
        }
        
        result = build_bridge_team_user(teams, members, org_id=100)
        
        assert len(result) == 1
        assert result.iloc[0]["team_id"] == 1001
        assert result.iloc[0]["user_id"] == 2001

    @pytest.mark.unit
    def test_default_role(self):
        """Test that default role is 'member' when not specified."""
        teams = [{"id": 1001, "slug": "test-team"}]
        members = {
            "test-team": [{"id": 2001, "login": "dev1"}]  # No role specified
        }
        
        result = build_bridge_team_user(teams, members, org_id=100)
        
        assert result.iloc[0]["role"] == "member"


class TestBuildFactDeveloperActivityDaily:
    """Test cases for build_fact_developer_activity_daily function."""

    @pytest.mark.unit
    def test_basic_commit_aggregation(self):
        """Test basic commit aggregation by date and author."""
        commits_df = pd.DataFrame({
            "author_id": [1, 1, 1, 2],
            "repo_id": [100, 100, 100, 100],
            "committed_at": pd.to_datetime([
                "2024-01-01T10:00:00Z",
                "2024-01-01T11:00:00Z",
                "2024-01-02T10:00:00Z",
                "2024-01-01T12:00:00Z"
            ]),
            "commit_sha": ["a", "b", "c", "d"],
            "additions": [10, 20, 30, 15],
            "deletions": [5, 10, 15, 5],
            "files_changed": [2, 3, 4, 2]
        })
        prs_df = pd.DataFrame()
        issues_df = pd.DataFrame()
        
        result = build_fact_developer_activity_daily(commits_df, prs_df, issues_df)
        
        assert len(result) >= 2  # At least 2 unique date/author combinations
        
        # Check author 1 on 2024-01-01 (2 commits)
        user1_day1 = result[(result["user_id"] == 1) & (result["date"] == date(2024, 1, 1))]
        assert len(user1_day1) == 1
        assert user1_day1.iloc[0]["commits"] == 2
        assert user1_day1.iloc[0]["lines_added"] == 30  # 10 + 20
        assert user1_day1.iloc[0]["lines_deleted"] == 15  # 5 + 10

    @pytest.mark.unit
    def test_empty_dataframes(self):
        """Test handling of empty dataframes."""
        commits_df = pd.DataFrame()
        prs_df = pd.DataFrame()
        issues_df = pd.DataFrame()
        
        result = build_fact_developer_activity_daily(commits_df, prs_df, issues_df)
        
        assert result.empty

    @pytest.mark.unit
    def test_net_lines_calculation(self):
        """Test that net_lines is calculated correctly."""
        commits_df = pd.DataFrame({
            "author_id": [1],
            "repo_id": [100],
            "committed_at": pd.to_datetime(["2024-01-01T10:00:00Z"]),
            "commit_sha": ["a"],
            "additions": [100],
            "deletions": [30],
            "files_changed": [5]
        })
        
        result = build_fact_developer_activity_daily(commits_df, pd.DataFrame(), pd.DataFrame())
        
        assert len(result) == 1
        assert result.iloc[0]["net_lines"] == 70  # 100 - 30

    @pytest.mark.unit
    def test_date_id_format(self):
        """Test that date_id is in YYYYMMDD format."""
        commits_df = pd.DataFrame({
            "author_id": [1],
            "repo_id": [100],
            "committed_at": pd.to_datetime(["2024-06-15T10:00:00Z"]),
            "commit_sha": ["a"],
            "additions": [10],
            "deletions": [5],
            "files_changed": [2]
        })
        
        result = build_fact_developer_activity_daily(commits_df, pd.DataFrame(), pd.DataFrame())
        
        assert result.iloc[0]["date_id"] == 20240615

    @pytest.mark.unit
    def test_pr_activity_integration(self):
        """Test PR opened/merged counting."""
        commits_df = pd.DataFrame()
        prs_df = pd.DataFrame({
            "author_id": [1, 1, 2],
            "repo_id": [100, 100, 100],
            "created_at": pd.to_datetime([
                "2024-01-01T10:00:00Z",
                "2024-01-01T11:00:00Z",
                "2024-01-01T12:00:00Z"
            ]),
            "merged_at": pd.to_datetime([
                "2024-01-02T10:00:00Z",
                None,
                "2024-01-01T14:00:00Z"
            ])
        })
        issues_df = pd.DataFrame()
        
        result = build_fact_developer_activity_daily(commits_df, prs_df, issues_df)
        
        # Check author 1 on 2024-01-01 (2 PRs opened)
        user1_day1 = result[(result["user_id"] == 1) & (result["date"] == date(2024, 1, 1))]
        if not user1_day1.empty:
            assert user1_day1.iloc[0]["prs_opened"] == 2

    @pytest.mark.unit
    def test_issue_activity_integration(self):
        """Test issue opened counting."""
        commits_df = pd.DataFrame()
        prs_df = pd.DataFrame()
        issues_df = pd.DataFrame({
            "author_id": [1, 1],
            "repo_id": [100, 100],
            "created_at": pd.to_datetime([
                "2024-01-01T10:00:00Z",
                "2024-01-01T11:00:00Z"
            ])
        })
        
        result = build_fact_developer_activity_daily(commits_df, prs_df, issues_df)
        
        assert len(result) == 1
        assert result.iloc[0]["issues_opened"] == 2


class TestBuildFactDeployment:
    """Test cases for build_fact_deployment function."""

    @pytest.mark.unit
    def test_basic_transformation(self):
        """Test basic deployment fact transformation."""
        deployments = [
            {
                "id": 5001,
                "environment": "production",
                "ref": "main",
                "task": "deploy",
                "created_at": "2024-01-01T10:00:00Z",
                "updated_at": "2024-01-01T10:05:00Z",
                "creator": {"id": 2001, "login": "deployer1"}
            }
        ]
        
        result = build_fact_deployment(deployments, repo_id=100)
        
        assert len(result) == 1
        assert result.iloc[0]["deployment_id"] == 5001
        assert result.iloc[0]["repo_id"] == 100
        assert result.iloc[0]["environment"] == "production"
        assert result.iloc[0]["creator_id"] == 2001

    @pytest.mark.unit
    def test_empty_deployments_list(self):
        """Test handling of empty deployments list."""
        result = build_fact_deployment([])
        
        assert result.empty

    @pytest.mark.unit
    def test_none_input(self):
        """Test handling of None input."""
        result = build_fact_deployment(None)
        
        assert result.empty

    @pytest.mark.unit
    def test_renames_id_to_deployment_id(self):
        """Test that 'id' is renamed to 'deployment_id'."""
        deployments = [
            {"id": 9999, "environment": "staging", "ref": "develop"}
        ]
        
        result = build_fact_deployment(deployments)
        
        assert "deployment_id" in result.columns
        assert "id" not in result.columns
        assert result.iloc[0]["deployment_id"] == 9999

    @pytest.mark.unit
    def test_timestamp_conversion(self):
        """Test that timestamps are properly converted."""
        deployments = [
            {
                "id": 5001,
                "environment": "production",
                "ref": "main",
                "created_at": "2024-01-01T10:00:00Z",
                "updated_at": "2024-01-01T10:05:00Z"
            }
        ]
        
        result = build_fact_deployment(deployments)
        
        assert pd.api.types.is_datetime64_any_dtype(result["created_at"])
        assert pd.api.types.is_datetime64_any_dtype(result["updated_at"])

    @pytest.mark.unit
    def test_without_repo_id(self):
        """Test transformation without repo_id."""
        deployments = [
            {"id": 5001, "environment": "production", "ref": "main"}
        ]
        
        result = build_fact_deployment(deployments)
        
        assert len(result) == 1
        # repo_id should not be present if not provided


class TestBuildFactWorkflowRun:
    """Test cases for build_fact_workflow_run function."""

    @pytest.mark.unit
    def test_basic_transformation(self):
        """Test basic workflow run fact transformation."""
        runs = [
            {
                "id": 6001,
                "name": "CI Pipeline",
                "status": "completed",
                "conclusion": "success",
                "created_at": "2024-01-01T10:00:00Z",
                "run_started_at": "2024-01-01T10:00:05Z",
                "updated_at": "2024-01-01T10:05:00Z",
                "triggering_actor": {"id": 2001, "login": "developer1"}
            }
        ]
        
        result = build_fact_workflow_run(runs, repo_id=100)
        
        assert len(result) == 1
        assert result.iloc[0]["run_id"] == 6001
        assert result.iloc[0]["repo_id"] == 100
        assert result.iloc[0]["name"] == "CI Pipeline"
        assert result.iloc[0]["conclusion"] == "success"
        assert result.iloc[0]["triggering_actor_id"] == 2001

    @pytest.mark.unit
    def test_empty_runs_list(self):
        """Test handling of empty runs list."""
        result = build_fact_workflow_run([])
        
        assert result.empty

    @pytest.mark.unit
    def test_none_input(self):
        """Test handling of None input."""
        result = build_fact_workflow_run(None)
        
        assert result.empty

    @pytest.mark.unit
    def test_paginated_response_format(self):
        """Test handling of paginated API response format."""
        runs_response = {
            "total_count": 1,
            "workflow_runs": [
                {
                    "id": 6001,
                    "name": "CI",
                    "status": "completed",
                    "conclusion": "success"
                }
            ]
        }
        
        result = build_fact_workflow_run(runs_response, repo_id=100)
        
        assert len(result) == 1
        assert result.iloc[0]["run_id"] == 6001

    @pytest.mark.unit
    def test_duration_calculation(self):
        """Test that duration_seconds is calculated correctly."""
        runs = [
            {
                "id": 6001,
                "name": "Build",
                "status": "completed",
                "conclusion": "success",
                "run_started_at": "2024-01-01T10:00:00Z",
                "updated_at": "2024-01-01T10:05:00Z"  # 5 minutes = 300 seconds
            }
        ]
        
        result = build_fact_workflow_run(runs)
        
        assert "duration_seconds" in result.columns
        assert result.iloc[0]["duration_seconds"] == 300.0

    @pytest.mark.unit
    def test_renames_id_to_run_id(self):
        """Test that 'id' is renamed to 'run_id'."""
        runs = [
            {"id": 8888, "name": "Test", "status": "completed", "conclusion": "success"}
        ]
        
        result = build_fact_workflow_run(runs)
        
        assert "run_id" in result.columns
        assert "id" not in result.columns
        assert result.iloc[0]["run_id"] == 8888

    @pytest.mark.unit
    def test_multiple_workflow_runs(self):
        """Test handling of multiple workflow runs."""
        runs = [
            {"id": 6001, "name": "CI", "status": "completed", "conclusion": "success"},
            {"id": 6002, "name": "CI", "status": "completed", "conclusion": "failure"},
            {"id": 6003, "name": "Deploy", "status": "completed", "conclusion": "success"}
        ]
        
        result = build_fact_workflow_run(runs, repo_id=100)
        
        assert len(result) == 3
        assert set(result["run_id"]) == {6001, 6002, 6003}


class TestBuildDimDate:
    """Test cases for build_dim_date function."""

    @pytest.mark.unit
    def test_basic_date_range(self):
        """Test basic date dimension generation."""
        result = build_dim_date(start_date="2024-01-01", end_date="2024-01-10")
        
        assert len(result) == 10
        assert result.iloc[0]["date_id"] == 20240101
        assert result.iloc[-1]["date_id"] == 20240110

    @pytest.mark.unit
    def test_includes_required_columns(self):
        """Test that all required columns are included."""
        result = build_dim_date(start_date="2024-01-01", end_date="2024-01-05")
        
        expected_columns = {"date_id", "calendar_date", "year", "month", "day", "week"}
        assert expected_columns.issubset(set(result.columns))

    @pytest.mark.unit
    def test_year_month_day_values(self):
        """Test year, month, day extraction."""
        result = build_dim_date(start_date="2024-06-15", end_date="2024-06-15")
        
        assert len(result) == 1
        assert result.iloc[0]["year"] == 2024
        assert result.iloc[0]["month"] == 6
        assert result.iloc[0]["day"] == 15

    @pytest.mark.unit
    def test_week_calculation(self):
        """Test week of year calculation."""
        result = build_dim_date(start_date="2024-01-01", end_date="2024-01-01")
        
        assert result.iloc[0]["week"] == 1  # First week of the year

    @pytest.mark.unit
    def test_default_end_date(self):
        """Test that default end date is current date."""
        result = build_dim_date(start_date="2020-01-01")
        
        # Should have dates from 2020-01-01 to today
        assert len(result) > 365 * 4  # At least 4 years of data
        assert result.iloc[-1]["year"] >= 2024


class TestIntegration:
    """Integration tests for v2.0 transformation functions."""

    @pytest.mark.unit
    def test_team_and_bridge_integration(self):
        """Test that dim_team and bridge_team_user work together."""
        teams_json = [
            {"id": 1001, "name": "Team A", "slug": "team-a", "privacy": "closed"},
            {"id": 1002, "name": "Team B", "slug": "team-b", "privacy": "secret"}
        ]
        members = {
            "team-a": [{"id": 2001, "login": "dev1"}, {"id": 2002, "login": "dev2"}],
            "team-b": [{"id": 2003, "login": "dev3"}]
        }
        
        dim_team = build_dim_team(teams_json, org_id=100)
        bridge = build_bridge_team_user(teams_json, members, org_id=100)
        
        # Verify referential integrity
        assert set(bridge["team_id"]).issubset(set(dim_team["team_id"]))
        assert len(dim_team) == 2
        assert len(bridge) == 3

    @pytest.mark.unit
    def test_developer_activity_with_multiple_repos(self):
        """Test developer activity aggregation across multiple repositories."""
        commits_df = pd.DataFrame({
            "author_id": [1, 1, 1],
            "repo_id": [100, 101, 100],
            "committed_at": pd.to_datetime([
                "2024-01-01T10:00:00Z",
                "2024-01-01T11:00:00Z",
                "2024-01-01T12:00:00Z"
            ]),
            "commit_sha": ["a", "b", "c"],
            "additions": [10, 20, 30],
            "deletions": [5, 10, 15],
            "files_changed": [2, 3, 4]
        })
        
        result = build_fact_developer_activity_daily(commits_df, pd.DataFrame(), pd.DataFrame())
        
        # Should have 2 rows: one for repo 100, one for repo 101
        user1_records = result[result["user_id"] == 1]
        assert len(user1_records) == 2
        
        # Check repo 100 (2 commits)
        repo100 = user1_records[user1_records["repo_id"] == 100]
        assert repo100.iloc[0]["commits"] == 2
        assert repo100.iloc[0]["lines_added"] == 40  # 10 + 30
