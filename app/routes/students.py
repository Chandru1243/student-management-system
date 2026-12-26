from datetime import date

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from app.auth import admin_required
from app.repositories import student_repository
from app.repositories.student_repository import DuplicateStudentError
from app.validators import (
    ALL_COURSES,
    COURSES_BY_DEPARTMENT,
    DEPARTMENTS,
    GENDERS,
    STATUSES,
    YEARS_OF_STUDY,
    validate_student_form,
)

students_bp = Blueprint("students", __name__, url_prefix="/students")


def _form_context() -> dict[str, object]:
    return {
        "departments": DEPARTMENTS,
        "courses_by_department": COURSES_BY_DEPARTMENT,
        "all_courses": ALL_COURSES,
        "genders": GENDERS,
        "statuses": STATUSES,
        "years": YEARS_OF_STUDY,
        "today_iso": date.today().isoformat(),
    }


@students_bp.route("/")
@admin_required
def list_students():
    """List students with search, department/course/status filters, sorting, and pagination."""
    search = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()
    course = request.args.get("course", "").strip()
    status = request.args.get("status", "").strip()
    sort = request.args.get("sort", "newest").strip()

    try:
        page = int(request.args.get("page", "1"))
    except ValueError:
        page = 1

    per_page = current_app.config.get("ITEMS_PER_PAGE", 10)
    result = student_repository.list_students(
        search=search,
        department=department,
        course=course,
        status=status,
        sort=sort,
        page=page,
        per_page=per_page,
    )
    db_filters = student_repository.get_filter_options()
    departments = sorted(set(DEPARTMENTS) | set(db_filters["departments"]))
    courses = sorted(set(ALL_COURSES) | set(db_filters["courses"]))

    has_active_filters = any([search, department, course, status])

    return render_template(
        "students/list.html",
        students=result["items"],
        pagination=result,
        search=search,
        selected_department=department,
        selected_course=course,
        selected_status=status,
        selected_sort=sort,
        departments=departments,
        courses=courses,
        statuses=STATUSES,
        has_active_filters=has_active_filters,
    )


@students_bp.route("/add", methods=["GET", "POST"])
@admin_required
def add_student():
    """Display the Add Student form and persist a new student record."""
    context = _form_context()

    if request.method == "POST":
        cleaned, errors = validate_student_form(request.form)

        if not errors:
            duplicates = student_repository.find_duplicate_fields(
                roll_number=str(cleaned["roll_number"]),
                email=str(cleaned["email"]),
            )
            errors.update(duplicates)

        if errors:
            flash("Please correct the highlighted errors and try again.", "danger")
            return (
                render_template(
                    "students/add.html",
                    student=cleaned,
                    errors=errors,
                    **context,
                ),
                400,
            )

        try:
            student_id = student_repository.create_student(cleaned)
        except DuplicateStudentError as exc:
            errors[exc.field] = exc.message
            flash(exc.message, "danger")
            return (
                render_template(
                    "students/add.html",
                    student=cleaned,
                    errors=errors,
                    **context,
                ),
                409,
            )

        flash(f"Student '{cleaned['full_name']}' was added successfully.", "success")
        return redirect(url_for("students.student_detail", student_id=student_id))

    default_student = {
        "status": "Active",
        "enrollment_date": date.today().isoformat(),
    }
    return render_template(
        "students/add.html",
        student=default_student,
        errors={},
        **context,
    )


@students_bp.route("/<int:student_id>")
@admin_required
def student_detail(student_id: int):
    """Display full details for a single student."""
    student = student_repository.get_student_by_id(student_id)
    if student is None:
        abort(404)
    return render_template("students/detail.html", student=student)


@students_bp.route("/<int:student_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_student(student_id: int):
    """Display the Edit Student form and save updates."""
    existing = student_repository.get_student_by_id(student_id)
    if existing is None:
        abort(404)

    context = _form_context()

    if request.method == "POST":
        cleaned, errors = validate_student_form(request.form)

        if not errors:
            duplicates = student_repository.find_duplicate_fields(
                roll_number=str(cleaned["roll_number"]),
                email=str(cleaned["email"]),
                exclude_id=student_id,
            )
            errors.update(duplicates)

        if errors:
            flash("Please correct the highlighted errors and try again.", "danger")
            return (
                render_template(
                    "students/edit.html",
                    student=cleaned,
                    student_id=student_id,
                    errors=errors,
                    **context,
                ),
                400,
            )

        try:
            updated = student_repository.update_student(student_id, cleaned)
        except DuplicateStudentError as exc:
            errors[exc.field] = exc.message
            flash(exc.message, "danger")
            return (
                render_template(
                    "students/edit.html",
                    student=cleaned,
                    student_id=student_id,
                    errors=errors,
                    **context,
                ),
                409,
            )

        if not updated:
            abort(404)

        flash(f"Student '{cleaned['full_name']}' was updated successfully.", "success")
        return redirect(url_for("students.student_detail", student_id=student_id))

    return render_template(
        "students/edit.html",
        student=dict(existing),
        student_id=student_id,
        errors={},
        **context,
    )


@students_bp.route("/<int:student_id>/delete", methods=["POST"])
@admin_required
def delete_student(student_id: int):
    """Delete a student record (POST-only with CSRF protection)."""
    existing = student_repository.get_student_by_id(student_id)
    if existing is None:
        abort(404)

    full_name = existing["full_name"]
    student_repository.delete_student(student_id)
    flash(f"Student '{full_name}' was deleted successfully.", "success")
    return redirect(url_for("students.list_students"))
