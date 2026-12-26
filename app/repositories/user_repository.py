from typing import Any

from werkzeug.security import check_password_hash, generate_password_hash

from app.database import (
    ci_eq,
    execute,
    get_db,
    get_integrity_errors,
    insert_returning_id,
    is_postgres,
    placeholder,
)


class DuplicateUserError(Exception):
    """Raised when username or email already exists."""

    def __init__(self, field: str, message: str) -> None:
        super().__init__(message)
        self.field = field
        self.message = message


def _translate_user_integrity_error(exc: BaseException) -> DuplicateUserError | None:
    detail = str(exc).lower()
    if "username" in detail:
        return DuplicateUserError("username", "A user with this username already exists.")
    if "email" in detail:
        return DuplicateUserError("email", "A user with this email already exists.")
    return None


def create_user(
    username: str,
    email: str,
    password: str,
    role: str = "viewer",
    is_active: bool = True,
) -> int:
    """Create a user with a securely hashed password and return the generated ID."""
    if role not in ("admin", "viewer"):
        raise ValueError("Role must be 'admin' or 'viewer'.")
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")

    db = get_db()
    ph = placeholder()
    active_val: Any = bool(is_active) if is_postgres() else (1 if is_active else 0)
    password_hash = generate_password_hash(password)

    sql = f"""
        INSERT INTO users (username, email, password_hash, role, is_active)
        VALUES ({ph}, {ph}, {ph}, {ph}, {ph})
    """
    try:
        user_id = insert_returning_id(
            sql,
            (username.strip(), email.strip().lower(), password_hash, role, active_val),
        )
        db.commit()
        return user_id
    except get_integrity_errors() as exc:
        db.rollback()
        translated = _translate_user_integrity_error(exc)
        if translated is not None:
            raise translated from exc
        raise


def get_user_by_id(user_id: int) -> Any | None:
    """Fetch a user by ID."""
    ph = placeholder()
    return execute(
        f"SELECT id, username, email, role, is_active, created_at, updated_at "
        f"FROM users WHERE id = {ph}",
        (user_id,),
    ).fetchone()


def get_user_for_login(identifier: str) -> Any | None:
    """Fetch a user (including password_hash) by username or email."""
    cleaned = identifier.strip()
    if not cleaned:
        return None
    sql = (
        f"SELECT id, username, email, password_hash, role, is_active "
        f"FROM users WHERE {ci_eq('username')} OR {ci_eq('email')} LIMIT 1"
    )
    return execute(sql, (cleaned, cleaned)).fetchone()


def verify_credentials(identifier: str, password: str) -> Any | None:
    """Return user record if credentials are valid and account is active, else None."""
    user = get_user_for_login(identifier)
    if user is None or not bool(user["is_active"]):
        return None
    if not check_password_hash(user["password_hash"], password):
        return None
    return user


def count_admins() -> int:
    """Return the number of active admin users."""
    if is_postgres():
        row = execute(
            "SELECT COUNT(*) AS total FROM users WHERE role = 'admin' AND is_active = TRUE"
        ).fetchone()
    else:
        row = execute(
            "SELECT COUNT(*) AS total FROM users WHERE role = 'admin' AND is_active = 1"
        ).fetchone()
    return int(row["total"]) if row else 0
