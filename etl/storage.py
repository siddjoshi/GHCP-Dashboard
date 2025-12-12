import json
import pathlib
from typing import Any, Dict

import boto3
from azure.storage.blob import BlobServiceClient


def put_raw(path: str, obj: Any, backend: str = "local", **kwargs: Dict) -> None:
    data = json.dumps(obj, default=str)
    if backend == "local":
        p = pathlib.Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(data, encoding="utf-8")
    elif backend == "s3":
        boto3.client("s3").put_object(Bucket=kwargs["bucket"], Key=path, Body=data)
    elif backend == "adls":
        svc = BlobServiceClient.from_connection_string(kwargs["conn_str"])
        blob = svc.get_blob_client(container=kwargs["container"], blob=path)
        blob.upload_blob(data, overwrite=True)
    else:
        raise ValueError(f"Unsupported backend {backend}")

