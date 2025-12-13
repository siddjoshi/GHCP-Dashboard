"""Unit tests for storage.py module."""
import json
from unittest.mock import Mock, patch

import pytest
from cryptography.fernet import Fernet

from etl.storage import put_raw


class TestPutRaw:
    """Test cases for put_raw function."""

    @pytest.mark.unit
    def test_local_storage(self, tmp_path):
        """Test storing data locally."""
        test_data = {"id": 123, "name": "test"}
        test_path = tmp_path / "test" / "data.json"
        
        put_raw(str(test_path), test_data, backend="local")
        
        assert test_path.exists()
        stored_data = json.loads(test_path.read_text())
        assert stored_data == test_data

    @pytest.mark.unit
    def test_local_storage_creates_parent_dirs(self, tmp_path):
        """Test that local storage creates parent directories."""
        test_data = {"id": 123}
        test_path = tmp_path / "level1" / "level2" / "level3" / "data.json"
        
        put_raw(str(test_path), test_data, backend="local")
        
        assert test_path.exists()
        assert test_path.parent.exists()

    @pytest.mark.unit
    @patch("etl.storage.boto3.client")
    def test_s3_storage(self, mock_boto_client):
        """Test storing data in S3."""
        mock_s3 = Mock()
        mock_boto_client.return_value = mock_s3
        
        test_data = {"id": 123, "name": "test"}
        test_path = "raw/test/data.json"
        bucket = "test-bucket"
        
        put_raw(test_path, test_data, backend="s3", bucket=bucket)
        
        mock_boto_client.assert_called_once_with("s3")
        mock_s3.put_object.assert_called_once()
        call_args = mock_s3.put_object.call_args
        assert call_args[1]["Bucket"] == bucket
        assert call_args[1]["Key"] == test_path
        assert json.loads(call_args[1]["Body"]) == test_data

    @pytest.mark.unit
    @patch("etl.storage.BlobServiceClient")
    def test_adls_storage(self, mock_blob_service):
        """Test storing data in Azure Data Lake Storage."""
        mock_blob_client = Mock()
        mock_service = Mock()
        mock_service.get_blob_client.return_value = mock_blob_client
        mock_blob_service.from_connection_string.return_value = mock_service
        
        test_data = {"id": 123, "name": "test"}
        test_path = "raw/test/data.json"
        conn_str = "test_connection_string"
        container = "test-container"
        
        put_raw(test_path, test_data, backend="adls", conn_str=conn_str, container=container)
        
        mock_blob_service.from_connection_string.assert_called_once_with(conn_str)
        mock_service.get_blob_client.assert_called_once_with(container=container, blob=test_path)
        mock_blob_client.upload_blob.assert_called_once()
        uploaded_data = json.loads(mock_blob_client.upload_blob.call_args[0][0])
        assert uploaded_data == test_data

    @pytest.mark.unit
    def test_unsupported_backend_raises_error(self):
        """Test that unsupported backend raises ValueError."""
        test_data = {"id": 123}
        
        with pytest.raises(ValueError, match="Unsupported backend"):
            put_raw("test/path.json", test_data, backend="unsupported")

    @pytest.mark.unit
    def test_handles_datetime_serialization(self, tmp_path):
        """Test that datetime objects are serialized properly."""
        from datetime import datetime
        
        test_data = {
            "id": 123,
            "created_at": datetime(2023, 1, 15, 10, 30, 0)
        }
        test_path = tmp_path / "data.json"
        
        put_raw(str(test_path), test_data, backend="local")
        
        assert test_path.exists()
        stored_text = test_path.read_text()
        assert "2023-01-15" in stored_text

    @pytest.mark.unit
    def test_handles_complex_nested_data(self, tmp_path):
        """Test storing complex nested data structures."""
        test_data = {
            "enterprise": {
                "id": 123,
                "orgs": [
                    {"id": 1, "name": "org1"},
                    {"id": 2, "name": "org2"}
                ]
            },
            "metadata": {
                "count": 2,
                "tags": ["test", "demo"]
            }
        }
        test_path = tmp_path / "complex.json"
        
        put_raw(str(test_path), test_data, backend="local")
        
        stored_data = json.loads(test_path.read_text())
        assert stored_data == test_data
        assert len(stored_data["enterprise"]["orgs"]) == 2

    @pytest.mark.unit
    def test_local_storage_with_encryption(self, tmp_path):
        """Test storing data locally with encryption."""
        test_data = {"id": 123, "name": "test", "secret": "sensitive_data"}
        test_path = tmp_path / "encrypted" / "data.json"
        encryption_key = Fernet.generate_key()
        
        put_raw(str(test_path), test_data, backend="local", encryption_key=encryption_key)
        
        assert test_path.exists()
        # Verify data is encrypted (not plain text)
        raw_bytes = test_path.read_bytes()
        assert b"sensitive_data" not in raw_bytes
        
        # Verify we can decrypt it
        fernet = Fernet(encryption_key)
        decrypted_data = fernet.decrypt(raw_bytes)
        stored_data = json.loads(decrypted_data.decode("utf-8"))
        assert stored_data == test_data

    @pytest.mark.unit
    def test_local_storage_with_encryption_string_key(self, tmp_path):
        """Test storing data locally with encryption using string key."""
        test_data = {"id": 456, "name": "test2"}
        test_path = tmp_path / "encrypted2" / "data.json"
        encryption_key = Fernet.generate_key().decode()  # Use string key
        
        put_raw(str(test_path), test_data, backend="local", encryption_key=encryption_key)
        
        assert test_path.exists()
        # Verify we can decrypt it
        fernet = Fernet(encryption_key.encode())
        decrypted_data = fernet.decrypt(test_path.read_bytes())
        stored_data = json.loads(decrypted_data.decode("utf-8"))
        assert stored_data == test_data

    @pytest.mark.unit
    def test_local_storage_without_encryption_still_works(self, tmp_path):
        """Test storing data locally without encryption still works (backward compatibility)."""
        test_data = {"id": 789, "name": "test3"}
        test_path = tmp_path / "unencrypted" / "data.json"
        
        put_raw(str(test_path), test_data, backend="local")
        
        assert test_path.exists()
        # Verify data is plain text (not encrypted)
        stored_data = json.loads(test_path.read_text())
        assert stored_data == test_data

    @pytest.mark.unit
    def test_local_storage_with_invalid_encryption_key(self, tmp_path):
        """Test storing data with invalid encryption key raises error."""
        test_data = {"id": 999, "name": "test4"}
        test_path = tmp_path / "invalid" / "data.json"
        invalid_key = "not_a_valid_fernet_key"
        
        with pytest.raises(ValueError, match="Invalid encryption key"):
            put_raw(str(test_path), test_data, backend="local", encryption_key=invalid_key)
