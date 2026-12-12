import os
from pathlib import Path
from urllib.parse import quote_plus

import click
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template
from flask_jwt_extended import JWTManager
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

db = SQLAlchemy()
jwt = JWTManager()


def _database_uri():
    explicit_uri = os.getenv("DATABASE_URL")
    if explicit_uri:
        return explicit_uri

    username = os.getenv("MYSQL_USER")
    password = os.getenv("MYSQL_PASSWORD")
    database = os.getenv("MYSQL_DATABASE")
    if not username or not password or not database:
        return None

    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = os.getenv("MYSQL_PORT", "3306")
    return (
        f"mysql+pymysql://{quote_plus(username)}:{quote_plus(password)}"
        f"@{host}:{port}/{quote_plus(database)}?charset=utf8mb4"
    )


def create_app(test_config=None):
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY"),
        JWT_SECRET_KEY=os.getenv("JWT_SECRET_KEY"),
        ADMIN_ACCESS_CODE=os.getenv("ADMIN_ACCESS_CODE"),
        SMTP_HOST=os.getenv("SMTP_HOST", "smtp.gmail.com"),
        SMTP_PORT=os.getenv("SMTP_PORT", "587"),
        SMTP_USERNAME=os.getenv("SMTP_USERNAME"),
        SMTP_PASSWORD=os.getenv("SMTP_PASSWORD"),
        SMTP_FROM=os.getenv("SMTP_FROM") or os.getenv("SMTP_USERNAME"),
        CEO_CONTACT_EMAIL=os.getenv(
            "CEO_CONTACT_EMAIL", "nikhilunikhil2004@gmail.com"
        ),
        JWT_ACCESS_TOKEN_EXPIRES=3600,
        SQLALCHEMY_DATABASE_URI=_database_uri(),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        JSON_SORT_KEYS=False,
    )
    if test_config:
        app.config.update(test_config)

    required_settings = ("SECRET_KEY", "JWT_SECRET_KEY", "SQLALCHEMY_DATABASE_URI")
    missing_settings = [
        setting
        for setting in required_settings
        if not app.config.get(setting)
    ]
    if missing_settings:
        raise RuntimeError(
            "Missing required configuration: "
            + ", ".join(missing_settings)
            + ". Copy .env.example to .env and provide the values."
        )
    short_secrets = [
        setting
        for setting in ("SECRET_KEY", "JWT_SECRET_KEY")
        if len(app.config[setting]) < 32
    ]
    if short_secrets:
        raise RuntimeError(
            "SECRET_KEY and JWT_SECRET_KEY must each be at least 32 characters."
        )

    db.init_app(app)
    jwt.init_app(app)

    from app.routes.auth import auth_bp
    from app.routes.admin import admin_bp
    from app.routes.bookings import bookings_bp
    from app.routes.contact import contact_bp
    from app.routes.events import events_bp
    from app.routes.profiles import profiles_bp
    from app.routes.web import web_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(bookings_bp)
    app.register_blueprint(contact_bp)
    app.register_blueprint(profiles_bp)
    app.register_blueprint(web_bp)

    @jwt.unauthorized_loader
    def missing_token(_reason):
        return jsonify(error="unauthorized", message="Authentication is required."), 401

    @jwt.invalid_token_loader
    def invalid_token(_reason):
        return jsonify(error="unauthorized", message="The access token is invalid."), 401

    @jwt.expired_token_loader
    def expired_token(_jwt_header, _jwt_payload):
        return jsonify(error="unauthorized", message="The access token has expired."), 401

    @app.cli.command("init-db")
    def init_db():
        """Create the configured database tables."""
        db.create_all()
        click.echo("Database tables created.")

    @app.cli.command("create-admin")
    @click.option("--name", prompt="Administrator name")
    @click.option("--email", prompt="Administrator email")
    @click.password_option(confirmation_prompt=True)
    def create_admin(name, email, password):
        """Create an administrator without exposing credentials in shell history."""
        from app.models import User

        email = email.strip().lower()
        if len(password) < 8:
            raise click.ClickException("Password must contain at least 8 characters.")
        if User.query.filter_by(email=email).first():
            raise click.ClickException("An account with that email already exists.")

        administrator = User(
            name=name.strip(),
            email=email,
            password_hash=generate_password_hash(password),
            role="admin",
        )
        db.session.add(administrator)
        try:
            db.session.commit()
        except IntegrityError as error:
            db.session.rollback()
            raise click.ClickException("Unable to create the administrator account.") from error
        click.echo(f"Administrator account created for {email}.")

    @app.cli.command("seed-demo-events")
    def seed_demo_events():
        """Add a varied set of upcoming events for local demonstration."""
        from app.demo_data import add_demo_events

        try:
            added, updated = add_demo_events()
        except IntegrityError as error:
            db.session.rollback()
            raise click.ClickException("Unable to seed demo events.") from error
        click.echo(
            f"Added {added} demo events; updated {updated} demo event details."
        )

    return app
