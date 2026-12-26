"""Optional helper script to load clearly labeled DEMO student records."""

from app import create_app
from app.repositories import student_repository
from app.repositories.student_repository import DuplicateStudentError

DEMO_STUDENTS = [
    {
        "roll_number": "DEMO-CS-001",
        "full_name": "Aarav Sharma",
        "email": "aarav.sharma@demo.example.edu",
        "phone": "+91 9876543210",
        "gender": "Male",
        "date_of_birth": "2004-03-14",
        "department": "Computer Science",
        "course": "B.Tech CSE",
        "year_of_study": 3,
        "address": "14 MG Road, Bengaluru, Karnataka 560001",
        "enrollment_date": "2024-08-01",
        "status": "Active",
    },
    {
        "roll_number": "DEMO-CS-002",
        "full_name": "Priya Nair",
        "email": "priya.nair@demo.example.edu",
        "phone": "+91 9845012345",
        "gender": "Female",
        "date_of_birth": "2005-07-22",
        "department": "Computer Science",
        "course": "BCA",
        "year_of_study": 2,
        "address": "88 Panampilly Nagar, Kochi, Kerala 682036",
        "enrollment_date": "2025-07-15",
        "status": "Active",
    },
    {
        "roll_number": "DEMO-IT-001",
        "full_name": "Rohan Verma",
        "email": "rohan.verma@demo.example.edu",
        "phone": "+91 9811122334",
        "gender": "Male",
        "date_of_birth": "2003-11-05",
        "department": "Information Technology",
        "course": "B.Tech IT",
        "year_of_study": 4,
        "address": "22 Civil Lines, Jaipur, Rajasthan 302006",
        "enrollment_date": "2023-08-10",
        "status": "Active",
    },
    {
        "roll_number": "DEMO-ECE-001",
        "full_name": "Ananya Iyer",
        "email": "ananya.iyer@demo.example.edu",
        "phone": "+91 9790056789",
        "gender": "Female",
        "date_of_birth": "2004-01-30",
        "department": "Electronics",
        "course": "B.Tech ECE",
        "year_of_study": 3,
        "address": "45 Adyar Main Road, Chennai, Tamil Nadu 600020",
        "enrollment_date": "2024-08-05",
        "status": "Inactive",
    },
    {
        "roll_number": "DEMO-ME-001",
        "full_name": "Vikram Deshmukh",
        "email": "vikram.deshmukh@demo.example.edu",
        "phone": "+91 9822099887",
        "gender": "Male",
        "date_of_birth": "2006-05-18",
        "department": "Mechanical",
        "course": "B.Tech ME",
        "year_of_study": 1,
        "address": "9 FC Road, Pune, Maharashtra 411004",
        "enrollment_date": "2026-08-03",
        "status": "Active",
    },
    {
        "roll_number": "DEMO-BBA-001",
        "full_name": "Meera Kulkarni",
        "email": "meera.kulkarni@demo.example.edu",
        "phone": "+91 9860044332",
        "gender": "Female",
        "date_of_birth": "2004-09-11",
        "department": "Business Administration",
        "course": "BBA",
        "year_of_study": 2,
        "address": "31 Baner Road, Pune, Maharashtra 411045",
        "enrollment_date": "2025-07-20",
        "status": "Active",
    },
    {
        "roll_number": "DEMO-MTH-001",
        "full_name": "Kabir Mehta",
        "email": "kabir.mehta@demo.example.edu",
        "phone": "+91 9898011223",
        "gender": "Male",
        "date_of_birth": "2003-04-27",
        "department": "Mathematics",
        "course": "B.Sc Data Science",
        "year_of_study": 3,
        "address": "72 CG Road, Ahmedabad, Gujarat 380009",
        "enrollment_date": "2024-07-25",
        "status": "Inactive",
    },
    {
        "roll_number": "DEMO-CIV-001",
        "full_name": "Sneha Reddy",
        "email": "sneha.reddy@demo.example.edu",
        "phone": "+91 9849077665",
        "gender": "Female",
        "date_of_birth": "2005-12-03",
        "department": "Civil",
        "course": "B.Tech CE",
        "year_of_study": 2,
        "address": "16 Jubilee Hills, Hyderabad, Telangana 500033",
        "enrollment_date": "2025-08-01",
        "status": "Active",
    },
]


def seed() -> None:
    app = create_app()
    inserted = 0
    skipped = 0
    with app.app_context():
        for student in DEMO_STUDENTS:
            try:
                student_repository.create_student(student)
                inserted += 1
            except DuplicateStudentError:
                skipped += 1
    print(f"Demo data seeding complete: {inserted} inserted, {skipped} skipped (already present).")


if __name__ == "__main__":
    seed()
