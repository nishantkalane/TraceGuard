import socket
from urllib.error import URLError
from urllib.request import Request, urlopen

from flask import Blueprint, current_app, render_template

main = Blueprint("main", __name__)


def _ec2_instance_id():
    token_request = Request(
        "http://169.254.169.254/latest/api/token",
        method="PUT",
        headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"},
    )
    try:
        with urlopen(token_request, timeout=0.3) as response:
            token = response.read().decode("utf-8")
        if not token:
            return None

        instance_request = Request(
            "http://169.254.169.254/latest/meta-data/instance-id",
            headers={"X-aws-ec2-metadata-token": token},
        )
        with urlopen(instance_request, timeout=0.3) as response:
            instance_id = response.read().decode("utf-8").strip()
        return instance_id or None
    except (OSError, TimeoutError, URLError, ValueError):
        return None


@main.get("/")
def home():
    return render_template("index.html")


@main.get("/health")
def health():
    return {"status": "healthy", "application": current_app.config["APP_NAME"]}, 200


@main.get("/whoami")
def whoami():
    instance_id = _ec2_instance_id()
    hostname = socket.gethostname()
    return {
        "application": current_app.config["APP_NAME"],
        "hostname": hostname,
        "instance_label": (
            current_app.config["INSTANCE_LABEL"] or instance_id or "local"
        ),
        "instance_id": instance_id or "local",
    }, 200
