-- Migration 001 (SQLite): Create students table and indexes

CREATE TABLE IF NOT EXISTS students (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    roll_number     TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    full_name       TEXT    NOT NULL,
    email           TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    phone           TEXT    NOT NULL,
    gender          TEXT    NOT NULL CHECK (gender IN ('Male', 'Female', 'Other', 'Prefer not to say')),
    date_of_birth   TEXT    NOT NULL,
    department      TEXT    NOT NULL,
    course          TEXT    NOT NULL,
    year_of_study   INTEGER NOT NULL CHECK (year_of_study BETWEEN 1 AND 6),
    address         TEXT    NOT NULL,
    enrollment_date TEXT    NOT NULL,
    status          TEXT    NOT NULL DEFAULT 'Active' CHECK (status IN ('Active', 'Inactive')),
    created_at      TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_students_full_name ON students (full_name);
CREATE INDEX IF NOT EXISTS idx_students_department ON students (department);
CREATE INDEX IF NOT EXISTS idx_students_course ON students (course);
CREATE INDEX IF NOT EXISTS idx_students_status ON students (status);
CREATE INDEX IF NOT EXISTS idx_students_enrollment_date ON students (enrollment_date);
