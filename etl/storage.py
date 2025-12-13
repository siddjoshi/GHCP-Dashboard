import json
import pathlib
from typing import Any, Dict

import boto3
from azure.storage.blob import BlobServiceClient
from cryptography.fernet import Fernet


def put_raw(
    path: str,
    obj: Any,
    backend: str = "local",
    encryption_key: str = None,
    **kwargs: Dict
) -> None:
    data = json.dumps(obj, default=str)
    if backend == "local":
        p = pathlib.Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        if encryption_key is not None:
            fernet = Fernet(encryption_key.encode() if isinstance(encryption_key, str) else encryption_key)
            encrypted_data = fernet.encrypt(data.encode("utf-8"))
            p.write_bytes(encrypted_data)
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

