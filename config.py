import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "local-development-secret")
    APP_NAME = os.getenv("APP_NAME", "TraceGuard")
    PORT = int(os.getenv("PORT", "5000"))
    AWS_REGION = os.getenv("AWS_REGION", "ap-southeast-2")
    S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "")
    S3_DATA_KEY = os.getenv("S3_DATA_KEY", "traceguard/data.json")
    STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local").lower()
    DATA_FILE = os.getenv(
        "DATA_FILE",
        str(BASE_DIR / "instance" / "traceguard-data.json"),
    )
    INSTANCE_LABEL = os.getenv("INSTANCE_LABEL", "")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"