
import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()


def create_app(config_name="development"):
    app = Flask(__name__)

    app.config["ENV_NAME"] = config_name

    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY", "development-only-secret-key"
    )

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///dev.db"
    )

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["JWT_LIFETIME_SECONDS"] = 3600

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)

    from . import models
    from .auth import auth_bp
    from .routes import main_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(main_bp)

    return app
