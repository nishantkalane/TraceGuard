from flask import Flask, render_template
from config import Config

app = Flask(__name__)

# Load application configuration
app.config.from_object(Config)


@app.route("/")
def home():
    return render_template("index.html")
@app.route("/portal/<role>")
def portal(role):

    portal_details = {
        "manufacturer": {
            "title": "Manufacturer Portal",
            "description": "Manage products, batches and product recalls."
        },
        "distributor": {
            "title": "Distributor Portal",
            "description": "Manage shipments, received stock and inventory."
        },
        "retailer": {
            "title": "Retailer Portal",
            "description": "Track inventory, sales and recall instructions."
        },
        "customer": {
            "title": "Customer Portal",
            "description": "Verify products and check batch recall status."
        }
    }

    selected_portal = portal_details.get(role.lower())

    if selected_portal is None:
        return "Portal not found", 404

    return render_template(
    "portal.html",
    portal=selected_portal,
    role=role.lower()
)

if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])