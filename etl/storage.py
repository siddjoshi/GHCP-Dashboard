import json
import pathlib
from typing import Any, Dict, Optional, Union

import boto3
from azure.storage.blob import BlobServiceClient
from cryptography.fernet import Fernet, InvalidToken


def put_raw(
    path: str,
    obj: Any,
    backend: str = "local",
    encryption_key: Optional[Union[str, bytes]] = None,
    **kwargs: Dict
) -> None:
    """Store data to specified backend.
    
    Args:
        path: Path where data will be stored
        obj: Object to serialize and store
        backend: Storage backend ("local", "s3", or "adls")
        encryption_key: Optional encryption key for local storage only. Must be a valid 
            Fernet key (32 url-safe base64-encoded bytes), generated using 
            cryptography.fernet.Fernet.generate_key(). Can be string or bytes.
        **kwargs: Additional backend-specific arguments
        
    Note:
        Encryption is only supported for local backend. The encryption_key parameter
        is ignored for s3 and adls backends.
    """
    data = json.dumps(obj, default=str)
    if backend == "local":
        p = pathlib.Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        if encryption_key is not None:
            try:
                fernet = Fernet(encryption_key.encode() if isinstance(encryption_key, str) else encryption_key)
                encrypted_data = fernet.encrypt(data.encode("utf-8"))
                p.write_bytes(encrypted_data)
            except (ValueError, TypeError) as e:
                raise ValueError(f"Invalid encryption key: {e}") from e
        else:
            p.write_text(data, encoding="utf-8")
    elif backend == "s3":
        boto3.client("s3").put_object(Bucket=kwargs["bucket"], Key=path, Body=data)
    elif backend == "adls":
        svc = BlobServiceClient.from_connection_string(kwargs["conn_str"])
        blob = svc.get_blob_client(container=kwargs["container"], blob=path)
        blob.upload_blob(data, overwrite=True)
    else:
        raise ValueError(f"Unsupported backend {backend}")


def get_raw(
    path: str,
    backend: str = "local",
    encryption_key: Optional[Union[str, bytes]] = None,
    **kwargs: Dict
) -> Any:
    """Retrieve and deserialize data from specified backend.
    
    Args:
        path: Path where data is stored
        backend: Storage backend ("local", "s3", or "adls")
        encryption_key: Optional encryption key for local storage only. Must be a valid 
            Fernet key (32 url-safe base64-encoded bytes), generated using 
            cryptography.fernet.Fernet.generate_key(). Can be string or bytes.
            Must match the key used when storing the data with put_raw().
        **kwargs: Additional backend-specific arguments
        
    Returns:
        Deserialized object that was stored
        
    Note:
        Decryption is only supported for local backend. The encryption_key parameter
        is ignored for s3 and adls backends.
    """
    if backend == "local":
        p = pathlib.Path(path)
        if encryption_key is not None:
            try:
                fernet = Fernet(encryption_key.encode() if isinstance(encryption_key, str) else encryption_key)
                encrypted_data = p.read_bytes()
                decrypted_data = fernet.decrypt(encrypted_data)
                data = decrypted_data.decode("utf-8")
            except (ValueError, TypeError) as e:
                raise ValueError(f"Invalid encryption key: {e}") from e
            except InvalidToken as e:
                raise ValueError(f"Failed to decrypt data. The encryption key may be incorrect or the data may be corrupted: {e}") from e
        else:
            data = p.read_text(encoding="utf-8")
        return json.loads(data)
    elif backend == "s3":
        response = boto3.client("s3").get_object(Bucket=kwargs["bucket"], Key=path)
        data = response["Body"].read().decode("utf-8")
        return json.loads(data)
    elif backend == "adls":
        svc = BlobServiceClient.from_connection_string(kwargs["conn_str"])
        blob = svc.get_blob_client(container=kwargs["container"], blob=path)
        data = blob.download_blob().readall().decode("utf-8")
        return json.loads(data)
    else:
        raise ValueError(f"Unsupported backend {backend}")

