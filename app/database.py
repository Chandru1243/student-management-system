import sqlite3
from pathlib import Path
from typing import Any

import click
from flask import current_app, g
from flask.cli import with_appcontext

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:  # pragma: no cover - optional only if package removed
    psycopg = None
    dict_row = None


def is_postgres(app=None) -> bool:
    """Return True when the active app is configured to use PostgreSQL."""
    target = app if app is not None else current_app
    db_url = (target.config.get("DATABASE_URL") or "").strip().lower()
    return db_url.startswith("postgresql://") or db_url.startswith("postgres://")


def get_backend_name(app=None) -> str:
    """Return the active database backend name ('postgresql' or 'sqlite')."""
    return "postgresql" if is_postgres(app) else "sqlite"


def placeholder() -> str:
    """Return the parameter placeholder for the active SQL backend."""
    return "%s" if is_postgres() else "?"


def ci_eq(column: str) -> str:
    """Return a case-insensitive equality predicate for the active backend."""
    if is_postgres():
        return f"LOWER({column}) = LOWER(%s)"
    return f"{column} = ?"


def ci_like(column: str) -> str:
    """Return a case-insensitive LIKE predicate for the active backend."""
    if is_postgres():
        return f"{column} ILIKE %s"
    return f"{column} LIKE ? COLLATE NOCASE"


def get_db_exceptions() -> tuple[type[BaseException], ...]:
    """Return database exception base classes for the installed drivers."""
    excs: list[type[BaseException]] = [sqlite3.Error]
    if psycopg is not None:
        excs.append(psycopg.Error)
    return tuple(excs)


def get_integrity_errors() -> tuple[type[BaseException], ...]:
    """Return IntegrityError classes for the installed drivers."""
    excs: list[type[BaseException]] = [sqlite3.IntegrityError]
    if psycopg is not None:
        excs.append(psycopg.errors.IntegrityError)
    return tuple(excs)


def get_db() -> Any:
    """Return a request-scoped database connection (PostgreSQL or SQLite)."""
    if "db" not in g:
        if is_postgres():
            if psycopg is None:
                raise RuntimeError(
                    "DATABASE_URL is configured for PostgreSQL, but 'psycopg' is not installed."
                )
            db_url = current_app.config["DATABASE_URL"]
            g.db = psycopg.connect(db_url, row_factory=dict_row, connect_timeout=10)
            g.db_backend = "postgresql"
        else:
            db_path = Path(current_app.config["DATABASE_PATH"])
            db_path.parent.mkdir(parents=True, exist_ok=True)
            connection = sqlite3.connect(
                str(db_path),
                timeout=10.0,
                detect_types=sqlite3.PARSE_DECLTYPES,
            )
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON;")
            g.db = connection
            g.db_backend = "sqlite"
    return g.db


def close_db(exception: BaseException | None = None) -> None:
    """Close the request-scoped database connection if open."""
    db = g.pop("db", None)
    g.pop("db_backend", None)
    if db is not None:
        db.close()


def execute(sql: str, params: tuple[Any, ...] | list[Any] = ()) -> Any:
    """Execute a parameterized query on the active backend."""
    db = get_db()
    if is_postgres():
        cur = db.cursor()
        cur.execute(sql, params)
        return cur
    return db.execute(sql, params)


def insert_returning_id(sql: str, params: tuple[Any, ...] | list[Any]) -> int:
    """Execute an INSERT statement and return the newly generated primary key ID."""
    db = get_db()
    if is_postgres():
        with db.cursor() as cur:
            cur.execute(f"{sql.rstrip().rstrip(';')} RETURNING id", params)
            row = cur.fetchone()
            return int(row["id"])
    cur = db.execute(sql, params)
    return int(cur.lastrowid)


def check_db_health() -> tuple[bool, str]:
    """Run a lightweight connectivity check against the active database."""
    try:
        cur = execute("SELECT 1 AS ok")
        row = cur.fetchone()
        return (row is not None), get_backend_name()
    except get_db_exceptions() as exc:
        current_app.logger.error("Database health check failed: %s", exc)
        return False, get_backend_name()


def _migrations_dir() -> Path:
    folder = "postgres" if is_postgres() else "sqlite"
    return Path(current_app.root_path) / "migrations" / folder


def _ensure_migrations_table(db: Any) -> None:
    if is_postgres():
        with db.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version    TEXT PRIMARY KEY,
                    applied_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
    else:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version    TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
    db.commit()


def get_migration_status() -> dict[str, list[str]]:
    """Return applied and pending migration filenames for the active backend."""
    db = get_db()
    _ensure_migrations_table(db)

    applied_rows = execute(
        "SELECT version FROM schema_migrations ORDER BY version ASC"
    ).fetchall()
    applied = [row["version"] for row in applied_rows]
    applied_set = set(applied)

    migrations_path = _migrations_dir()
    available = sorted(p.name for p in migrations_path.glob("*.sql"))
    pending = [name for name in available if name not in applied_set]
    return {"applied": applied, "pending": pending}


def run_migrations() -> list[str]:
    """Apply all pending versioned SQL migrations in filename order."""
    db = get_db()
    _ensure_migrations_table(db)
    status = get_migration_status()
    migrations_path = _migrations_dir()
    newly_applied: list[str] = []
    ph = placeholder()

    for filename in status["pending"]:
        sql_text = (migrations_path / filename).read_text(encoding="utf-8")
        try:
            if is_postgres():
                with db.cursor() as cur:
                    cur.execute(sql_text)
                    cur.execute(
                        f"INSERT INTO schema_migrations (version) VALUES ({ph})",
                        (filename,),
                    )
            else:
                # executescript commits implicitly, so run statements inside one transaction
                statements = [s.strip() for s in sql_text.split(";") if s.strip()]
                for stmt in statements:
                    db.execute(stmt)
                db.execute(
                    f"INSERT INTO schema_migrations (version) VALUES ({ph})",
                    (filename,),
                )
            db.commit()
            newly_applied.append(filename)
        except Exception:
            db.rollback()
            raise

    return newly_applied


def init_db() -> None:
    """Backward-compatible wrapper that ensures all database migrations are applied."""
    run_migrations()


@click.command("init-db")
@with_appcontext
def init_db_command() -> None:
    """Initialize database tables by running all pending migrations."""
    applied = run_migrations()
    backend = get_backend_name()
    if applied:
        click.echo(f"Initialized {backend} database (applied: {', '.join(applied)}).")
    else:
        click.echo(f"Initialized {backend} database (already up to date).")


@click.command("db-upgrade")
@with_appcontext
def db_upgrade_command() -> None:
    """Apply all pending database migrations."""
    applied = run_migrations()
    backend = get_backend_name()
    if applied:
        click.echo(f"[{backend}] Applied migrations: {', '.join(applied)}")
    else:
        click.echo(f"[{backend}] Database schema is already up to date.")


@click.command("db-status")
@with_appcontext
def db_status_command() -> None:
    """Display applied and pending database migrations."""
    status = get_migration_status()
    backend = get_backend_name()
    click.echo(f"Database backend: {backend}")
    click.echo(f"Applied ({len(status['applied'])}): {', '.join(status['applied']) or 'none'}")
    click.echo(f"Pending ({len(status['pending'])}): {', '.join(status['pending']) or 'none'}")


def init_app(app) -> None:
    """Register database teardown hook and CLI commands with the Flask app."""
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(db_upgrade_command)
    app.cli.add_command(db_status_command)
