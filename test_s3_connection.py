
from services.s3_service import BUCKET_NAME, get_s3_client


def check_s3_connection():
    if not BUCKET_NAME:
        raise RuntimeError("Set S3_BUCKET_NAME before checking connectivity.")

    response = get_s3_client().head_bucket(
        Bucket=BUCKET_NAME
    )

    status_code = response["ResponseMetadata"]["HTTPStatusCode"]

    print("S3 connection successful:", status_code)


if __name__ == "__main__":
    check_s3_connection()
