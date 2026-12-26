import os
from datetime import datetime

from dotenv import load_dotenv
from flask import Flask, g
from flask_wtf.csrf import CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix

from app import auth, database
from app.config import CONFIG_MAP, apply_runtime_env_config
from app.errors import register_error_handlers

csrf = CSRFProtect()


def create_app(config_name: str | None = None, test_config: dict | None = None) -> Flask:
    """Application factory for the Student Management System."""
    load_dotenv()

    app = Flask(__name__, instance_relative_config=True)

    env_name = (config_name or os.environ.get("FLASK_ENV") or "development").strip().lower()
    config_class = CONFIG_MAP.get(env_name, CONFIG_MAP["development"])
    app.config.from_object(config_class)

    if test_config:
        app.config.update(test_config)

    apply_runtime_env_config(app, env_name, test_config=test_config)

    # Respect X-Forwarded-For / X-Forwarded-Proto behind Render's TLS reverse proxy
    if env_name == "production":
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    os.makedirs(app.instance_path, exist_ok=True)

    csrf.init_app(app)
    database.init_app(app)
    auth.init_auth(app)

    if app.config.get("AUTO_MIGRATE", True):
        with app.app_context():
            database.run_migrations()
            auth.bootstrap_admin_from_env()

    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.students import students_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(students_bp)

    register_error_handlers(app)

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if env_name == "production":
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response

    @app.context_processor
    def inject_globals():
        return {
            "current_year": datetime.now().year,
            "current_user": getattr(g, "current_user", None),
            "db_backend": "PostgreSQL" if database.is_postgres(app) else "SQLite",
        }

    return app
