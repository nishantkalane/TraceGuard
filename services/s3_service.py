import json

import boto3
from botocore.config import Config as BotoConfig
from botocore.exceptions import ClientError

from config import Config

AWS_REGION = Config.AWS_REGION
BUCKET_NAME = Config.S3_BUCKET_NAME

s3_client = None


def get_s3_client():
    """Create the reusable S3 client only when S3 storage is requested."""
    global s3_client
    if s3_client is None:
        s3_client = boto3.client(
            "s3",
            region_name=AWS_REGION,
            config=BotoConfig(
                connect_timeout=3,
                read_timeout=5,
                retries={"total_max_attempts": 2},
            ),
        )
    return s3_client


def _bucket_name(bucket_name=None):
    selected_bucket = bucket_name or BUCKET_NAME
    if not selected_bucket:
        raise RuntimeError(
            "S3_BUCKET_NAME must be configured when STORAGE_BACKEND=s3."
        )
    return selected_bucket


def upload_json(data, object_key, bucket_name=None):
    """Write JSON to a private S3 object using the configured AWS credentials."""
    selected_bucket = _bucket_name(bucket_name)
    get_s3_client().put_object(
        Bucket=selected_bucket,
        Key=object_key,
        Body=json.dumps(data, indent=2).encode("utf-8"),
        ContentType="application/json",
    )
    return True


def read_json(object_key, bucket_name=None):
    """Read JSON from S3, returning None only when the object does not exist."""
    selected_bucket = _bucket_name(bucket_name)
    try:
        response = get_s3_client().get_object(
            Bucket=selected_bucket,
            Key=object_key,
        )
    except ClientError as error:
        code = error.response.get("Error", {}).get("Code")
        if code in {"NoSuchKey", "NotFound", "404"}:
            return None
        raise

    with response["Body"] as body:
        return json.loads(body.read().decode("utf-8"))
