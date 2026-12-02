from flask import Blueprint, current_app, jsonify, request
from werkzeug.exceptions import HTTPException

from services.traceability import (
    ValidationError,
    acknowledge_recall,
    create_batch,
    create_recall,
    list_batches,
    list_inventory,
    list_recalls,
    transfer_batch,
    verify_batch,
)

api = Blueprint("api", __name__, url_prefix="/api")


def _request_data():
    return request.get_json(silent=True) or request.form.to_dict()


@api.errorhandler(ValidationError)
def handle_validation_error(error):
    return jsonify({"error": str(error)}), error.status_code


@api.errorhandler(Exception)
def handle_unexpected_error(error):
    if isinstance(error, HTTPException):
        return jsonify({"error": error.description}), error.code
    current_app.logger.exception("Unhandled TraceGuard API error")
    return jsonify({"error": "An internal error occurred."}), 500


@api.get("/batches")
def batches():
    return jsonify({"batches": list_batches()})


@api.post("/batches")
def add_batch():
    batch = create_batch(_request_data())
    return jsonify({"batch": batch}), 201


@api.get("/batches/<batch_id>")
def batch_details(batch_id):
    result = verify_batch(batch_id)
    if result is None:
        return jsonify({"error": "Batch not found."}), 404
    return jsonify(result)


@api.get("/recalls")
def recalls():
    return jsonify({"recalls": list_recalls()})


@api.post("/recalls")
def add_recall():
    recall = create_recall(_request_data())
    return jsonify({"recall": recall}), 201


@api.get("/inventory")
def inventory():
    role = request.args.get("role")
    return jsonify({"inventory": list_inventory(role)})


@api.post("/transfers")
def add_transfer():
    transfer = transfer_batch(_request_data())
    return jsonify({"transfer": transfer}), 201


@api.post("/recalls/<recall_id>/acknowledge")
def acknowledge(recall_id):
    result, created = acknowledge_recall(recall_id, _request_data())
    return jsonify({"acknowledgement": result}), 201 if created else 200
