from flask import Flask, abort, render_template
from config import Config

app = Flask(__name__)

app.config.from_object(Config)

PORTALS = {
    "manufacturer": {
        "title": "Manufacturer Portal",
        "description": "Manage products, batches and product recalls.",
    },
    "distributor": {
        "title": "Distributor Portal",
        "description": "Manage shipments, received stock and inventory.",
    },
    "retailer": {
        "title": "Retailer Portal",
        "description": "Track inventory, sales and recall instructions.",
    },
    "customer": {
        "title": "Customer Portal",
        "description": "Verify products and check batch recall status.",
    },
}


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/portal/<role>")
def portal(role):
    normalized_role = role.lower()
    selected_portal = PORTALS.get(normalized_role)

    if selected_portal is None:
        abort(404)

    return render_template(
        "portal.html",
        portal=selected_portal,
        role=normalized_role,
    )


if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])