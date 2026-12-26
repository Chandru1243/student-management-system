import pytest

from app.database import get_db
from app.repositories import student_repository
from app.repositories.student_repository import DuplicateStudentError
from tests.conftest import make_sample_student


def test_database_schema_and_indexes_initialized(app):
    with app.app_context():
        db = get_db()
        tables = {
            row["name"]
            for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert "students" in tables

        indexes = {
            row["name"]
            for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='index'"
            ).fetchall()
        }
        assert "idx_students_full_name" in indexes
        assert "idx_students_department" in indexes


def test_init_db_cli_command(runner):
    result = runner.invoke(args=["init-db"])
    assert result.exit_code == 0
    assert "Initialized sqlite database" in result.output


def test_db_migration_cli_commands(runner):
    upgrade_res = runner.invoke(args=["db-upgrade"])
    assert upgrade_res.exit_code == 0
    assert "sqlite" in upgrade_res.output.lower()

    status_res = runner.invoke(args=["db-status"])
    assert status_res.exit_code == 0
    assert "001_initial_students.sql" in status_res.output
    assert "002_create_users.sql" in status_res.output
    assert "Pending (0): none" in status_res.output


def test_crud_lifecycle_in_repository(app):
    with app.app_context():
        # Create
        student_id = student_repository.create_student(make_sample_student())
        assert student_id > 0

        # Read
        student = student_repository.get_student_by_id(student_id)
        assert student is not None
        assert student["full_name"] == "Aarav Sharma"
        assert student["roll_number"] == "CS-2026-001"

        # Update
        updated = student_repository.update_student(
            student_id,
            make_sample_student(
                full_name="Aarav K. Sharma",
                status="Inactive",
                year_of_study=3,
            ),
        )
        assert updated is True

        refreshed = student_repository.get_student_by_id(student_id)
        assert refreshed["full_name"] == "Aarav K. Sharma"
        assert refreshed["status"] == "Inactive"
        assert refreshed["year_of_study"] == 3

        # Delete
        deleted = student_repository.delete_student(student_id)
        assert deleted is True
        assert student_repository.get_student_by_id(student_id) is None
        assert student_repository.delete_student(student_id) is False


def test_duplicate_roll_and_email_constraints(app):
    with app.app_context():
        student_repository.create_student(make_sample_student())

        with pytest.raises(DuplicateStudentError) as roll_exc:
            student_repository.create_student(
                make_sample_student(
                    roll_number="cs-2026-001",  # case-insensitive duplicate
                    email="other@example.edu",
                )
            )
        assert roll_exc.value.field == "roll_number"

        with pytest.raises(DuplicateStudentError) as email_exc:
            student_repository.create_student(
                make_sample_student(
                    roll_number="CS-2026-999",
                    email="AARAV@EXAMPLE.EDU",  # case-insensitive duplicate
                )
            )
        assert email_exc.value.field == "email"


def test_search_filter_sort_and_dashboard_stats(app):
    with app.app_context():
        student_repository.create_student(
            make_sample_student(
                roll_number="CS-001",
                full_name="Zara Khan",
                email="zara@example.edu",
                department="Computer Science",
                course="B.Tech CSE",
                year_of_study=4,
                enrollment_date="2023-08-01",
                status="Active",
            )
        )
        student_repository.create_student(
            make_sample_student(
                roll_number="IT-001",
                full_name="Arjun Patel",
                email="arjun@example.edu",
                department="Information Technology",
                course="B.Tech IT",
                year_of_study=1,
                enrollment_date="2026-08-01",
                status="Inactive",
            )
        )
        student_repository.create_student(
            make_sample_student(
                roll_number="CS-002",
                full_name="Meera Joshi",
                email="meera@example.edu",
                department="Computer Science",
                course="MCA",
                year_of_study=2,
                enrollment_date="2025-08-01",
                status="Active",
            )
        )

        # Search by name, roll number, email
        assert student_repository.list_students(search="zara")["total"] == 1
        assert student_repository.list_students(search="IT-001")["total"] == 1
        assert student_repository.list_students(search="meera@example")["total"] == 1

        # SQL injection attempt treated purely as literal text
        assert student_repository.list_students(search="' OR '1'='1")["total"] == 0

        # Filters
        cs_only = student_repository.list_students(department="Computer Science")
        assert cs_only["total"] == 2

        mca_only = student_repository.list_students(course="MCA")
        assert mca_only["total"] == 1

        inactive_only = student_repository.list_students(status="Inactive")
        assert inactive_only["total"] == 1

        # Sorting & invalid sort fallback
        by_name = student_repository.list_students(sort="name_asc")["items"]
        assert [row["full_name"] for row in by_name] == [
            "Arjun Patel",
            "Meera Joshi",
            "Zara Khan",
        ]
        fallback = student_repository.list_students(sort="DROP TABLE students;")["total"]
        assert fallback == 3

        # Dashboard stats
        stats = student_repository.get_dashboard_stats()
        assert stats["total_students"] == 3
        assert stats["active_students"] == 2
        assert stats["inactive_students"] == 1
        assert stats["department_count"] == 2
        assert stats["course_count"] == 3
        assert len(stats["recent_students"]) == 3
