from typing import Any

from app.database import (
    ci_eq,
    ci_like,
    execute,
    get_db,
    get_integrity_errors,
    insert_returning_id,
    is_postgres,
    placeholder,
)


def _sort_options() -> dict[str, str]:
    if is_postgres():
        return {
            "newest": "enrollment_date DESC, id DESC",
            "oldest": "enrollment_date ASC, id ASC",
            "name_asc": "LOWER(full_name) ASC, id ASC",
            "name_desc": "LOWER(full_name) DESC, id DESC",
            "roll_asc": "LOWER(roll_number) ASC",
            "roll_desc": "LOWER(roll_number) DESC",
            "year_asc": "year_of_study ASC, LOWER(full_name) ASC",
            "year_desc": "year_of_study DESC, LOWER(full_name) ASC",
        }
    return {
        "newest": "enrollment_date DESC, id DESC",
        "oldest": "enrollment_date ASC, id ASC",
        "name_asc": "full_name COLLATE NOCASE ASC, id ASC",
        "name_desc": "full_name COLLATE NOCASE DESC, id DESC",
        "roll_asc": "roll_number COLLATE NOCASE ASC",
        "roll_desc": "roll_number COLLATE NOCASE DESC",
        "year_asc": "year_of_study ASC, full_name COLLATE NOCASE ASC",
        "year_desc": "year_of_study DESC, full_name COLLATE NOCASE ASC",
    }


def _order_text_asc(column: str) -> str:
    return f"LOWER({column}) ASC" if is_postgres() else f"{column} COLLATE NOCASE ASC"


class DuplicateStudentError(Exception):
    """Raised when a roll number or email violates a UNIQUE constraint."""

    def __init__(self, field: str, message: str) -> None:
        super().__init__(message)
        self.field = field
        self.message = message


def _translate_integrity_error(exc: BaseException) -> DuplicateStudentError | None:
    detail = str(exc).lower()
    if "roll_number" in detail:
        return DuplicateStudentError(
            "roll_number",
            "A student with this roll number already exists.",
        )
    if "email" in detail:
        return DuplicateStudentError(
            "email",
            "A student with this email address already exists.",
        )
    return None


def find_duplicate_fields(
    roll_number: str,
    email: str,
    exclude_id: int | None = None,
) -> dict[str, str]:
    """Check whether roll_number or email is already used by another student."""
    ph = placeholder()
    conflicts: dict[str, str] = {}

    if exclude_id is None:
        roll_row = execute(
            f"SELECT id FROM students WHERE {ci_eq('roll_number')} LIMIT 1",
            (roll_number,),
        ).fetchone()
        email_row = execute(
            f"SELECT id FROM students WHERE {ci_eq('email')} LIMIT 1",
            (email,),
        ).fetchone()
    else:
        roll_row = execute(
            f"SELECT id FROM students WHERE {ci_eq('roll_number')} AND id != {ph} LIMIT 1",
            (roll_number, exclude_id),
        ).fetchone()
        email_row = execute(
            f"SELECT id FROM students WHERE {ci_eq('email')} AND id != {ph} LIMIT 1",
            (email, exclude_id),
        ).fetchone()

    if roll_row is not None:
        conflicts["roll_number"] = "A student with this roll number already exists."
    if email_row is not None:
        conflicts["email"] = "A student with this email address already exists."

    return conflicts


def create_student(data: dict[str, Any]) -> int:
    """Insert a new student record and return its generated ID."""
    db = get_db()
    ph = placeholder()
    placeholders = ", ".join([ph] * 12)
    sql = f"""
        INSERT INTO students (
            roll_number, full_name, email, phone, gender, date_of_birth,
            department, course, year_of_study, address, enrollment_date, status
        )
        VALUES ({placeholders})
    """
    params = (
        data["roll_number"],
        data["full_name"],
        data["email"],
        data["phone"],
        data["gender"],
        data["date_of_birth"],
        data["department"],
        data["course"],
        data["year_of_study"],
        data["address"],
        data["enrollment_date"],
        data["status"],
    )
    try:
        student_id = insert_returning_id(sql, params)
        db.commit()
        return student_id
    except get_integrity_errors() as exc:
        db.rollback()
        translated = _translate_integrity_error(exc)
        if translated is not None:
            raise translated from exc
        raise


def get_student_by_id(student_id: int) -> Any | None:
    """Fetch a single student record by primary key."""
    ph = placeholder()
    return execute(
        f"SELECT * FROM students WHERE id = {ph}",
        (student_id,),
    ).fetchone()


def list_students(
    search: str = "",
    department: str = "",
    course: str = "",
    status: str = "",
    sort: str = "newest",
    page: int = 1,
    per_page: int = 10,
) -> dict[str, Any]:
    """Query students with optional search, filters, allow-listed sort, and pagination."""
    ph = placeholder()
    clauses: list[str] = []
    params: list[Any] = []

    search_term = search.strip()
    if search_term:
        like_term = f"%{search_term}%"
        clauses.append(
            f"({ci_like('full_name')} OR {ci_like('roll_number')} OR {ci_like('email')})"
        )
        params.extend([like_term, like_term, like_term])

    if department.strip():
        clauses.append(f"department = {ph}")
        params.append(department.strip())

    if course.strip():
        clauses.append(f"course = {ph}")
        params.append(course.strip())

    if status.strip():
        clauses.append(f"status = {ph}")
        params.append(status.strip())

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sort_map = _sort_options()
    order_sql = sort_map.get(sort, sort_map["newest"])

    count_row = execute(
        f"SELECT COUNT(*) AS total FROM students {where_sql}",
        params,
    ).fetchone()
    total = int(count_row["total"]) if count_row else 0

    per_page = max(1, min(per_page, 100))
    total_pages = max(1, (total + per_page - 1) // per_page)
    current_page = max(1, min(page, total_pages))
    offset = (current_page - 1) * per_page

    rows = execute(
        f"SELECT * FROM students {where_sql} ORDER BY {order_sql} LIMIT {ph} OFFSET {ph}",
        [*params, per_page, offset],
    ).fetchall()

    return {
        "items": rows,
        "total": total,
        "page": current_page,
        "per_page": per_page,
        "total_pages": total_pages,
        "has_prev": current_page > 1,
        "has_next": current_page < total_pages,
    }


def update_student(student_id: int, data: dict[str, Any]) -> bool:
    """Update an existing student record. Returns True if a row was updated."""
    db = get_db()
    ph = placeholder()
    sql = f"""
        UPDATE students
        SET roll_number = {ph},
            full_name = {ph},
            email = {ph},
            phone = {ph},
            gender = {ph},
            date_of_birth = {ph},
            department = {ph},
            course = {ph},
            year_of_study = {ph},
            address = {ph},
            enrollment_date = {ph},
            status = {ph},
            updated_at = CURRENT_TIMESTAMP
        WHERE id = {ph}
    """
    params = (
        data["roll_number"],
        data["full_name"],
        data["email"],
        data["phone"],
        data["gender"],
        data["date_of_birth"],
        data["department"],
        data["course"],
        data["year_of_study"],
        data["address"],
        data["enrollment_date"],
        data["status"],
        student_id,
    )
    try:
        cursor = execute(sql, params)
        db.commit()
        return cursor.rowcount > 0
    except get_integrity_errors() as exc:
        db.rollback()
        translated = _translate_integrity_error(exc)
        if translated is not None:
            raise translated from exc
        raise


def delete_student(student_id: int) -> bool:
    """Delete a student record by ID. Returns True if a row was deleted."""
    db = get_db()
    ph = placeholder()
    cursor = execute(f"DELETE FROM students WHERE id = {ph}", (student_id,))
    db.commit()
    return cursor.rowcount > 0


def get_filter_options() -> dict[str, list[str]]:
    """Return distinct department and course values stored in the database."""
    dept_rows = execute(
        f"SELECT DISTINCT department FROM students ORDER BY {_order_text_asc('department')}"
    ).fetchall()
    course_rows = execute(
        f"SELECT DISTINCT course FROM students ORDER BY {_order_text_asc('course')}"
    ).fetchall()
    return {
        "departments": [row["department"] for row in dept_rows],
        "courses": [row["course"] for row in course_rows],
    }


def get_dashboard_stats() -> dict[str, Any]:
    """Compute summary counts, breakdowns, and recently added students for the dashboard."""
    totals = execute(
        """
        SELECT
            COUNT(*) AS total,
            COALESCE(SUM(CASE WHEN status = 'Active' THEN 1 ELSE 0 END), 0) AS active,
            COALESCE(SUM(CASE WHEN status = 'Inactive' THEN 1 ELSE 0 END), 0) AS inactive,
            COUNT(DISTINCT department) AS departments,
            COUNT(DISTINCT course) AS courses
        FROM students
        """
    ).fetchone()

    recent_students = execute(
        "SELECT * FROM students ORDER BY created_at DESC, id DESC LIMIT 5"
    ).fetchall()

    department_breakdown = execute(
        f"""
        SELECT
            department,
            COUNT(*) AS count,
            SUM(CASE WHEN status = 'Active' THEN 1 ELSE 0 END) AS active_count
        FROM students
        GROUP BY department
        ORDER BY count DESC, {_order_text_asc('department')}
        """
    ).fetchall()

    course_breakdown = execute(
        f"""
        SELECT course, COUNT(*) AS count
        FROM students
        GROUP BY course
        ORDER BY count DESC, {_order_text_asc('course')}
        LIMIT 6
        """
    ).fetchall()

    year_breakdown = execute(
        """
        SELECT year_of_study, COUNT(*) AS count
        FROM students
        GROUP BY year_of_study
        ORDER BY year_of_study ASC
        """
    ).fetchall()

    total_count = int(totals["total"]) if totals else 0
    active_count = int(totals["active"]) if totals else 0
    inactive_count = int(totals["inactive"]) if totals else 0
    active_rate = round((active_count / total_count) * 100, 1) if total_count > 0 else 0.0

    return {
        "total_students": total_count,
        "active_students": active_count,
        "inactive_students": inactive_count,
        "department_count": int(totals["departments"]) if totals else 0,
        "course_count": int(totals["courses"]) if totals else 0,
        "active_rate": active_rate,
        "recent_students": recent_students,
        "department_breakdown": department_breakdown,
        "course_breakdown": course_breakdown,
        "year_breakdown": year_breakdown,
    }
