import json
import pathlib
from typing import Any, Dict, Optional, Union

import boto3
from azure.storage.blob import BlobServiceClient
from cryptography.fernet import Fernet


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
        encryption_key: Optional encryption key for local storage only. Can be string or bytes.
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
            except Exception as e:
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

