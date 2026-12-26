# Student Management System

A full-stack **Student Management System** built with **Python, Flask, SQLite (local development) / PostgreSQL (production), HTML, CSS, JavaScript, and Bootstrap 5**.

It provides an admin-protected dashboard to add, view, edit, search, filter, sort, and delete student records, with CSRF protection, parameterized SQL queries, versioned database migrations, and automated pytest tests.

- **Live Demo:** [https://student-management-system-bngr.onrender.com](https://student-management-system-bngr.onrender.com)
- **Health Check:** [https://student-management-system-bngr.onrender.com/health](https://student-management-system-bngr.onrender.com/health)
- **Source Code:** [https://github.com/chandru1243/student-management-system](https://github.com/chandru1243/student-management-system)

> Note: The live demo is hosted on Render's free tier, so the first visit after inactivity may take 30–60 seconds to wake up. All student pages require an administrator login to protect student data.

---

## Screenshots

### Login Page
![Admin Login Page](screenshots/login.png)

### Dashboard Overview
![Dashboard Overview](screenshots/dashboard.png)

### Student Directory (Search, Filter & Sort)
![Student Directory](screenshots/students-list.png)

### Add Student Form
![Add Student Form](screenshots/add-student.png)

### Student Profile Details
![Student Profile Details](screenshots/student-detail.png)

---

## Features

All features below are implemented in this repository:

- **Admin Authentication & Access Control**
  - Session-based login (`/auth/login`) and CSRF-protected `POST`-only logout (`/auth/logout`).
  - Passwords hashed with Werkzeug (`generate_password_hash` / `check_password_hash`).
  - Every dashboard and student route requires an authenticated `admin` account (`@admin_required`); non-admin (`viewer`) accounts receive a `403 Forbidden` page.
  - Session fixation protection (`session.clear()` on login), `HttpOnly` and `SameSite=Lax` cookies, plus `Secure` cookies in production.
  - Open-redirect protection on `?next=` login redirects.
- **Dashboard (`/`)**
  - Total, active, and inactive student counts, active percentage rate, and department/course counts.
  - Recently added students table (latest 5 records).
  - Department breakdown with progress bars and year-of-study counts.
- **Student Management (`/students/*`)**
  - Add new students with automatically generated numeric Student ID.
  - Paginated student list (10 records per page) with status badges.
  - Individual student profile view page.
  - Edit existing student records with pre-filled forms.
  - Delete students via a Bootstrap confirmation modal (`POST`-only with CSRF token).
- **Search, Filtering & Sorting**
  - Case-insensitive search across **full name**, **roll number**, and **email**.
  - Filter by **department**, **course**, and **status** (`Active` / `Inactive`).
  - Allow-listed sorting (newest enrolled, oldest enrolled, name A–Z/Z–A, roll number asc/desc, year low–high/high–low).
- **Validation & Error Handling**
  - Server-side validation and normalization for all student fields (roll number, full name, email, phone, gender, date of birth, department, course, year 1–6, address, enrollment date, status).
  - Case-insensitive uniqueness checks for both `roll_number` and `email`.
  - Custom error pages for `403`, `404`, and `500`, plus graceful database and CSRF error handling.
- **Database, Migrations & Deployment**
  - **SQLite** for local development/tests (`DATABASE_PATH`) and **PostgreSQL** (`DATABASE_URL`) for production on Render.
  - Parameterized SQL queries across all repositories (no string-interpolated user values).
  - Versioned SQL migration runner tracked in `schema_migrations` (`flask --app run:app db-upgrade` and `db-status`).
  - Public `GET /health` JSON endpoint reporting database connectivity without exposing student data.
  - Security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and `HSTS` in production) and `ProxyFix` for Render's HTTPS proxy.
  - Responsive Bootstrap 5 interface with collapsible mobile sidebar.

---

## Tech Stack

- **Backend:** Python 3, Flask 3, Flask-WTF, python-dotenv, Werkzeug Security, Gunicorn
- **Database:** SQLite 3 (local development & tests), PostgreSQL via `psycopg[binary]` (production)
- **Frontend:** HTML5, CSS3, JavaScript (ES6), Bootstrap 5.3, Bootstrap Icons
- **Testing:** pytest
- **Hosting:** GitHub + Render (`render.yaml` Blueprint)

---

## Project Structure

```text
student-management-system/
├── run.py                         # WSGI / local entry point (reads HOST and PORT)
├── render.yaml                    # Render Blueprint (Web Service + PostgreSQL)
├── Procfile                       # Process command for PaaS deployments
├── seed_demo_data.py              # Optional script to insert 8 labeled DEMO students
├── requirements.txt               # Production dependencies
├── requirements-dev.txt           # Development & test dependencies
├── pytest.ini
├── .env.example                   # Environment variable template (no real secrets)
├── .gitignore
├── screenshots/                   # Project screenshots (fake/demo data only)
├── app/
│   ├── __init__.py                # Flask application factory, ProxyFix & security headers
│   ├── config.py                  # Dev/test/prod config + production SECRET_KEY check
│   ├── auth.py                    # Session loader, RBAC decorators & admin CLI commands
│   ├── database.py                # Dual SQLite/PostgreSQL helper & migration runner
│   ├── errors.py                  # 403, 404, 500, DB & CSRF error handlers
│   ├── schema.sql                 # Reference SQLite schema
│   ├── validators.py              # Server-side input validation & course catalog
│   ├── migrations/
│   │   ├── sqlite/                # SQLite SQL migrations (001, 002)
│   │   └── postgres/              # PostgreSQL SQL migrations (001, 002)
│   ├── repositories/
│   │   ├── student_repository.py  # Parameterized SQL CRUD, search & dashboard stats
│   │   └── user_repository.py     # Password hashing & user queries
│   ├── routes/
│   │   ├── auth.py                # /auth/login and POST /auth/logout
│   │   ├── main.py                # / (dashboard) and /health (public health check)
│   │   └── students.py            # /students/* (admin-only CRUD, search & filters)
│   ├── templates/                 # Jinja2 HTML templates (base, dashboard, auth, students, errors)
│   └── static/                    # Custom CSS and JavaScript
└── tests/
    ├── conftest.py
    ├── test_auth_and_deployment.py
    ├── test_student_repository.py
    ├── test_student_routes.py
    └── test_validators.py
```

---

## Local Setup (Windows PowerShell)

1. **Clone the repository and open the folder:**
   ```powershell
   git clone https://github.com/chandru1243/student-management-system.git
   cd student-management-system
   ```

2. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements-dev.txt
   ```

4. *(Optional)* **Create a local `.env` file (never commit it):**
   ```powershell
   Copy-Item .env.example .env
   ```
   Generate a strong `SECRET_KEY`:
   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

5. **Run database migrations:**
   ```powershell
   flask --app run:app db-upgrade
   ```

6. **Create your local admin account:**
   ```powershell
   flask --app run:app create-admin
   ```

7. *(Optional)* **Load 8 clearly labeled demo student records:**
   ```powershell
   python seed_demo_data.py
   ```
   All demo records use `DEMO-*` roll numbers and `@demo.example.edu` emails.

8. **Start the server:**
   ```powershell
   python run.py
   ```
   Open `http://127.0.0.1:5000` and sign in with your admin account.

---

## Running Tests

Automated tests run against an isolated temporary SQLite database and never modify `instance/students.db`:

```powershell
python -m pytest -v
```

Test coverage (`26` tests) includes input validation, database schema and migrations, CRUD operations, case-insensitive duplicate checks, search/filter/sort safety, authentication and RBAC (`302` / `403` / `405`), CSRF enforcement, open-redirect protection, `/health`, and production configuration checks.

---

## Deployment on Render

This repository includes [render.yaml](render.yaml) for Render Blueprint deployment:

- Creates a Python **Web Service** (`student-management-system`) and a managed **PostgreSQL** database (`student-management-db`).
- Runs `flask --app run:app db-upgrade` and `flask --app run:app bootstrap-admin` before launching **Gunicorn** bound to `0.0.0.0:$PORT`.
- Sets `FLASK_ENV=production`, `AUTO_MIGRATE=false`, `SESSION_COOKIE_SECURE=true`, auto-generates `SECRET_KEY`, and links `DATABASE_URL` automatically.
- Uses `/health` as the health-check path.
- Prompts you in the Render Dashboard for `ADMIN_USERNAME`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD` (`sync: false`, never stored in Git).

---

## Acknowledgment

This project was developed with **AI tool assistance** for architecture guidance, code generation, testing, and documentation, and was verified locally and on Render using fake/demo student data.
