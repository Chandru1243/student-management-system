from datetime import timedelta
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INSECURE_DEV_SECRETS = {
    "",
    "dev-secret-key-change-in-production",
    "replace-with-a-long-random-secret-key",
    "change-me",
    "secret",
}


def normalize_database_url(url: str | None) -> str | None:
    """Normalize legacy postgres:// URLs to postgresql:// for psycopg3."""
    if not url:
        return None
    cleaned = url.strip()
    if not cleaned:
        return None
    if cleaned.startswith("postgres://"):
        return "postgresql://" + cleaned[len("postgres://") :]
    return cleaned


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    """Base configuration shared across environments."""

    SECRET_KEY = "dev-secret-key-change-in-production"
    DATABASE_PATH = str(BASE_DIR / "instance" / "students.db")
    DATABASE_URL: str | None = None
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
    ITEMS_PER_PAGE = 10
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    AUTO_MIGRATE = True


class DevelopmentConfig(Config):
    """Configuration for local development."""

    DEBUG = True


class TestingConfig(Config):
    """Configuration for automated pytest runs."""

    TESTING = True
    DEBUG = False
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_SECURE = False


class ProductionConfig(Config):
    """Hardened configuration for production deployments (e.g. Render)."""

    DEBUG = False
    TESTING = False
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = True
    PREFERRED_URL_SCHEME = "https"


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def apply_runtime_env_config(app, env_name: str, test_config: dict | None = None) -> None:
    """Apply environment variables after load_dotenv() and validate production settings."""
    if not test_config or "SECRET_KEY" not in test_config:
        env_secret = os.environ.get("SECRET_KEY")
        if env_secret is not None:
            app.config["SECRET_KEY"] = env_secret.strip()

    if not test_config or "DATABASE_PATH" not in test_config:
        env_db_path = os.environ.get("DATABASE_PATH")
        if env_db_path and env_db_path.strip():
            app.config["DATABASE_PATH"] = env_db_path.strip()

    if not test_config or "DATABASE_URL" not in test_config:
        app.config["DATABASE_URL"] = normalize_database_url(os.environ.get("DATABASE_URL"))
    else:
        app.config["DATABASE_URL"] = normalize_database_url(test_config.get("DATABASE_URL"))

    if not test_config or "SESSION_COOKIE_SECURE" not in test_config:
        default_secure = env_name == "production"
        app.config["SESSION_COOKIE_SECURE"] = _env_bool(
            "SESSION_COOKIE_SECURE", default_secure
        )

    if not test_config or "AUTO_MIGRATE" not in test_config:
        app.config["AUTO_MIGRATE"] = _env_bool("AUTO_MIGRATE", True)

    app.config["ADMIN_USERNAME"] = (os.environ.get("ADMIN_USERNAME") or "").strip()
    app.config["ADMIN_EMAIL"] = (os.environ.get("ADMIN_EMAIL") or "").strip().lower()
    app.config["ADMIN_PASSWORD"] = os.environ.get("ADMIN_PASSWORD") or ""

    if env_name == "production":
        secret = (app.config.get("SECRET_KEY") or "").strip()
        if secret in INSECURE_DEV_SECRETS or len(secret) < 16:
            raise RuntimeError(
                "SECRET_KEY must be set to a strong random value (at least 16 characters) "
                "when FLASK_ENV=production."
            )
        if not app.config.get("DATABASE_URL"):
            app.logger.warning(
                "DATABASE_URL is not set in production mode. Falling back to local SQLite "
                "(not recommended on ephemeral cloud filesystems such as Render)."
            )
