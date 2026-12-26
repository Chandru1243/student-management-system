# Student Management System

A production-ready, full-stack **Student Management System** built with **Python, Flask, SQLite (development) / PostgreSQL (production), HTML, CSS, JavaScript, and Bootstrap 5**.

Protected by session-based **admin authentication**, **CSRF protection**, **parameterized SQL queries**, **versioned database migrations**, and ready for **GitHub + Render** deployment.

---

## Features

- **Authentication & Admin-Only Access**
  - Password hashing via Werkzeug (`generate_password_hash` / `check_password_hash`).
  - All dashboard and student CRUD routes require an authenticated `admin` account (`@admin_required`).
  - Non-admin (`viewer`) accounts receive a clean `403 Forbidden` page.
  - Session fixation protection (`session.clear()` on login), `HttpOnly` + `SameSite=Lax` cookies, and `Secure` cookies in production.
  - Safe open-redirect validation on `?next=...` login redirects.
- **Admin Dashboard**
  - Total, active, inactive student counts, active percentage rate, and department/course counts.
  - Recently added students table (latest 5 records).
  - Department distribution progress bars and year-of-study breakdown.
- **Full Student CRUD**
  - Add new students with auto-generated Student ID.
  - View paginated student directory with clean status badges.
  - View detailed individual student profiles.
  - Edit student records with pre-filled forms.
  - Delete students via a **POST-only, CSRF-protected** confirmation modal.
- **Search, Filtering & Sorting**
  - Case-insensitive search by **name**, **roll number**, or **email**.
  - Filter by **department**, **course**, and **status** (`Active` / `Inactive`).
  - Safe allow-listed sorting (enrollment date, name, roll number, year of study).
- **Dual Database & Migrations**
  - **SQLite** for local development and automated testing (`DATABASE_PATH`).
  - **PostgreSQL** (`psycopg[binary]`) for production hosting on Render (`DATABASE_URL`).
  - Versioned SQL migration runner tracked via `schema_migrations` (`flask db-upgrade`, `flask db-status`).
- **Health Check & Security Headers**
  - Public `GET /health` endpoint checking database connectivity without exposing PII or secrets.
  - Security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and `HSTS` in production).
  - Flask `ProxyFix` enabled behind Render's TLS reverse proxy.

---

## Project Structure

```text
student-management-system/
├── run.py                         # WSGI / local entry point (reads HOST and PORT)
├── render.yaml                    # Render Blueprint (Web Service + PostgreSQL)
├── Procfile                       # Process command for PaaS deployments
├── seed_demo_data.py              # Optional DEMO student loader (never real data)
├── requirements.txt               # Production dependencies (includes gunicorn & psycopg)
├── requirements-dev.txt           # Development & testing dependencies
├── pytest.ini
├── .env.example                   # Safe environment variable template
├── .gitignore
├── README.md
│
├── instance/                      # Local SQLite DB (gitignored)
│   └── students.db
│
├── app/
│   ├── __init__.py                # Flask application factory + ProxyFix + headers
│   ├── config.py                  # Env-based dev/test/prod config + secret checks
│   ├── auth.py                    # Session loader, RBAC decorators & admin CLI
│   ├── database.py                # Dual SQLite/PostgreSQL layer + migration runner
│   ├── errors.py                  # Custom 403, 404, 500, DB & CSRF handlers
│   ├── schema.sql                 # Reference SQLite schema
│   ├── validators.py              # Server-side validation & academic catalogs
│   ├── migrations/
│   │   ├── sqlite/
│   │   │   ├── 001_initial_students.sql
│   │   │   └── 002_create_users.sql
│   │   └── postgres/
│   │       ├── 001_initial_students.sql
│   │       └── 002_create_users.sql
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── student_repository.py  # Parameterized SQL CRUD & analytics queries
│   │   └── user_repository.py     # Password hashing & user lookup queries
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py                # /auth/login & POST /auth/logout
│   │   ├── main.py                # / (admin dashboard) & /health (public)
│   │   └── students.py            # /students/* (admin-only CRUD & search)
│   ├── templates/
│   │   ├── base.html
│   │   ├── dashboard.html
│   │   ├── auth/login.html
│   │   ├── students/
│   │   │   ├── _form.html
│   │   │   ├── list.html
│   │   │   ├── add.html
│   │   │   ├── edit.html
│   │   │   └── detail.html
│   │   └── errors/
│   │       ├── 403.html
│   │       ├── 404.html
│   │       └── 500.html
│   └── static/
│       ├── css/style.css
│       └── js/main.js
│
└── tests/
    ├── conftest.py
    ├── test_auth_and_deployment.py
    ├── test_student_repository.py
    ├── test_student_routes.py
    └── test_validators.py
```

---

## Local Development (Windows PowerShell)

1. **Navigate to the project folder and activate your virtual environment:**
   ```powershell
   cd C:\student-management-system
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install dependencies:**
   ```powershell
   pip install -r requirements-dev.txt
   ```

3. **Create your local `.env` file (never commit it):**
   ```powershell
   Copy-Item .env.example .env
   ```
   Generate a strong `SECRET_KEY`:
   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

4. **Apply database migrations and check status:**
   ```powershell
   flask --app run:app db-upgrade
   flask --app run:app db-status
   ```

5. **Create your local admin account:**
   ```powershell
   flask --app run:app create-admin
   ```

6. *(Optional)* **Load clearly labeled demo student records:**
   ```powershell
   python seed_demo_data.py
   ```
   Inserts 8 sample records with `DEMO-*` roll numbers and `@demo.example.edu` emails. Safe to re-run.

7. **Run the app:**
   ```powershell
   python run.py
   ```
   Open `http://127.0.0.1:5000` and sign in with the admin account you created.

---

## Running Automated Tests

Tests use an isolated temporary SQLite database and never touch your real `instance/students.db`:

```powershell
pytest -v
```

---

## Deploying to the Internet with GitHub & Render

> **Important Security Notice:** Never commit `.env`, `instance/`, `*.db`, real student information, or passwords to GitHub. Render will generate `SECRET_KEY` and `DATABASE_URL` securely, and you will enter your admin credentials directly inside the Render Dashboard.

### Step 1 — Push Code Safely to GitHub

1. Initialize Git inside `C:\student-management-system`:
   ```powershell
   cd C:\student-management-system
   git init
   git branch -M main
   ```

2. Verify no secrets or database files are staged:
   ```powershell
   git status
   ```
   Confirm `.env`, `.venv/`, and `instance/students.db` do **not** appear in the output.

3. Commit your code:
   ```powershell
   git add .
   git commit -m "Prepare Student Management System for Render deployment"
   ```

4. Create a **new empty repository** on GitHub (recommend **Private** while testing, or Public for portfolio with no real data), then push:
   ```powershell
   git remote add origin https://github.com/<your-username>/<your-repo-name>.git
   git push -u origin main
   ```

### Step 2 — Deploy with Render Blueprint (`render.yaml`)

1. Sign in to [Render](https://dashboard.render.com/) using your GitHub account.
2. Click **New +** → **Blueprint**.
3. Select your GitHub repository containing `render.yaml`.
4. Render automatically detects:
   - **PostgreSQL database:** `student-management-db`
   - **Web service:** `student-management-system`
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** runs `flask --app run:app db-upgrade`, `flask --app run:app bootstrap-admin`, and starts **Gunicorn** bound to `0.0.0.0:$PORT`.
   - **Health check path:** `/health`
   - **Auto-generated secret:** `SECRET_KEY`
   - **Linked database URL:** `DATABASE_URL`
5. When prompted for the unsynced environment variables (`sync: false`), enter:
   - `ADMIN_USERNAME` — your chosen admin username (e.g., `sms_admin`)
   - `ADMIN_EMAIL` — your real admin email address
   - `ADMIN_PASSWORD` — a strong password (minimum 12+ characters recommended)
6. Click **Apply** and wait for the build and deploy logs to show **Live**.

### Step 3 — Verify After Deployment

1. Visit `https://<your-app>.onrender.com/health` — confirm it returns:
   ```json
   {
     "database": "connected",
     "engine": "postgresql",
     "status": "ok"
   }
   ```
2. Visit `https://<your-app>.onrender.com/` — confirm you are redirected to `/auth/login`.
3. Sign in with the `ADMIN_USERNAME` / `ADMIN_PASSWORD` you entered on Render.
4. *(Recommended)* After confirming login works, you may remove `ADMIN_PASSWORD` from Render's Environment tab (the hashed password is already stored safely in PostgreSQL!).
5. Add a test student (use fake demo data first), refresh, edit, search, and delete to verify PostgreSQL persistence end-to-end.

### Alternative: Manual Render Setup (without Blueprint)

If you prefer creating services manually:
1. Create a **PostgreSQL** database on Render and copy its **Internal Database URL**.
2. Create a **Web Service** connected to your GitHub repo:
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `flask --app run:app db-upgrade && flask --app run:app bootstrap-admin && gunicorn --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 60 run:app`
   - **Health Check Path:** `/health`
3. Set environment variables: `FLASK_ENV=production`, `PYTHON_VERSION=3.12.10`, `SECRET_KEY` (strong random value), `DATABASE_URL` (Internal Database URL), `AUTO_MIGRATE=false`, `SESSION_COOKIE_SECURE=true`, plus `ADMIN_USERNAME`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD`.

---

## Technology Stack

- **Backend:** Python 3, Flask 3, Flask-WTF, Werkzeug Security, Gunicorn
- **Database:** SQLite 3 (dev/tests) & PostgreSQL via `psycopg[binary]` (production)
- **Frontend:** HTML5, CSS3, JavaScript (ES6), Bootstrap 5.3, Bootstrap Icons
- **Testing:** pytest
- **Hosting:** GitHub + Render
