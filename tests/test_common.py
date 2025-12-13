"""Unit tests for common.py module."""
import time

import pytest
import responses

from etl.common import gh_get, fetch_paginated


class TestGhGet:
    """Test cases for gh_get function."""

    @pytest.mark.unit
    @responses.activate
    def test_successful_request(self):
        """Test successful API request."""
        url = "https://api.github.com/test"
        token = "ghp_test_token"
        expected_data = {"id": 123, "name": "test"}
        
        responses.add(
            responses.GET,
            url,
            json=expected_data,
            status=200,
            headers={"Content-Type": "application/json"}
        )
        
        data, next_link = gh_get(url, token)
        
        assert data == expected_data
        assert next_link is None
        assert len(responses.calls) == 1
        assert responses.calls[0].request.headers["Authorization"] == f"token {token}"

    @pytest.mark.unit
    @responses.activate
    def test_request_with_next_link(self):
        """Test API request with pagination link."""
        url = "https://api.github.com/test"
        token = "ghp_test_token"
        next_url = "https://api.github.com/test?page=2"
        expected_data = [{"id": 1}]
        
        responses.add(
            responses.GET,
            url,
            json=expected_data,
            status=200,
            headers={
                "Link": f'<{next_url}>; rel="next"',
            }
        )
        
        data, next_link = gh_get(url, token)
        
        assert data == expected_data
        assert next_link == next_url

    @pytest.mark.unit
    @pytest.mark.slow
    @responses.activate
    def test_rate_limit_handling(self):
        """Test rate limit error handling."""
        url = "https://api.github.com/test"
        token = "ghp_test_token"
        reset_time = int(time.time()) + 1
        
        # Mock multiple rate limit responses
        for _ in range(5):
            responses.add(
                responses.GET,
                url,
                json={"message": "API rate limit exceeded"},
                status=403,
                headers={"X-RateLimit-Reset": str(reset_time)}
            )
        
        # Should raise RetryError after exhausting retries
        from tenacity import RetryError
        with pytest.raises(RetryError):
            gh_get(url, token)

    @pytest.mark.unit
    @pytest.mark.slow
    @responses.activate
    def test_http_error_raises(self):
        """Test that HTTP errors are raised after retries."""
        url = "https://api.github.com/test"
        token = "ghp_test_token"
        
        # Mock multiple 404 responses for retries
        for _ in range(5):
            responses.add(
                responses.GET,
                url,
                json={"message": "Not Found"},
                status=404
            )
        
        # Should raise RetryError after exhausting retries
        from tenacity import RetryError
        with pytest.raises(RetryError):
            gh_get(url, token)

    @pytest.mark.unit
    @responses.activate
    def test_request_with_params(self):
        """Test request with query parameters."""
        url = "https://api.github.com/test"
        token = "ghp_test_token"
        params = {"per_page": 100, "page": 1}
        
        responses.add(
            responses.GET,
            url,
            json={"data": "test"},
            status=200
        )
        
        gh_get(url, token, params=params)
        
        assert "per_page=100" in responses.calls[0].request.url
        assert "page=1" in responses.calls[0].request.url


class TestFetchPaginated:
    """Test cases for fetch_paginated function."""

    @pytest.mark.unit
    @responses.activate
    def test_single_page(self):
        """Test fetching single page of results."""
        url = "https://api.github.com/test"
        token = "ghp_test_token"
        expected_data = [{"id": 1}, {"id": 2}]
        
        responses.add(
            responses.GET,
            url,
            json=expected_data,
            status=200
        )
        
        result = fetch_paginated(url, token)
        
        assert result == expected_data
        assert len(responses.calls) == 1

    @pytest.mark.unit
    @responses.activate
    def test_multiple_pages(self):
        """Test fetching multiple pages of results."""
        base_url = "https://api.github.com/test"
        token = "ghp_test_token"
        page1_data = [{"id": 1}, {"id": 2}]
        page2_data = [{"id": 3}, {"id": 4}]
        
        responses.add(
            responses.GET,
            base_url,
            json=page1_data,
            status=200,
            headers={"Link": f'<{base_url}?page=2>; rel="next"'}
        )
        
        responses.add(
            responses.GET,
            f"{base_url}?page=2",
            json=page2_data,
            status=200
        )
        
        result = fetch_paginated(base_url, token)
        
        assert result == page1_data + page2_data
        assert len(responses.calls) == 2

    @pytest.mark.unit
    @responses.activate
    def test_empty_response(self):
        """Test handling of empty response."""
        url = "https://api.github.com/test"
        token = "ghp_test_token"
        
        responses.add(
            responses.GET,
            url,
            json=[],
            status=200
        )
        
        result = fetch_paginated(url, token)
        
        assert result == []

    @pytest.mark.unit
    @responses.activate
    def test_dict_response(self):
        """Test handling of dict response (non-list)."""
        url = "https://api.github.com/test"
        token = "ghp_test_token"
        expected_data = {"id": 1, "name": "test"}
        
        responses.add(
            responses.GET,
            url,
            json=expected_data,
            status=200
        )
        
        result = fetch_paginated(url, token)
        
        assert result == [expected_data]
