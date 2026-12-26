import pytest

from app import create_app
from app.repositories import user_repository

ADMIN_USERNAME = "test_admin"
ADMIN_EMAIL = "admin@test.example.edu"
ADMIN_PASSWORD = "StrongTestPassword!123"

VIEWER_USERNAME = "test_viewer"
VIEWER_EMAIL = "viewer@test.example.edu"
VIEWER_PASSWORD = "ViewerPassword!123"


def make_sample_student(**overrides):
    data = {
        "roll_number": "CS-2026-001",
        "full_name": "Aarav Sharma",
        "email": "aarav@example.edu",
        "phone": "+91 9876543210",
        "gender": "Male",
        "date_of_birth": "2004-05-15",
        "department": "Computer Science",
        "course": "B.Tech CSE",
        "year_of_study": 2,
        "address": "123 College Road, Bengaluru",
        "enrollment_date": "2025-08-01",
        "status": "Active",
    }
    data.update(overrides)
    return data


@pytest.fixture()
def app(tmp_path):
    db_file = tmp_path / "test_students.db"
    application = create_app(
        config_name="testing",
        test_config={
            "DATABASE_PATH": str(db_file),
            "DATABASE_URL": None,
            "SECRET_KEY": "test-secret-key-at-least-16-chars",
            "WTF_CSRF_ENABLED": False,
        },
    )
    with application.app_context():
        user_repository.create_user(
            username=ADMIN_USERNAME,
            email=ADMIN_EMAIL,
            password=ADMIN_PASSWORD,
            role="admin",
        )
        user_repository.create_user(
            username=VIEWER_USERNAME,
            email=VIEWER_EMAIL,
            password=VIEWER_PASSWORD,
            role="viewer",
        )
    yield application


@pytest.fixture()
def csrf_app(tmp_path):
    db_file = tmp_path / "test_csrf_students.db"
    application = create_app(
        config_name="testing",
        test_config={
            "DATABASE_PATH": str(db_file),
            "DATABASE_URL": None,
            "SECRET_KEY": "test-csrf-secret-at-least-16-chars",
            "WTF_CSRF_ENABLED": True,
        },
    )
    with application.app_context():
        user_repository.create_user(
            username=ADMIN_USERNAME,
            email=ADMIN_EMAIL,
            password=ADMIN_PASSWORD,
            role="admin",
        )
    yield application


@pytest.fixture()
def anon_client(app):
    return app.test_client()


@pytest.fixture()
def client(app):
    """Authenticated admin test client for CRUD and dashboard tests."""
    test_client = app.test_client()
    test_client.post(
        "/auth/login",
        data={"identifier": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
        follow_redirects=True,
    )
    return test_client


@pytest.fixture()
def viewer_client(app):
    """Authenticated non-admin viewer test client for RBAC tests."""
    test_client = app.test_client()
    test_client.post(
        "/auth/login",
        data={"identifier": VIEWER_USERNAME, "password": VIEWER_PASSWORD},
        follow_redirects=True,
    )
    return test_client


@pytest.fixture()
def runner(app):
    return app.test_cli_runner()
