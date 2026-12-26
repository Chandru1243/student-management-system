from datetime import date, datetime
import re

DEPARTMENTS = [
    "Computer Science",
    "Information Technology",
    "Electronics",
    "Mechanical",
    "Civil",
    "Business Administration",
    "Mathematics",
]

COURSES_BY_DEPARTMENT = {
    "Computer Science": ["B.Tech CSE", "M.Tech CSE", "BCA", "MCA", "B.Sc CS"],
    "Information Technology": ["B.Tech IT", "M.Tech IT", "B.Sc IT"],
    "Electronics": ["B.Tech ECE", "M.Tech ECE", "Diploma ECE"],
    "Mechanical": ["B.Tech ME", "M.Tech ME", "Diploma ME"],
    "Civil": ["B.Tech CE", "M.Tech CE", "Diploma CE"],
    "Business Administration": ["BBA", "MBA", "B.Com"],
    "Mathematics": ["B.Sc Math", "M.Sc Math", "B.Sc Data Science"],
}

ALL_COURSES = sorted(
    {course for courses in COURSES_BY_DEPARTMENT.values() for course in courses}
)

GENDERS = ["Male", "Female", "Other", "Prefer not to say"]
STATUSES = ["Active", "Inactive"]
YEARS_OF_STUDY = [1, 2, 3, 4, 5, 6]

ROLL_NUMBER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9/_-]{1,29}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[0-9][0-9\s\-()]{6,19}$")


def _parse_iso_date(value: str) -> date | None:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def validate_student_form(form_data: dict[str, str]) -> tuple[dict[str, object], dict[str, str]]:
    """Clean and validate student form input.

    Returns (cleaned_data, errors) where errors maps field names to messages.
    """
    errors: dict[str, str] = {}

    roll_number = (form_data.get("roll_number") or "").strip().upper()
    full_name = " ".join((form_data.get("full_name") or "").strip().split())
    email = (form_data.get("email") or "").strip().lower()
    phone = (form_data.get("phone") or "").strip()
    gender = (form_data.get("gender") or "").strip()
    date_of_birth = (form_data.get("date_of_birth") or "").strip()
    department = (form_data.get("department") or "").strip()
    course = (form_data.get("course") or "").strip()
    year_input = form_data.get("year_of_study")
    year_raw = "" if year_input is None else str(year_input).strip()
    address = (form_data.get("address") or "").strip()
    enrollment_date = (form_data.get("enrollment_date") or "").strip()
    status = (form_data.get("status") or "Active").strip()

    if not roll_number:
        errors["roll_number"] = "Roll number is required."
    elif not ROLL_NUMBER_RE.match(roll_number):
        errors["roll_number"] = (
            "Roll number must be 2–30 characters using letters, numbers, hyphens, underscores, or slashes."
        )

    if not full_name:
        errors["full_name"] = "Full name is required."
    elif len(full_name) < 2 or len(full_name) > 100:
        errors["full_name"] = "Full name must be between 2 and 100 characters."

    if not email:
        errors["email"] = "Email address is required."
    elif len(email) > 120 or not EMAIL_RE.match(email):
        errors["email"] = "Please enter a valid email address."

    digits_only = re.sub(r"\D", "", phone)
    if not phone:
        errors["phone"] = "Phone number is required."
    elif not PHONE_RE.match(phone) or not (7 <= len(digits_only) <= 15):
        errors["phone"] = "Please enter a valid phone number (7–15 digits)."

    if gender not in GENDERS:
        errors["gender"] = "Please select a valid gender option."

    today = date.today()
    dob_obj = None
    if not date_of_birth:
        errors["date_of_birth"] = "Date of birth is required."
    else:
        dob_obj = _parse_iso_date(date_of_birth)
        if dob_obj is None:
            errors["date_of_birth"] = "Date of birth must be in YYYY-MM-DD format."
        elif dob_obj >= today:
            errors["date_of_birth"] = "Date of birth must be in the past."
        else:
            age = today.year - dob_obj.year - (
                (today.month, today.day) < (dob_obj.month, dob_obj.day)
            )
            if age > 120:
                errors["date_of_birth"] = "Please enter a realistic date of birth."
            elif age < 10:
                errors["date_of_birth"] = "Student must be at least 10 years old."

    if not department:
        errors["department"] = "Department is required."
    elif len(department) > 80:
        errors["department"] = "Department must be 80 characters or fewer."

    if not course:
        errors["course"] = "Course is required."
    elif len(course) > 80:
        errors["course"] = "Course must be 80 characters or fewer."

    year_of_study: int | str = year_raw
    if not year_raw:
        errors["year_of_study"] = "Year of study is required."
    else:
        try:
            year_int = int(year_raw)
            if year_int not in YEARS_OF_STUDY:
                errors["year_of_study"] = "Year of study must be between 1 and 6."
            else:
                year_of_study = year_int
        except ValueError:
            errors["year_of_study"] = "Year of study must be a valid number."

    if not address:
        errors["address"] = "Address is required."
    elif len(address) < 5 or len(address) > 250:
        errors["address"] = "Address must be between 5 and 250 characters."

    if not enrollment_date:
        errors["enrollment_date"] = "Enrollment date is required."
    else:
        enr_obj = _parse_iso_date(enrollment_date)
        if enr_obj is None:
            errors["enrollment_date"] = "Enrollment date must be in YYYY-MM-DD format."
        elif enr_obj > today:
            errors["enrollment_date"] = "Enrollment date cannot be in the future."
        elif dob_obj is not None and enr_obj <= dob_obj:
            errors["enrollment_date"] = "Enrollment date must be after date of birth."

    if status not in STATUSES:
        errors["status"] = "Status must be either Active or Inactive."

    cleaned = {
        "roll_number": roll_number,
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "gender": gender,
        "date_of_birth": date_of_birth,
        "department": department,
        "course": course,
        "year_of_study": year_of_study,
        "address": address,
        "enrollment_date": enrollment_date,
        "status": status,
    }
    return cleaned, errors
