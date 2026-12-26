import pytest

from app import create_app
from app.auth import is_safe_redirect_url
from app.config import normalize_database_url
from app.repositories import user_repository
from tests.conftest import ADMIN_PASSWORD, ADMIN_USERNAME, make_sample_student


def test_health_check_is_public_and_hides_pii(anon_client):
    resp = anon_client.get("/health")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["status"] == "ok"
    assert payload["database"] == "connected"
    assert payload["engine"] == "sqlite"
    assert "students" not in payload


def test_unauthenticated_users_cannot_access_or_modify_students(anon_client):
    for url in ("/", "/students/", "/students/add", "/students/1", "/students/1/edit"):
        resp = anon_client.get(url)
        assert resp.status_code == 302
        assert "/auth/login" in resp.headers["Location"]

    post_add = anon_client.post("/students/add", data=make_sample_student())
    assert post_add.status_code == 302
    assert "/auth/login" in post_add.headers["Location"]

    post_delete = anon_client.post("/students/1/delete")
    assert post_delete.status_code == 302
    assert "/auth/login" in post_delete.headers["Location"]


def test_non_admin_viewer_gets_403_on_protected_routes(viewer_client):
    assert viewer_client.get("/").status_code == 403
    assert viewer_client.get("/students/").status_code == 403
    assert viewer_client.get("/students/add").status_code == 403
    assert viewer_client.post("/students/add", data=make_sample_student()).status_code == 403


def test_login_logout_and_invalid_credentials(anon_client):
    bad_login = anon_client.post(
        "/auth/login",
        data={"identifier": ADMIN_USERNAME, "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401
    assert b"Invalid username/email or password." in bad_login.data

    good_login = anon_client.post(
        "/auth/login",
        data={"identifier": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
        follow_redirects=True,
    )
    assert good_login.status_code == 200
    assert b"Dashboard Overview" in good_login.data

    # Logout must be POST-only
    assert anon_client.get("/auth/logout").status_code == 405

    logout_resp = anon_client.post("/auth/logout", follow_redirects=True)
    assert logout_resp.status_code == 200
    assert b"signed out safely" in logout_resp.data

    # After logout, dashboard is protected again
    assert anon_client.get("/").status_code == 302


def test_open_redirect_protection():
    assert is_safe_redirect_url("/students/") is True
    assert is_safe_redirect_url("/students/?status=Active") is True
    assert is_safe_redirect_url("https://evil.example.com") is False
    assert is_safe_redirect_url("//evil.example.com") is False
    assert is_safe_redirect_url("") is False


def test_normalize_database_url():
    assert (
        normalize_database_url("postgres://user:pass@host:5432/db")
        == "postgresql://user:pass@host:5432/db"
    )
    assert (
        normalize_database_url("postgresql://user:pass@host:5432/db")
        == "postgresql://user:pass@host:5432/db"
    )
    assert normalize_database_url("   ") is None


def test_production_config_requires_strong_secret_key(tmp_path):
    db_file = tmp_path / "prod_test.db"

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app(
            config_name="production",
            test_config={
                "DATABASE_PATH": str(db_file),
                "DATABASE_URL": None,
                "SECRET_KEY": "dev-secret-key-change-in-production",
            },
        )

    prod_app = create_app(
        config_name="production",
        test_config={
            "DATABASE_PATH": str(db_file),
            "DATABASE_URL": None,
            "SECRET_KEY": "a-very-strong-random-production-secret-key-987654",
        },
    )
    assert prod_app.config["DEBUG"] is False
    assert prod_app.config["SESSION_COOKIE_SECURE"] is True
    assert prod_app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert prod_app.config["SESSION_COOKIE_SAMESITE"] == "Lax"

    resp = prod_app.test_client().get("/health")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert "Strict-Transport-Security" in resp.headers


def test_create_admin_and_bootstrap_cli(tmp_path, monkeypatch):
    db_file = tmp_path / "cli_admin.db"
    monkeypatch.setenv("ADMIN_USERNAME", "render_admin")
    monkeypatch.setenv("ADMIN_EMAIL", "render.admin@example.edu")
    monkeypatch.setenv("ADMIN_PASSWORD", "SuperSecureAdmin!2026")

    app = create_app(
        config_name="testing",
        test_config={
            "DATABASE_PATH": str(db_file),
            "DATABASE_URL": None,
            "SECRET_KEY": "cli-test-secret-key-at-least-16-chars",
        },
    )
    with app.app_context():
        assert user_repository.count_admins() == 1
        assert (
            user_repository.verify_credentials("render_admin", "SuperSecureAdmin!2026")
            is not None
        )

    runner = app.test_cli_runner()
    # Idempotent second call
    res = runner.invoke(args=["bootstrap-admin"])
    assert res.exit_code == 0
    assert "skipped" in res.output.lower()

    create_res = runner.invoke(
        args=[
            "create-admin",
            "--username",
            "second_admin",
            "--email",
            "second@example.edu",
            "--password",
            "AnotherStrong!99",
        ]
    )
    assert create_res.exit_code == 0
    assert "Created admin user 'second_admin'" in create_res.output
