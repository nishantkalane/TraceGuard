import os
from dotenv import load_dotenv

load_dotenv()


class Config:

    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "local-development-secret"
    )

    AWS_REGION = os.getenv(
        "AWS_REGION",
        "ap-southeast-2"
    )

    S3_BUCKET_NAME = os.getenv(
        "S3_BUCKET_NAME",
        "traceguard-supply-chain"
    )

    DEBUG = os.getenv(
        "FLASK_DEBUG",
        "False"
    ).lower() == "true"