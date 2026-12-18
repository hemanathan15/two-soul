import os
from datetime import timedelta
import click

from flask import Flask
from flask_migrate import Migrate
from dotenv import load_dotenv

from .extensions import db, login_manager, csrf
from .models import User


def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__)
    database_url = os.getenv("DATABASE_URL", "sqlite:///two_souls.db")
    if database_url.startswith("postgres://"):
        database_url = "postgresql://" + database_url[len("postgres://"):]
    if database_url.startswith("postgresql://"):
        database_url = "postgresql+psycopg://" + database_url[len("postgresql://"):]
    environment = os.getenv("FLASK_ENV", "development")
    secret_key = os.getenv("SECRET_KEY", "dev-only-change-me")
    if environment == "production" and (not secret_key or secret_key == "dev-only-change-me"):
        raise RuntimeError("SECRET_KEY must be set in production.")
    app.config.update(
        SECRET_KEY=secret_key,
        SQLALCHEMY_DATABASE_URI=database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=int(os.getenv("MAX_CONTENT_LENGTH", 104857600)),
        UPLOAD_FOLDER=os.path.join(app.root_path, "static", "uploads"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(days=7),
    )
    if test_config:
        app.config.update(test_config)
    if environment == "production":
        app.config.update(SESSION_COOKIE_SECURE=True)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    Migrate(app, db)

    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"

    from .auth import bp as auth_bp
    from .admin import bp as admin_bp
    from .public import bp as public_bp
    from .memories import bp as memories_bp
    from .personal import bp as personal_bp
    from .themes import bp as themes_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(public_bp)
    app.register_blueprint(memories_bp)
    app.register_blueprint(personal_bp)
    app.register_blueprint(themes_bp)

    from .theme_store import bp as theme_store_bp
    app.register_blueprint(theme_store_bp)

    @app.context_processor
    def active_store_theme():
        from flask_login import current_user
        from .models import UserTheme
        if not current_user.is_authenticated:
            return {"store_theme_config": None}
        selection = UserTheme.query.filter_by(user_id=current_user.id).order_by(UserTheme.selected_at.desc()).first()
        if not selection or not selection.theme or not selection.theme.is_active:
            return {"store_theme_config": None, "store_theme_slug": None, "animation_settings": {}}
        config = dict(selection.theme.configuration or {})
        custom = selection.custom_settings or {}
        config.update(custom)
        animation_settings = {key: custom[key] for key in ("animationsEnabled","landingStyle","loaderStyle","animationSpeed","particlesEnabled") if key in custom}
        return {"store_theme_config": config, "store_theme_slug": selection.theme.theme_slug, "animation_settings": animation_settings}

    @app.cli.command("create-admin")
    @click.option("--email", help="Email for the first administrator.")
    def create_admin(email):
        import getpass
        if User.query.filter_by(role="admin").first():
            print("Initial setup is disabled because an administrator already exists.")
            return
        email = (email or input("Admin email: ").strip()).strip().lower()
        if not email or "@" not in email:
            print("A valid administrator email is required.")
            return
        if User.query.filter_by(email=email).first():
            print("A user with that email already exists.")
            return
        name = input("Name [Administrator]: ").strip() or "Administrator"
        password = getpass.getpass("Password: ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Passwords do not match.")
            return
        if len(password) < 12 or len(password) > 128:
            print("Password must be 12 to 128 characters.")
            return
        user = User(name=name, email=email, role="admin")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        print("Initial administrator created.")

    return app
