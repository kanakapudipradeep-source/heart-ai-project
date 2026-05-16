# ============================================================
# database.py — Heart Disease AI · Database Layer
# Updated to use PostgreSQL (Supabase) instead of SQLite
#
# Reads connection string from .env file:
#   DATABASE_URL=postgresql://postgres:password@host:5432/postgres
#
# All function signatures remain identical to the SQLite version
# so app.py requires zero changes.
# ============================================================

import hashlib
import random
import string
import os

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# ── Constants ─────────────────────────────────────────────────
ROLE_PATIENT = "patient"
ROLE_DOCTOR  = "doctor"

# ── Connection ────────────────────────────────────────────────

def get_connection():
    """
    Return a new PostgreSQL connection using DATABASE_URL from .env
    """
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL not set. "
            "Please add it to your .env file:\n"
            "DATABASE_URL=postgresql://postgres:PASSWORD@host:5432/postgres"
        )
    conn = psycopg2.connect(url)
    return conn


def init_db(conn=None):
    """
    Create all tables if they don't already exist.
    Safe to call on every startup.
    """
    if conn is None:
        conn = get_connection()

    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id     SERIAL PRIMARY KEY,
            name        TEXT    NOT NULL,
            email       TEXT    UNIQUE NOT NULL,
            password    TEXT    NOT NULL,
            role        TEXT    NOT NULL
                            CHECK(role IN ('patient', 'doctor')),
            doctor_code TEXT    UNIQUE,
            doctor_id   INTEGER REFERENCES users(user_id)
                            ON DELETE SET NULL
                            DEFERRABLE INITIALLY DEFERRED
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id            SERIAL PRIMARY KEY,
            user_id       INTEGER NOT NULL
                              REFERENCES users(user_id)
                              ON DELETE CASCADE,
            age           INTEGER,
            sex           INTEGER,
            cp            INTEGER,
            trestbps      INTEGER,
            chol          INTEGER,
            fbs           INTEGER,
            restecg       INTEGER,
            thalch        INTEGER,
            exang         INTEGER,
            oldpeak       REAL,
            ecg_condition TEXT,
            prediction    TEXT,
            probability   REAL,
            created_at    TIMESTAMP DEFAULT NOW()
        )
    """)

    conn.commit()


# ── Internal helpers ──────────────────────────────────────────

def _hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def _row_to_dict(cursor, row) -> dict:
    if row is None:
        return None
    cols = [desc[0] for desc in cursor.description]
    return dict(zip(cols, row))


def _generate_doctor_code(conn) -> str:
    cur = conn.cursor()
    chars = string.ascii_uppercase + string.digits
    while True:
        code = "DR-" + "".join(random.choices(chars, k=6))
        cur.execute("SELECT 1 FROM users WHERE doctor_code = %s", (code,))
        if not cur.fetchone():
            return code


# ── Auth ──────────────────────────────────────────────────────

def login_user(email: str, password: str, role: str):
    """
    Non-interactive login.
    Returns user_id on success, None on failure.
    """
    conn = get_connection()
    cur  = conn.cursor()
    cur.execute(
        """SELECT user_id FROM users
           WHERE email = %s AND password = %s AND role = %s""",
        (email, _hash(password), role)
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ── Doctor code lookup ────────────────────────────────────────

def get_doctor_by_code(conn, doctor_code: str):
    cur = conn.cursor()
    cur.execute(
        "SELECT user_id, name FROM users WHERE doctor_code = %s AND role = 'doctor'",
        (doctor_code.upper(),)
    )
    row = cur.fetchone()
    if not row:
        return None
    return {"user_id": row[0], "name": row[1]}


# ── Doctor-patient relationship ───────────────────────────────

def assign_patient_to_doctor(conn, patient_id: int, doctor_id: int):
    cur = conn.cursor()
    cur.execute(
        "SELECT doctor_id FROM users WHERE user_id = %s AND role = 'patient'",
        (patient_id,)
    )
    row = cur.fetchone()
    if not row:
        return "not_found"

    existing_doctor_id = row[0]
    if existing_doctor_id == doctor_id:
        return "already"
    if existing_doctor_id is not None and existing_doctor_id != doctor_id:
        return "conflict"

    cur.execute(
        "UPDATE users SET doctor_id = %s WHERE user_id = %s",
        (doctor_id, patient_id)
    )
    conn.commit()
    return "ok"


def unassign_patient(conn, patient_id: int, doctor_id: int):
    cur = conn.cursor()
    cur.execute(
        """UPDATE users SET doctor_id = NULL
           WHERE user_id = %s AND doctor_id = %s AND role = 'patient'""",
        (patient_id, doctor_id)
    )
    conn.commit()
    return cur.rowcount > 0


def link_to_doctor_by_code(conn, patient_id: int, doctor_code: str):
    doctor = get_doctor_by_code(conn, doctor_code)
    if not doctor:
        return "not_found"
    return assign_patient_to_doctor(conn, patient_id, doctor["user_id"])


# ── Doctor dashboard queries ──────────────────────────────────

def get_doctor_patients(conn, doctor_id: int):
    cur = conn.cursor()
    cur.execute("""
        SELECT
            u.user_id,
            u.name,
            u.email,
            (SELECT prediction  FROM patients p
             WHERE p.user_id = u.user_id
             ORDER BY p.id DESC LIMIT 1) AS latest_prediction,
            (SELECT probability FROM patients p
             WHERE p.user_id = u.user_id
             ORDER BY p.id DESC LIMIT 1) AS latest_probability,
            (SELECT created_at  FROM patients p
             WHERE p.user_id = u.user_id
             ORDER BY p.id DESC LIMIT 1) AS latest_scan_date,
            (SELECT COUNT(*)    FROM patients p
             WHERE p.user_id = u.user_id) AS total_scans
        FROM users u
        WHERE u.doctor_id = %s AND u.role = 'patient'
        ORDER BY u.name ASC
    """, (doctor_id,))
    rows = cur.fetchall()
    return [_row_to_dict(cur, r) for r in rows]


def search_patient_for_doctor(conn, doctor_id: int, query: str):
    cur  = conn.cursor()
    like = f"%{query}%"
    cur.execute("""
        SELECT user_id, name, email
        FROM users
        WHERE doctor_id = %s AND role = 'patient'
          AND (name ILIKE %s OR email ILIKE %s)
        ORDER BY name ASC
    """, (doctor_id, like, like))
    rows = cur.fetchall()
    return [_row_to_dict(cur, r) for r in rows]


def find_unassigned_patient(conn, query: str):
    cur  = conn.cursor()
    like = f"%{query}%"
    cur.execute("""
        SELECT user_id, name, email
        FROM users
        WHERE doctor_id IS NULL AND role = 'patient'
          AND (name ILIKE %s OR email ILIKE %s)
        ORDER BY name ASC
    """, (like, like))
    rows = cur.fetchall()
    return [_row_to_dict(cur, r) for r in rows]


# ── Patient record — write ────────────────────────────────────

def save_patient(conn, user_id: int, age, sex, cp, trestbps, chol,
                 fbs, restecg, thalch, exang, oldpeak,
                 ecg_condition: str, prediction_label: str,
                 probability: float):
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO patients (
            user_id, age, sex, cp, trestbps, chol, fbs, restecg,
            thalch, exang, oldpeak, ecg_condition, prediction, probability
        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        RETURNING id
    """, (
        user_id, age, sex, cp, trestbps, chol, fbs,
        restecg, thalch, exang, oldpeak,
        ecg_condition, prediction_label, float(probability)
    ))
    record_id = cur.fetchone()[0]
    conn.commit()
    return record_id


# ── Patient record — read ─────────────────────────────────────

def get_patient_by_id(conn, patient_id: int,
                      requesting_user_id: int, role: str):
    cur = conn.cursor()
    if role == ROLE_DOCTOR:
        cur.execute("""
            SELECT p.*
            FROM patients p
            JOIN users u ON p.user_id = u.user_id
            WHERE p.id = %s AND u.doctor_id = %s
        """, (patient_id, requesting_user_id))
    else:
        cur.execute(
            "SELECT * FROM patients WHERE id = %s AND user_id = %s",
            (patient_id, requesting_user_id)
        )
    row = cur.fetchone()
    return _row_to_dict(cur, row) if row else None


def get_my_records(conn, user_id: int):
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM patients WHERE user_id = %s ORDER BY id DESC",
        (user_id,)
    )
    rows = cur.fetchall()
    return [_row_to_dict(cur, r) for r in rows]


def get_patient_records_for_doctor(conn, patient_user_id: int,
                                   doctor_id: int):
    cur = conn.cursor()
    cur.execute("""
        SELECT p.*
        FROM patients p
        JOIN users u ON p.user_id = u.user_id
        WHERE p.user_id = %s AND u.doctor_id = %s
        ORDER BY p.id DESC
    """, (patient_user_id, doctor_id))
    rows = cur.fetchall()
    return [_row_to_dict(cur, r) for r in rows]


def get_high_risk_patients(conn, doctor_id: int, threshold: float = 0.75):
    cur = conn.cursor()
    cur.execute("""
        SELECT
            u.user_id, u.name, u.email,
            p.id AS scan_id, p.prediction,
            p.probability, p.created_at
        FROM users u
        JOIN patients p ON p.user_id = u.user_id
        WHERE u.doctor_id = %s
          AND p.id = (
              SELECT id FROM patients
              WHERE user_id = u.user_id
              ORDER BY id DESC LIMIT 1
          )
          AND p.probability >= %s
        ORDER BY p.probability DESC
    """, (doctor_id, threshold))
    rows = cur.fetchall()
    return [_row_to_dict(cur, r) for r in rows]


# ── Account info ──────────────────────────────────────────────

def get_user_info(conn, user_id: int):
    cur = conn.cursor()
    cur.execute("""
        SELECT
            u.user_id, u.name, u.email, u.role, u.doctor_code,
            d.name AS doctor_name,
            d.doctor_code AS assigned_doctor_code
        FROM users u
        LEFT JOIN users d ON u.doctor_id = d.user_id
        WHERE u.user_id = %s
    """, (user_id,))
    row = cur.fetchone()
    return _row_to_dict(cur, row) if row else None
