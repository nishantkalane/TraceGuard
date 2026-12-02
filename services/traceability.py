import re
from datetime import date, datetime, timezone
from uuid import uuid4

from services.data_store import load_state, save_state

BATCH_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,63}$")
MAX_QUANTITY = 10_000_000


class ValidationError(ValueError):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


def _required_text(data, field, label, max_length=120):
    raw_value = data.get(field)
    if not isinstance(raw_value, str):
        raise ValidationError("{} is required.".format(label))
    value = raw_value.strip()
    if not value:
        raise ValidationError("{} is required.".format(label))
    if len(value) > max_length:
        raise ValidationError("{} must be {} characters or fewer.".format(
            label, max_length
        ))
    return value


def _quantity(data, field="quantity"):
    value = data.get(field)
    if isinstance(value, bool) or (
        isinstance(value, float) and not value.is_integer()
    ):
        raise ValidationError("Quantity must be a whole number.")
    try:
        quantity = int(value)
    except (TypeError, ValueError):
        raise ValidationError("Quantity must be a whole number.")
    if quantity < 1 or quantity > MAX_QUANTITY:
        raise ValidationError(
            "Quantity must be between 1 and {}.".format(MAX_QUANTITY)
        )
    return quantity


def _parse_date(data, field, label):
    value = _required_text(data, field, label, max_length=10)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValidationError("{} must use YYYY-MM-DD format.".format(label))
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationError("{} must use YYYY-MM-DD format.".format(label))


def dashboard_data(role):
    state = load_state()
    batches = sorted(state["batches"], key=lambda item: item["batch_id"])
    recalls = sorted(
        state["recalls"],
        key=lambda item: item["created_at"],
        reverse=True,
    )
    inventory = state["inventory"]
    if role == "manufacturer":
        products = {batch["product_name"] for batch in batches}
        distributors = {
            entry["location"]
            for entry in inventory
            if entry["role"] == "distributor"
        }
        return {
            "batches": batches,
            "recalls": recalls,
            "stats": {
                "products": len(products),
                "batches": len(batches),
                "active_recalls": sum(
                    recall["status"] == "active" for recall in recalls
                ),
                "distributors": len(distributors),
            },
        }

    role_inventory = [
        entry for entry in inventory if entry["role"] == role
    ]
    relevant_batch_ids = {entry["batch_id"] for entry in role_inventory}
    role_recalls = [
        recall for recall in recalls
        if recall["batch_id"] in relevant_batch_ids
    ]
    return {
        "batches": batches,
        "inventory": role_inventory,
        "recalls": role_recalls,
        "transfers": state["transfers"],
        "acknowledgements": state["acknowledgements"],
        "stats": {
            "inventory_units": sum(
                item["quantity"] for item in role_inventory
            ),
            "inventory_batches": len(role_inventory),
            "active_recalls": sum(
                recall["status"] == "active" for recall in role_recalls
            ),
        },
    }


def list_batches():
    return dashboard_data("manufacturer")["batches"]


def verify_batch(batch_id):
    state = load_state()
    batch = next(
        (item for item in state["batches"] if item["batch_id"] == batch_id),
        None,
    )
    if batch is None:
        return None
    recall = next(
        (
            item for item in state["recalls"]
            if item["batch_id"] == batch_id and item["status"] == "active"
        ),
        None,
    )
    return {
        "batch": batch,
        "recall": recall,
        "recalled": recall is not None or batch["status"] == "recalled",
    }


def create_batch(data):
    batch_id = _required_text(data, "batch_id", "Batch ID", max_length=64)
    if not BATCH_ID_PATTERN.fullmatch(batch_id):
        raise ValidationError(
            "Batch ID can contain letters, numbers, dots, underscores and hyphens."
        )
    product_name = _required_text(data, "product_name", "Product name")
    manufacturer = _required_text(data, "manufacturer", "Manufacturer")
    quantity = _quantity(data)
    production_date = _parse_date(data, "production_date", "Production date")
    expiry_date = _parse_date(data, "expiry_date", "Expiry date")
    if expiry_date <= production_date:
        raise ValidationError("Expiry date must be after the production date.")

    state = load_state()
    if any(item["batch_id"] == batch_id for item in state["batches"]):
        raise ValidationError("That batch ID already exists.", 409)

    batch = {
        "batch_id": batch_id,
        "product_name": product_name,
        "manufacturer": manufacturer,
        "quantity": quantity,
        "production_date": production_date.isoformat(),
        "expiry_date": expiry_date.isoformat(),
        "status": "active",
    }
    state["batches"].append(batch)
    save_state(state)
    return batch


def create_recall(data):
    batch_id = _required_text(data, "batch_id", "Batch ID", max_length=64)
    reason = _required_text(data, "reason", "Recall reason", max_length=500)
    instructions = str(data.get("instructions", "")).strip()
    if len(instructions) > 500:
        raise ValidationError("Instructions must be 500 characters or fewer.")

    state = load_state()
    batch = next(
        (item for item in state["batches"] if item["batch_id"] == batch_id),
        None,
    )
    if batch is None:
        raise ValidationError("Batch not found.", 404)
    if any(
        recall["batch_id"] == batch_id and recall["status"] == "active"
        for recall in state["recalls"]
    ):
        raise ValidationError("This batch already has an active recall.", 409)

    recall = {
        "recall_id": "RCL-{}".format(uuid4().hex[:12].upper()),
        "batch_id": batch_id,
        "reason": reason,
        "instructions": instructions,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "active",
    }
    batch["status"] = "recalled"
    state["recalls"].append(recall)
    save_state(state)
    return recall


def list_recalls():
    return dashboard_data("manufacturer")["recalls"]


def list_inventory(role=None):
    state = load_state()
    if role is None:
        return state["inventory"]
    if role not in {"distributor", "retailer"}:
        raise ValidationError("Role must be distributor or retailer.")
    return [entry for entry in state["inventory"] if entry["role"] == role]


def transfer_batch(data):
    batch_id = _required_text(data, "batch_id", "Batch ID", max_length=64)
    retailer = _required_text(data, "retailer", "Retailer", max_length=120)
    quantity = _quantity(data)

    state = load_state()
    batch = next(
        (item for item in state["batches"] if item["batch_id"] == batch_id),
        None,
    )
    if batch is None:
        raise ValidationError("Batch not found.", 404)
    if batch["status"] == "recalled":
        raise ValidationError("Recalled batches cannot be transferred.", 409)

    distributor_stock = next(
        (
            entry for entry in state["inventory"]
            if entry["role"] == "distributor"
            and entry["batch_id"] == batch_id
        ),
        None,
    )
    if distributor_stock is None or distributor_stock["quantity"] < quantity:
        raise ValidationError("Insufficient distributor inventory.", 409)

    distributor_stock["quantity"] -= quantity
    retailer_stock = next(
        (
            entry for entry in state["inventory"]
            if entry["role"] == "retailer"
            and entry["batch_id"] == batch_id
            and entry["location"].casefold() == retailer.casefold()
        ),
        None,
    )
    if retailer_stock is None:
        retailer_stock = {
            "role": "retailer",
            "location": retailer,
            "batch_id": batch_id,
            "quantity": 0,
        }
        state["inventory"].append(retailer_stock)
    retailer_stock["quantity"] += quantity

    transfer = {
        "transfer_id": "TRF-{}".format(uuid4().hex[:12].upper()),
        "batch_id": batch_id,
        "retailer": retailer_stock["location"],
        "quantity": quantity,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    state["transfers"].append(transfer)
    save_state(state)
    return transfer


def acknowledge_recall(recall_id, data):
    role = _required_text(data, "role", "Portal role", max_length=20).lower()
    if role not in {"distributor", "retailer"}:
        raise ValidationError("Only distributors and retailers can acknowledge recalls.")
    stakeholder = _required_text(
        data,
        "stakeholder",
        "Organization name",
        max_length=120,
    )

    state = load_state()
    recall = next(
        (item for item in state["recalls"] if item["recall_id"] == recall_id),
        None,
    )
    if recall is None:
        raise ValidationError("Recall not found.", 404)
    if not any(
        item["role"] == role
        and item["location"].casefold() == stakeholder.casefold()
        and item["batch_id"] == recall["batch_id"]
        for item in state["inventory"]
    ):
        raise ValidationError(
            "This organization has no recorded inventory for the recalled batch.",
            403,
        )

    existing = next(
        (
            item for item in state["acknowledgements"]
            if item["recall_id"] == recall_id
            and item["role"] == role
            and item["stakeholder"].casefold() == stakeholder.casefold()
        ),
        None,
    )
    if existing is not None:
        return existing, False

    acknowledgement = {
        "recall_id": recall_id,
        "batch_id": recall["batch_id"],
        "role": role,
        "stakeholder": stakeholder,
        "acknowledged_at": datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        ),
    }
    state["acknowledgements"].append(acknowledgement)
    save_state(state)
    return acknowledgement, True
