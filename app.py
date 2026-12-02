import logging
import os

from flask import Flask

from config import Config
from routes.api import api
from routes.main import main
from routes.portals import portals


def create_app(config_object=Config):
    application = Flask(__name__)
    application.config.from_object(config_object)
    application.json.sort_keys = False

    application.register_blueprint(main)
    application.register_blueprint(portals)
    application.register_blueprint(api)
    logging.basicConfig(level=application.config["LOG_LEVEL"])
    return application


app = create_app()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", app.config["PORT"])),
        debug=app.config["DEBUG"],
    )
