
import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()


def create_app(config_name="development"):
    app = Flask(__name__)

    # Determine application environment
    env_name = os.environ.get(
        "APP_ENV", config_name
    ).strip().lower()

    app.config["ENV_NAME"] = env_name

    # Read environment variables
    database_url = os.environ.get("DATABASE_URL", "").strip()
    secret_key = os.environ.get("SECRET_KEY", "").strip()

    # Require secure configuration in production
    if env_name == "production":
        if not database_url:
            raise RuntimeError(
                "DATABASE_URL is required in production."
            )

        if not secret_key or secret_key == "development-only-secret-key":
            raise RuntimeError(
                "A production SECRET_KEY is required."
            )

    # Normalize PostgreSQL connection strings
    if database_url.startswith("postgres://"):
        database_url = database_url.replace(
            "postgres://", "postgresql+psycopg://", 1
        )

    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://", "postgresql+psycopg://", 1
        )

    # Prevent SQLite fallback in production
    if env_name == "production":
        if not database_url.startswith("postgresql+psycopg://"):
            raise RuntimeError(
                "Production requires a PostgreSQL database."
            )

    # Application configuration
    app.config["SECRET_KEY"] = (
        secret_key or "development-only-secret-key"
    )

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        database_url or "sqlite:///dev.db"
    )

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["JWT_LIFETIME_SECONDS"] = 3600

    os.makedirs(app.instance_path, exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Safe startup diagnostics
    with app.app_context():
        print(
            f"Application environment: {env_name}",
            flush=True
        )
        print(
            f"Database engine: {db.engine.dialect.name}",
            flush=True
        )
        print(
            f"Database host: {db.engine.url.host or 'local'}",
            flush=True
        )

    # Import models and blueprints
    from . import models
    from .auth import auth_bp
    from .routes import main_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(main_bp)

    return app
