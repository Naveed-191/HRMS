-- =====================================================================
-- SEMI-HRMS  |  all tables (Employees, Leave, Attendance)
-- Run once in pgAdmin (Query Tool) on the same database as `employees`.
-- Safe to run again: everything uses IF NOT EXISTS / ON CONFLICT.
-- =====================================================================

-- ---------- Module 1: Employee Management ----------
CREATE TABLE IF NOT EXISTS employees (
    id            SERIAL PRIMARY KEY,
    first_name    VARCHAR(100) NOT NULL,
    last_name     VARCHAR(100) NOT NULL,
    email         VARCHAR(150) NOT NULL,
    department    VARCHAR(100),
    designation   VARCHAR(100),
    salary        NUMERIC(12, 2),
    joining_date  DATE DEFAULT CURRENT_DATE,
    CONSTRAINT employees_email_key UNIQUE (email)
);

-- ---------- Module 2: Leave Management ----------

-- How many days of each leave type an employee gets per year.
CREATE TABLE IF NOT EXISTS leave_policy (
    leave_type     VARCHAR(20) PRIMARY KEY,
    days_per_year  INT NOT NULL CHECK (days_per_year >= 0)
);

INSERT INTO leave_policy (leave_type, days_per_year) VALUES
    ('annual', 14),
    ('casual', 10)
ON CONFLICT (leave_type) DO NOTHING;

-- Every leave request (pending / approved / rejected).
CREATE TABLE IF NOT EXISTS leave_requests (
    id           SERIAL PRIMARY KEY,
    employee_id  INT NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    leave_type   VARCHAR(20) NOT NULL REFERENCES leave_policy(leave_type),
    start_date   DATE NOT NULL,
    end_date     DATE NOT NULL,
    days         INT  NOT NULL CHECK (days > 0),          -- working days (Mon-Sat)
    reason       TEXT,
    status       VARCHAR(20) NOT NULL DEFAULT 'pending'
                 CHECK (status IN ('pending', 'approved', 'rejected')),
    reviewed_by  VARCHAR(100),
    review_note  TEXT,
    applied_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    reviewed_at  TIMESTAMPTZ,
    CHECK (end_date >= start_date)
);

CREATE INDEX IF NOT EXISTS idx_leave_employee_status ON leave_requests (employee_id, status);
CREATE INDEX IF NOT EXISTS idx_leave_dates           ON leave_requests (start_date, end_date);


-- ---------- Module 3: Attendance Management ----------

-- One row per employee per working day.
CREATE TABLE IF NOT EXISTS attendance (
    id            SERIAL PRIMARY KEY,
    employee_id   INT  NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    work_date     DATE NOT NULL,
    check_in      TIMESTAMPTZ NOT NULL,
    check_out     TIMESTAMPTZ,
    work_minutes  INT,
    is_late       BOOLEAN NOT NULL DEFAULT false,
    late_minutes  INT     NOT NULL DEFAULT 0,
    status        VARCHAR(20) NOT NULL DEFAULT 'Present'
                  CHECK (status IN ('Present', 'Absent', 'Leave', 'Half Day')),
    UNIQUE (employee_id, work_date)                        -- one check-in per day
);

CREATE INDEX IF NOT EXISTS idx_attendance_date ON attendance (work_date);

-- Keep existing databases aligned with the attendance statuses used by n8n.
ALTER TABLE attendance DROP CONSTRAINT IF EXISTS attendance_status_check;
ALTER TABLE attendance ADD CONSTRAINT attendance_status_check
    CHECK (status IN ('Present', 'Absent', 'Leave', 'Half Day'));
