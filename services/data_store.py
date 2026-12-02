import json
import os
import tempfile
from pathlib import Path

from flask import current_app

from services.s3_service import read_json, upload_json


def _initial_state():
    return {
        "batches": [
            {
                "batch_id": "WTR-2026-001",
                "product_name": "ClearSpring Purified Water 1L",
                "manufacturer": "ClearSpring Beverages",
                "quantity": 2400,
                "production_date": "2026-01-12",
                "expiry_date": "2027-01-12",
                "status": "recalled",
            },
            {
                "batch_id": "WTR-2026-002",
                "product_name": "ClearSpring Purified Water 1L",
                "manufacturer": "ClearSpring Beverages",
                "quantity": 3600,
                "production_date": "2026-02-05",
                "expiry_date": "2027-02-05",
                "status": "active",
            },
        ],
        "recalls": [
            {
                "recall_id": "RCL-WTR-2026-001",
                "batch_id": "WTR-2026-001",
                "reason": "Potential contamination found during routine testing.",
                "instructions": "Stop sale and isolate all remaining units.",
                "created_at": "2026-03-01T10:00:00+00:00",
                "status": "active",
            }
        ],
        "inventory": [
            {
                "role": "distributor",
                "location": "Northstar Distribution",
                "batch_id": "WTR-2026-001",
                "quantity": 420,
            },
            {
                "role": "distributor",
                "location": "Northstar Distribution",
                "batch_id": "WTR-2026-002",
                "quantity": 1200,
            },
            {
                "role": "retailer",
                "location": "Harbor Market",
                "batch_id": "WTR-2026-001",
                "quantity": 36,
            },
            {
                "role": "retailer",
                "location": "Harbor Market",
                "batch_id": "WTR-2026-002",
                "quantity": 84,
            },
        ],
        "transfers": [],
        "acknowledgements": [],
    }


def _validate_state(state):
    expected = {"batches", "recalls", "inventory", "transfers", "acknowledgements"}
    if not isinstance(state, dict) or not expected.issubset(state):
        raise ValueError("Stored TraceGuard data is missing required collections.")
    if any(not isinstance(state[key], list) for key in expected):
        raise ValueError("Stored TraceGuard collections must be JSON arrays.")
    return state


def load_state():
    backend = current_app.config["STORAGE_BACKEND"]
    if backend == "s3":
        bucket = current_app.config["S3_BUCKET_NAME"]
        if not bucket:
            raise RuntimeError(
                "S3_BUCKET_NAME must be set when STORAGE_BACKEND=s3."
            )
        state = read_json(
            current_app.config["S3_DATA_KEY"],
            bucket_name=bucket,
        )
        if state is None:
            state = _initial_state()
            save_state(state)
        return _validate_state(state)

    if backend != "local":
        raise RuntimeError(
            "STORAGE_BACKEND must be either 'local' or 's3'."
        )

    data_path = Path(current_app.config["DATA_FILE"])
    if not data_path.exists():
        state = _initial_state()
        save_state(state)
        return state
    with data_path.open("r", encoding="utf-8") as data_file:
        return _validate_state(json.load(data_file))


def save_state(state):
    _validate_state(state)
    if current_app.config["STORAGE_BACKEND"] == "s3":
        bucket = current_app.config["S3_BUCKET_NAME"]
        if not bucket:
            raise RuntimeError(
                "S3_BUCKET_NAME must be set when STORAGE_BACKEND=s3."
            )
        upload_json(
            state,
            current_app.config["S3_DATA_KEY"],
            bucket_name=bucket,
        )
        return

    if current_app.config["STORAGE_BACKEND"] != "local":
        raise RuntimeError(
            "STORAGE_BACKEND must be either 'local' or 's3'."
        )

    data_path = Path(current_app.config["DATA_FILE"])
    data_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(data_path.parent),
            delete=False,
        ) as data_file:
            temporary_path = data_file.name
            json.dump(state, data_file, indent=2)
            data_file.write("\n")
        os.replace(temporary_path, data_path)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)
