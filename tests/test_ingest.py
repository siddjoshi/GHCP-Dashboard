"""Integration tests for ingest.py module."""
import json
import os

import pytest
import responses

from etl.ingest import load_config, ingest_enterprise


@pytest.fixture
def test_config_dir(tmp_path):
    """Create temporary config directory with test files."""
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    
    enterprises = [
        {
            "slug": "test-ent",
            "api_url": "https://api.github.com",
            "type": "ghec",
            "org_allow": ["test-org"],
            "org_deny": []
        }
    ]
    
    secrets = {
        "ent_tokens": {
            "test-ent": "ghp_test_token"
        },
        "storage": {
            "backend": "local"
        }
    }
    
    (config_dir / "enterprises.json").write_text(json.dumps(enterprises))
    (config_dir / "secrets.json").write_text(json.dumps(secrets))
    
    return config_dir


class TestLoadConfig:
    """Test cases for load_config function."""

    @pytest.mark.integration
    def test_load_default_config(self, test_config_dir, monkeypatch):
        """Test loading configuration from default paths."""
        monkeypatch.setenv("ENTERPRISE_CONFIG", str(test_config_dir / "enterprises.json"))
        monkeypatch.setenv("SECRETS", str(test_config_dir / "secrets.json"))
        
        enterprises, secrets = load_config()
        
        assert len(enterprises) == 1
        assert enterprises[0]["slug"] == "test-ent"
        assert "ent_tokens" in secrets
        assert secrets["ent_tokens"]["test-ent"] == "ghp_test_token"

    @pytest.mark.integration
    def test_load_custom_config_paths(self, test_config_dir, monkeypatch):
        """Test loading configuration from custom paths."""
        ent_path = str(test_config_dir / "enterprises.json")
        secrets_path = str(test_config_dir / "secrets.json")
        
        monkeypatch.setenv("ENTERPRISE_CONFIG", ent_path)
        monkeypatch.setenv("SECRETS", secrets_path)
        
        enterprises, secrets = load_config()
        
        assert enterprises[0]["slug"] == "test-ent"
        assert secrets["storage"]["backend"] == "local"


class TestIngestEnterprise:
    """Test cases for ingest_enterprise function."""

    @pytest.mark.integration
    @responses.activate
    def test_basic_ingestion(self, tmp_path):
        """Test basic enterprise data ingestion."""
        ent_cfg = {
            "slug": "test-ent",
            "api_url": "https://api.github.com",
            "org_allow": ["test-org"],
            "org_deny": []
        }
        token = "ghp_test_token"
        storage_cfg = {"backend": "local"}
        
        # Mock enterprise endpoint
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent",
            json={"id": 123, "slug": "test-ent", "name": "Test Enterprise"},
            status=200
        )
        
        # Mock organizations endpoint
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent/organizations",
            json=[{"id": 1001, "login": "test-org"}],
            status=200
        )
        
        # Mock copilot seats endpoint
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent/copilot/billing/seats",
            json=[{"assignee": {"id": 2001, "login": "user1"}}],
            status=200
        )
        
        # Mock copilot usage endpoint
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent/copilot/metrics/usage",
            json=[{"date": "2023-01-15", "total_suggestions": 100}],
            status=200
        )
        
        # Mock audit log endpoint
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent/audit-log",
            json=[{"action": "user.login", "timestamp": 1673784000}],
            status=200
        )
        
        # Mock org repos endpoint
        responses.add(
            responses.GET,
            "https://api.github.com/orgs/test-org/repos",
            json=[],
            status=200
        )
        
        # Mock teams endpoint (v2.0)
        responses.add(
            responses.GET,
            "https://api.github.com/orgs/test-org/teams",
            json=[],
            status=200
        )
        
        # Change to tmp_path
        os.chdir(tmp_path)
        
        ingest_enterprise(ent_cfg, token, storage_cfg)
        
        # Verify files were created
        assert (tmp_path / "raw/enterprise/test-ent/enterprise.json").exists()
        assert (tmp_path / "raw/enterprise/test-ent/orgs.json").exists()
        assert (tmp_path / "raw/enterprise/test-ent/copilot_seats.json").exists()
        assert (tmp_path / "raw/enterprise/test-ent/copilot_usage.json").exists()
        assert (tmp_path / "raw/enterprise/test-ent/audit_log.json").exists()

    @pytest.mark.integration
    @responses.activate
    def test_org_allow_filter(self, tmp_path):
        """Test that org_allow filter works correctly."""
        ent_cfg = {
            "slug": "test-ent",
            "api_url": "https://api.github.com",
            "org_allow": ["allowed-org"],
            "org_deny": []
        }
        token = "ghp_test_token"
        storage_cfg = {"backend": "local"}
        
        # Mock enterprise endpoint
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent",
            json={"id": 123, "slug": "test-ent"},
            status=200
        )
        
        # Mock organizations - return multiple orgs
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent/organizations",
            json=[
                {"id": 1001, "login": "allowed-org"},
                {"id": 1002, "login": "other-org"}
            ],
            status=200
        )
        
        # Mock other required endpoints
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent/copilot/billing/seats",
            json=[],
            status=200
        )
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent/copilot/metrics/usage",
            json=[],
            status=200
        )
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent/audit-log",
            json=[],
            status=200
        )
        
        # Only mock repos for allowed-org
        responses.add(
            responses.GET,
            "https://api.github.com/orgs/allowed-org/repos",
            json=[],
            status=200
        )
        
        # Mock teams endpoint for allowed-org (v2.0)
        responses.add(
            responses.GET,
            "https://api.github.com/orgs/allowed-org/teams",
            json=[],
            status=200
        )
        
        os.chdir(tmp_path)
        
        ingest_enterprise(ent_cfg, token, storage_cfg)
        
        # Should have fetched repos for allowed-org only
        assert (tmp_path / "raw/orgs/allowed-org/repos.json").exists()
        assert not (tmp_path / "raw/orgs/other-org/repos.json").exists()

    @pytest.mark.integration
    @responses.activate
    def test_org_deny_filter(self, tmp_path):
        """Test that org_deny filter works correctly."""
        ent_cfg = {
            "slug": "test-ent",
            "api_url": "https://api.github.com",
            "org_allow": ["*"],
            "org_deny": ["denied-org"]
        }
        token = "ghp_test_token"
        storage_cfg = {"backend": "local"}
        
        # Mock endpoints
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent",
            json={"id": 123, "slug": "test-ent"},
            status=200
        )
        
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent/organizations",
            json=[
                {"id": 1001, "login": "allowed-org"},
                {"id": 1002, "login": "denied-org"}
            ],
            status=200
        )
        
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent/copilot/billing/seats",
            json=[],
            status=200
        )
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent/copilot/metrics/usage",
            json=[],
            status=200
        )
        responses.add(
            responses.GET,
            "https://api.github.com/enterprises/test-ent/audit-log",
            json=[],
            status=200
        )
        
        # Only mock repos for allowed-org
        responses.add(
            responses.GET,
            "https://api.github.com/orgs/allowed-org/repos",
            json=[],
            status=200
        )
        
        # Mock teams endpoint for allowed-org (v2.0)
        responses.add(
            responses.GET,
            "https://api.github.com/orgs/allowed-org/teams",
            json=[],
            status=200
        )
        
        os.chdir(tmp_path)
        
        ingest_enterprise(ent_cfg, token, storage_cfg)
        
        # Should have fetched repos for allowed-org only
        assert (tmp_path / "raw/orgs/allowed-org/repos.json").exists()
        assert not (tmp_path / "raw/orgs/denied-org/repos.json").exists()
