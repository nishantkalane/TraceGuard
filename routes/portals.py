from flask import Blueprint, abort, render_template, request

from services.traceability import dashboard_data, verify_batch

portals = Blueprint("portals", __name__)

PORTAL_INFO = {
    "manufacturer": {
        "title": "Manufacturer Portal",
        "description": "Manage products, batches and product recalls.",
    },
    "distributor": {
        "title": "Distributor Portal",
        "description": "Manage received inventory and retailer transfers.",
    },
    "retailer": {
        "title": "Retailer Portal",
        "description": "Track inventory, verify batches and acknowledge recalls.",
    },
    "customer": {
        "title": "Customer Portal",
        "description": "Check product information and current recall notices.",
    },
}


@portals.get("/portal/<role>")
def portal(role):
    normalized_role = role.lower()
    selected_portal = PORTAL_INFO.get(normalized_role)
    if selected_portal is None:
        abort(404)

    verification = None
    batch_id = request.args.get("batch_id", "").strip()
    if normalized_role == "customer" and batch_id:
        verification = verify_batch(batch_id)

    return render_template(
        "portal.html",
        portal=selected_portal,
        role=normalized_role,
        dashboard=dashboard_data(normalized_role),
        verification=verification,
        searched_batch_id=batch_id,
    )
