import os

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()


def create_app():
    app = Flask(__name__)
    
    app.config["JWT_SECRET"] = os.environ.get("JWT_SECRET")
    app.config["JWT_ALG"] = "HS256"
    app.config["JWT_LIFETIME_SECONDS"] = 3600
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///dev.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)
    migrate.init_app(app, db)

    # Import models so SQLAlchemy registers them
    from . import models

    # Import and register routes
    from .routes import main_bp
    app.register_blueprint(main_bp)

    return app
