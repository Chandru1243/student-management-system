from datetime import date, timedelta

from app.validators import validate_student_form
from tests.conftest import make_sample_student


def test_valid_student_form_normalizes_values():
    raw = make_sample_student(
        roll_number="  cs-2026-101  ",
        full_name="  Priya   Nair  ",
        email="  Priya.Nair@Example.EDU  ",
        year_of_study="3",
    )
    cleaned, errors = validate_student_form(raw)

    assert errors == {}
    assert cleaned["roll_number"] == "CS-2026-101"
    assert cleaned["full_name"] == "Priya Nair"
    assert cleaned["email"] == "priya.nair@example.edu"
    assert cleaned["year_of_study"] == 3


def test_missing_required_fields_return_errors():
    _, errors = validate_student_form({})
    for field in (
        "roll_number",
        "full_name",
        "email",
        "phone",
        "gender",
        "date_of_birth",
        "department",
        "course",
        "year_of_study",
        "address",
        "enrollment_date",
    ):
        assert field in errors


def test_invalid_email_and_phone_and_roll_number():
    raw = make_sample_student(
        roll_number="bad roll!",
        email="not-an-email",
        phone="123",
    )
    _, errors = validate_student_form(raw)
    assert "roll_number" in errors
    assert "email" in errors
    assert "phone" in errors


def test_invalid_dates_and_age_rules():
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    raw_future = make_sample_student(date_of_birth=tomorrow, enrollment_date=tomorrow)
    _, errors_future = validate_student_form(raw_future)
    assert "date_of_birth" in errors_future
    assert "enrollment_date" in errors_future

    raw_order = make_sample_student(
        date_of_birth="2005-06-01",
        enrollment_date="2004-06-01",
    )
    _, errors_order = validate_student_form(raw_order)
    assert "enrollment_date" in errors_order

    too_young = (date.today() - timedelta(days=365 * 5)).isoformat()
    raw_young = make_sample_student(date_of_birth=too_young)
    _, errors_young = validate_student_form(raw_young)
    assert "date_of_birth" in errors_young


def test_invalid_year_gender_status_and_address():
    raw = make_sample_student(
        year_of_study="9",
        gender="Unknown",
        status="Archived",
        address="Hi",
    )
    _, errors = validate_student_form(raw)
    assert "year_of_study" in errors
    assert "gender" in errors
    assert "status" in errors
    assert "address" in errors
