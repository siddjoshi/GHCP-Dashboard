"""Unit tests for transform.py module."""
import pandas as pd
import pytest

from etl.transform import build_dim_repo, build_fact_pr


class TestBuildDimRepo:
    """Test cases for build_dim_repo function."""

    @pytest.mark.unit
    def test_basic_transformation(self):
        """Test basic repository dimension transformation."""
        repos_json = [
            {
                "id": 1,
                "name": "repo1",
                "full_name": "org/repo1",
                "visibility": "private",
                "default_branch": "main",
                "allow_security_and_analysis": True
            },
            {
                "id": 2,
                "name": "repo2",
                "full_name": "org/repo2",
                "visibility": "public",
                "default_branch": "master",
                "allow_security_and_analysis": False
            }
        ]
        
        df = build_dim_repo(repos_json)
        
        assert len(df) == 2
        assert list(df["id"]) == [1, 2]
        assert df["is_current"].all()
        assert all(df["effective_to"] == pd.Timestamp('2099-12-31'))

    @pytest.mark.unit
    def test_empty_repos_list(self):
        """Test handling of empty repositories list."""
        repos_json = []
        
        df = build_dim_repo(repos_json)
        
        assert len(df) == 0

    @pytest.mark.unit
    def test_includes_scd2_columns(self):
        """Test that SCD2 columns are included."""
        repos_json = [
            {
                "id": 1,
                "name": "repo1",
                "full_name": "org/repo1",
                "visibility": "private",
                "default_branch": "main",
                "allow_security_and_analysis": True
            }
        ]
        
        df = build_dim_repo(repos_json)
        
        assert "effective_from" in df.columns
        assert "effective_to" in df.columns
        assert "is_current" in df.columns
        assert df["is_current"].iloc[0]

    @pytest.mark.unit
    def test_filters_to_required_columns(self):
        """Test that only required columns are returned."""
        repos_json = [
            {
                "id": 1,
                "name": "repo1",
                "full_name": "org/repo1",
                "visibility": "private",
                "default_branch": "main",
                "allow_security_and_analysis": True,
                "extra_field": "should_be_removed",
                "another_field": 123
            }
        ]
        
        df = build_dim_repo(repos_json)
        
        expected_cols = [
            "id", "name", "full_name", "visibility", "default_branch",
            "allow_security_and_analysis", "effective_from", "effective_to", "is_current"
        ]
        assert list(df.columns) == expected_cols


class TestBuildFactPr:
    """Test cases for build_fact_pr function."""

    @pytest.mark.unit
    def test_basic_transformation(self):
        """Test basic PR fact transformation."""
        prs_json = [
            {
                "id": 101,
                "number": 1,
                "state": "closed",
                "user": {"id": 201, "login": "user1"},
                "created_at": "2023-01-15T10:00:00Z",
                "merged_at": "2023-01-15T14:00:00Z",
                "closed_at": "2023-01-15T14:00:00Z"
            }
        ]
        
        df = build_fact_pr(prs_json)
        
        assert len(df) == 1
        assert df["pr_id"].iloc[0] == 101
        assert df["state"].iloc[0] == "closed"
        assert df["lead_time_hours"].iloc[0] == 4.0

    @pytest.mark.unit
    def test_empty_prs_list(self):
        """Test handling of empty PR list."""
        prs_json = []
        
        df = build_fact_pr(prs_json)
        
        assert len(df) == 0

    @pytest.mark.unit
    def test_lead_time_calculation(self):
        """Test lead time calculation."""
        prs_json = [
            {
                "id": 101,
                "number": 1,
                "state": "closed",
                "user": {"id": 201},
                "created_at": "2023-01-15T10:00:00Z",
                "merged_at": "2023-01-15T16:30:00Z",
                "closed_at": "2023-01-15T16:30:00Z"
            }
        ]
        
        df = build_fact_pr(prs_json)
        
        # 6.5 hours between 10:00 and 16:30
        assert df["lead_time_hours"].iloc[0] == 6.5

    @pytest.mark.unit
    def test_null_merged_at(self):
        """Test handling of PRs without merge date (open PRs)."""
        prs_json = [
            {
                "id": 102,
                "number": 2,
                "state": "open",
                "user": {"id": 202},
                "created_at": "2023-01-20T09:00:00Z",
                "merged_at": None,
                "closed_at": None
            }
        ]
        
        df = build_fact_pr(prs_json)
        
        assert len(df) == 1
        assert pd.isna(df["merged_at"].iloc[0])
        assert pd.isna(df["lead_time_hours"].iloc[0])

    @pytest.mark.unit
    def test_datetime_parsing(self):
        """Test that datetime strings are properly parsed."""
        prs_json = [
            {
                "id": 103,
                "number": 3,
                "state": "closed",
                "user": {"id": 203},
                "created_at": "2023-02-10T08:15:30Z",
                "merged_at": "2023-02-10T10:45:30Z",
                "closed_at": "2023-02-10T10:45:30Z"
            }
        ]
        
        df = build_fact_pr(prs_json)
        
        assert isinstance(df["created_at"].iloc[0], pd.Timestamp)
        assert isinstance(df["merged_at"].iloc[0], pd.Timestamp)
        assert isinstance(df["closed_at"].iloc[0], pd.Timestamp)

    @pytest.mark.unit
    def test_includes_only_required_columns(self):
        """Test that only required columns are returned."""
        prs_json = [
            {
                "id": 104,
                "number": 4,
                "state": "open",
                "user": {"id": 204},
                "created_at": "2023-03-01T12:00:00Z",
                "merged_at": None,
                "closed_at": None,
                "title": "Test PR",
                "body": "Description",
                "extra_field": "should_be_removed"
            }
        ]
        
        df = build_fact_pr(prs_json)
        
        # Check key columns are present
        assert "pr_id" in df.columns
        assert "state" in df.columns
        assert "created_at" in df.columns
        assert "lead_time_hours" in df.columns
        # Extra fields should be removed
        assert "extra_field" not in df.columns
        assert "title" not in df.columns
        assert "body" not in df.columns

    @pytest.mark.unit
    def test_multiple_prs(self):
        """Test processing multiple PRs."""
        prs_json = [
            {
                "id": 105,
                "number": 5,
                "state": "closed",
                "user": {"id": 205},
                "created_at": "2023-04-01T10:00:00Z",
                "merged_at": "2023-04-01T12:00:00Z",
                "closed_at": "2023-04-01T12:00:00Z"
            },
            {
                "id": 106,
                "number": 6,
                "state": "open",
                "user": {"id": 206},
                "created_at": "2023-04-02T09:00:00Z",
                "merged_at": None,
                "closed_at": None
            },
            {
                "id": 107,
                "number": 7,
                "state": "closed",
                "user": {"id": 207},
                "created_at": "2023-04-03T14:00:00Z",
                "merged_at": "2023-04-03T15:30:00Z",
                "closed_at": "2023-04-03T15:30:00Z"
            }
        ]
        
        df = build_fact_pr(prs_json)
        
        assert len(df) == 3
        assert list(df["pr_id"]) == [105, 106, 107]
        # Check lead times: 2 hours, NaN, 1.5 hours
        assert df["lead_time_hours"].iloc[0] == 2.0
        assert pd.isna(df["lead_time_hours"].iloc[1])
        assert df["lead_time_hours"].iloc[2] == 1.5
