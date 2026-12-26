from functools import wraps
from urllib.parse import urlsplit

import click
from flask import abort, current_app, flash, g, redirect, request, session, url_for
from flask.cli import with_appcontext

from app.repositories import user_repository
from app.repositories.user_repository import DuplicateUserError


def is_safe_redirect_url(target: str | None) -> bool:
    """Allow only relative internal redirect paths to prevent open redirects."""
    if not target:
        return False
    parts = urlsplit(target)
    return not parts.scheme and not parts.netloc and target.startswith("/") and not target.startswith("//")


def load_current_user() -> None:
    """Load the logged-in user from the database on each request."""
    user_id = session.get("user_id")
    if user_id is None:
        g.current_user = None
        return

    user = user_repository.get_user_by_id(int(user_id))
    if user is None or not bool(user["is_active"]):
        session.clear()
        g.current_user = None
        return

    g.current_user = user


def login_required(view):
    """Require an authenticated user to access a route."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if getattr(g, "current_user", None) is None:
            flash("Please sign in to access this page.", "warning")
            return redirect(url_for("auth.login", next=request.full_path if request.query_string else request.path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    """Require an authenticated admin user to access student records."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        user = getattr(g, "current_user", None)
        if user is None:
            flash("Admin sign-in is required to access student records.", "warning")
            return redirect(url_for("auth.login", next=request.full_path if request.query_string else request.path))
        if user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def bootstrap_admin_from_env() -> bool:
    """Idempotently create an initial admin user from env vars if none matches yet.

    Returns True if a new admin user was created. Never uses hardcoded passwords.
    """
    username = (current_app.config.get("ADMIN_USERNAME") or "").strip()
    email = (current_app.config.get("ADMIN_EMAIL") or "").strip().lower()
    password = current_app.config.get("ADMIN_PASSWORD") or ""

    if not (username and email and password):
        return False

    existing = user_repository.get_user_for_login(username) or user_repository.get_user_for_login(email)
    if existing is not None:
        return False

    if len(password) < 8:
        current_app.logger.warning(
            "ADMIN_PASSWORD is shorter than 8 characters; skipping admin bootstrap."
        )
        return False

    user_repository.create_user(
        username=username,
        email=email,
        password=password,
        role="admin",
        is_active=True,
    )
    current_app.logger.info("Bootstrapped initial admin user '%s'.", username)
    return True


@click.command("create-admin")
@click.option("--username", prompt=True, help="Admin username.")
@click.option("--email", prompt=True, help="Admin email address.")
@click.option(
    "--password",
    prompt=True,
    hide_input=True,
    confirmation_prompt=True,
    help="Admin password (minimum 8 characters).",
)
@with_appcontext
def create_admin_command(username: str, email: str, password: str) -> None:
    """Create a new administrator account interactively or via options."""
    try:
        user_id = user_repository.create_user(
            username=username,
            email=email,
            password=password,
            role="admin",
            is_active=True,
        )
        click.echo(f"Created admin user '{username}' (ID: {user_id}).")
    except (DuplicateUserError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc


@click.command("bootstrap-admin")
@with_appcontext
def bootstrap_admin_command() -> None:
    """Create an admin account from ADMIN_USERNAME, ADMIN_EMAIL, and ADMIN_PASSWORD if set."""
    created = bootstrap_admin_from_env()
    if created:
        click.echo("Initial admin account created from environment variables.")
    else:
        click.echo("Admin bootstrap skipped (already exists or env vars not configured).")


def init_auth(app) -> None:
    """Attach auth request loader, template context, and CLI commands."""
    app.before_request(load_current_user)
    app.cli.add_command(create_admin_command)
    app.cli.add_command(bootstrap_admin_command)
