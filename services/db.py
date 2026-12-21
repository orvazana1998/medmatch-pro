from __future__ import annotations

import json
import logging
import sqlite3
from typing import Any, List

import certifi
import pandas as pd
import pymysql
import streamlit as st
from sqlalchemy.exc import TimeoutError as PoolTimeout
from sqlalchemy.pool import QueuePool

from models.entities import Department, Intern

log = logging.getLogger(__name__)
DB_ERRORS = (
    PoolTimeout,
    pymysql.MySQLError,
    sqlite3.Error,
    OSError,
    ValueError,
    TypeError,
)


@st.cache_resource
def pool():
    return QueuePool(_remote, pool_size=4, max_overflow=4, recycle=300, timeout=8)


def get_connection():
    demo = st.session_state.get("_demo")
    if demo is not None:
        return demo
    return pool().connect()


def _remote() -> pymysql.connections.Connection:
    """Create a TLS-secured connection to TiDB Cloud using Streamlit secrets."""
    cfg = st.secrets["tidb"]
    return pymysql.connect(
        host=cfg["host"],
        port=int(cfg.get("port", 4000)),
        user=cfg["user"],
        password=cfg["password"],
        database=cfg.get("database", "medmatch"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        ssl_ca=certifi.where(),
        ssl_verify_cert=True,
        ssl_verify_identity=True,
        connect_timeout=8,
        autocommit=False,
    )


def _parse_json_field(value: Any, default: Any) -> Any:
    if value is None:
        return default
    if isinstance(value, type(default)):
        return value
    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, type(default)) else default
    except (ValueError, TypeError):
        log.warning("Invalid JSON column")
        return default


def fetch_hospitals() -> pd.DataFrame:
    """Return all hospitals from TiDB as a DataFrame."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT h.hospital_id,
                       h.hospital_name,
                       h.region,
                       COUNT(d.department_id) AS departments_count,
                       COALESCE(SUM(d.capacity), 0) AS total_capacity
                FROM hospitals h
                LEFT JOIN departments d ON h.hospital_id = d.hospital_id
                GROUP BY h.hospital_id, h.hospital_name, h.region
                ORDER BY h.hospital_id
                """
            )
            rows = cur.fetchall()
        return pd.DataFrame(rows)
    finally:
        conn.close()


def fetch_departments() -> List[Department]:
    """Load all departments joined with their hospital metadata."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT d.department_id,
                       d.hospital_id,
                       h.hospital_name,
                       d.department_name,
                       d.required_specialty,
                       d.capacity,
                       d.minimum_gpa,
                       d.minimum_experience,
                       d.required_certifications,
                       d.required_skills,
                       h.region,
                       d.weights
                FROM departments d
                JOIN hospitals h ON d.hospital_id = h.hospital_id
                ORDER BY d.department_id
                """
            )
            rows = cur.fetchall()

        departments: List[Department] = []
        for r in rows:
            departments.append(
                Department(
                    department_id=r["department_id"],
                    hospital_id=r["hospital_id"],
                    hospital_name=r["hospital_name"],
                    department_name=r["department_name"],
                    required_specialty=r["required_specialty"],
                    capacity=int(r["capacity"]),
                    minimum_gpa=float(r["minimum_gpa"]),
                    minimum_experience=float(r["minimum_experience"]),
                    required_certifications=_parse_json_field(
                        r["required_certifications"], []
                    ),
                    required_skills=_parse_json_field(r["required_skills"], []),
                    region=r["region"],
                    weights=_parse_json_field(r["weights"], {}),
                )
            )
        return departments
    finally:
        conn.close()


def fetch_interns() -> List[Intern]:
    """Load all interns from TiDB."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT intern_id, full_name, specialty, gpa, experience_years,
                       certifications, skills, region, interview_score
                FROM interns
                ORDER BY intern_id
                """
            )
            rows = cur.fetchall()

        interns: List[Intern] = []
        for r in rows:
            interns.append(
                Intern(
                    intern_id=r["intern_id"],
                    full_name=r["full_name"],
                    specialty=r["specialty"],
                    gpa=float(r["gpa"]),
                    experience_years=float(r["experience_years"]),
                    certifications=_parse_json_field(r["certifications"], []),
                    skills=_parse_json_field(r["skills"], []),
                    region=r["region"],
                    interview_score=float(r["interview_score"]),
                )
            )
        return interns
    finally:
        conn.close()


def save_intern(intern: Intern) -> None:
    """Insert or update a single intern in TiDB."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO interns (
                    intern_id, full_name, specialty, gpa, experience_years,
                    certifications, skills, region, interview_score
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    full_name = VALUES(full_name),
                    specialty = VALUES(specialty),
                    gpa = VALUES(gpa),
                    experience_years = VALUES(experience_years),
                    certifications = VALUES(certifications),
                    skills = VALUES(skills),
                    region = VALUES(region),
                    interview_score = VALUES(interview_score)
                """,
                (
                    intern.intern_id,
                    intern.full_name,
                    intern.specialty,
                    intern.gpa,
                    intern.experience_years,
                    json.dumps(intern.certifications, ensure_ascii=False),
                    json.dumps(intern.skills, ensure_ascii=False),
                    intern.region,
                    intern.interview_score,
                ),
            )
        conn.commit()
    except DB_ERRORS:
        log.exception("Database operation failed")
        conn.rollback()
        raise
    finally:
        conn.close()


def save_department(dept: Department) -> None:
    """Upsert the hospital and insert/update the department in TiDB."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO hospitals (hospital_id, hospital_name, region)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    hospital_name = VALUES(hospital_name),
                    region = VALUES(region)
                """,
                (dept.hospital_id, dept.hospital_name, dept.region),
            )
            cur.execute(
                """
                INSERT INTO departments (
                    department_id, hospital_id, department_name, required_specialty,
                    capacity, minimum_gpa, minimum_experience,
                    required_certifications, required_skills, weights
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    hospital_id = VALUES(hospital_id),
                    department_name = VALUES(department_name),
                    required_specialty = VALUES(required_specialty),
                    capacity = VALUES(capacity),
                    minimum_gpa = VALUES(minimum_gpa),
                    minimum_experience = VALUES(minimum_experience),
                    required_certifications = VALUES(required_certifications),
                    required_skills = VALUES(required_skills),
                    weights = VALUES(weights)
                """,
                (
                    dept.department_id,
                    dept.hospital_id,
                    dept.department_name,
                    dept.required_specialty,
                    dept.capacity,
                    dept.minimum_gpa,
                    dept.minimum_experience,
                    json.dumps(dept.required_certifications, ensure_ascii=False),
                    json.dumps(dept.required_skills, ensure_ascii=False),
                    json.dumps(dept.weights, ensure_ascii=False),
                ),
            )
        conn.commit()
    except DB_ERRORS:
        log.exception("Database operation failed")
        conn.rollback()
        raise
    finally:
        conn.close()


def save_bulk_data(interns: List[Intern], departments: List[Department]) -> None:
    """Replace current interns/departments/hospitals in TiDB with a bulk dataset."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM matching_assignments")
            cur.execute("DELETE FROM matching_runs")
            cur.execute("DELETE FROM departments")
            cur.execute("DELETE FROM hospitals")
            cur.execute("DELETE FROM interns")

            seen_hospitals = {}
            for d in departments:
                seen_hospitals[d.hospital_id] = (
                    d.hospital_id,
                    d.hospital_name,
                    d.region,
                )

            if seen_hospitals:
                cur.executemany(
                    "INSERT INTO hospitals (hospital_id, hospital_name, region) VALUES (%s, %s, %s)",
                    list(seen_hospitals.values()),
                )

            if departments:
                cur.executemany(
                    """
                    INSERT INTO departments (
                        department_id, hospital_id, department_name, required_specialty,
                        capacity, minimum_gpa, minimum_experience,
                        required_certifications, required_skills, weights
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    [
                        (
                            d.department_id,
                            d.hospital_id,
                            d.department_name,
                            d.required_specialty,
                            d.capacity,
                            d.minimum_gpa,
                            d.minimum_experience,
                            json.dumps(d.required_certifications, ensure_ascii=False),
                            json.dumps(d.required_skills, ensure_ascii=False),
                            json.dumps(d.weights, ensure_ascii=False),
                        )
                        for d in departments
                    ],
                )

            if interns:
                cur.executemany(
                    """
                    INSERT INTO interns (
                        intern_id, full_name, specialty, gpa, experience_years,
                        certifications, skills, region, interview_score
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    [
                        (
                            i.intern_id,
                            i.full_name,
                            i.specialty,
                            i.gpa,
                            i.experience_years,
                            json.dumps(i.certifications, ensure_ascii=False),
                            json.dumps(i.skills, ensure_ascii=False),
                            i.region,
                            i.interview_score,
                        )
                        for i in interns
                    ],
                )
        conn.commit()
    except DB_ERRORS:
        log.exception("Database operation failed")
        conn.rollback()
        raise
    finally:
        conn.close()


def clear_database() -> None:
    """Delete all records from all MedMatch tables in TiDB."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM matching_assignments")
            cur.execute("DELETE FROM matching_runs")
            cur.execute("DELETE FROM departments")
            cur.execute("DELETE FROM hospitals")
            cur.execute("DELETE FROM interns")
        conn.commit()
    except DB_ERRORS:
        log.exception("Database operation failed")
        conn.rollback()
        raise
    finally:
        conn.close()


def save_matching_run(bundle) -> int:
    """Save a matching run summary and all its assignments to TiDB. Returns run_id."""
    conn = get_connection()
    try:
        m = bundle.metrics
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO matching_runs (
                    total_candidates, matched_candidates, match_rate,
                    fill_rate, avg_compatibility, blocking_pairs, runtime_seconds
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    int(m["total_candidates"]),
                    int(m["matched_candidates"]),
                    float(m["match_rate"]),
                    float(m["fill_rate"]),
                    float(m["average_compatibility"]),
                    int(m["blocking_pairs"]),
                    float(m["runtime_seconds"]),
                ),
            )
            run_id = int(cur.lastrowid)

            assignments = [
                (
                    run_id,
                    intern_id,
                    dept_id,
                    float(bundle.scores[(intern_id, dept_id)]),
                    int(bundle.department_rankings[dept_id][intern_id]),
                )
                for intern_id, dept_id in bundle.result.matches.items()
            ]
            if assignments:
                cur.executemany(
                    """
                    INSERT INTO matching_assignments (
                        run_id, intern_id, department_id, compatibility_score, department_rank
                    ) VALUES (%s, %s, %s, %s, %s)
                    """,
                    assignments,
                )
        conn.commit()
        return run_id
    except DB_ERRORS:
        log.exception("Database operation failed")
        conn.rollback()
        raise
    finally:
        conn.close()


def fetch_matching_runs() -> pd.DataFrame:
    """Return all saved matching runs ordered by newest first."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT run_id,
                       run_timestamp,
                       total_candidates,
                       matched_candidates,
                       ROUND(match_rate, 1) AS match_rate,
                       ROUND(fill_rate, 1) AS fill_rate,
                       ROUND(avg_compatibility, 1) AS avg_compatibility,
                       blocking_pairs,
                       ROUND(runtime_seconds, 6) AS runtime_seconds
                FROM matching_runs
                ORDER BY run_id DESC
                """
            )
            rows = cur.fetchall()
        return pd.DataFrame(rows)
    finally:
        conn.close()


def fetch_run_assignments(run_id: int) -> pd.DataFrame:
    """Return detailed assignments for a specific matching run."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT a.intern_id AS InternID,
                       i.full_name AS InternName,
                       h.hospital_name AS Hospital,
                       d.department_name AS Department,
                       a.compatibility_score AS CompatibilityScore,
                       a.department_rank AS DepartmentRank
                FROM matching_assignments a
                JOIN interns i ON a.intern_id = i.intern_id
                JOIN departments d ON a.department_id = d.department_id
                JOIN hospitals h ON d.hospital_id = h.hospital_id
                WHERE a.run_id = %s
                ORDER BY h.hospital_name, d.department_name, a.department_rank
                """,
                (run_id,),
            )
            rows = cur.fetchall()
        return pd.DataFrame(rows)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Record management (edit / delete)
# ---------------------------------------------------------------------------


def update_intern(intern: Intern) -> None:
    """Update an existing intern's professional data in TiDB (ID is immutable)."""
    save_intern(intern)


def update_department(dept: Department) -> None:
    """Update an existing department (and its hospital metadata) in TiDB.

    If the department was moved to another hospital, the previous hospital is
    removed when it no longer has any departments.
    """
    save_department(dept)
    _delete_orphan_hospitals()


def delete_intern(intern_id: str) -> None:
    """Delete an intern and its historical assignment rows from TiDB."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM matching_assignments WHERE intern_id = %s", (intern_id,)
            )
            cur.execute("DELETE FROM interns WHERE intern_id = %s", (intern_id,))
        conn.commit()
    except DB_ERRORS:
        log.exception("Database operation failed")
        conn.rollback()
        raise
    finally:
        conn.close()


def delete_department(department_id: str) -> None:
    """Delete a department (and its historical assignment rows) from TiDB.

    The parent hospital is removed as well when it is left without departments.
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM matching_assignments WHERE department_id = %s",
                (department_id,),
            )
            cur.execute(
                "DELETE FROM departments WHERE department_id = %s", (department_id,)
            )
            cur.execute(
                """
                DELETE FROM hospitals
                WHERE hospital_id NOT IN (SELECT DISTINCT hospital_id FROM departments)
                """
            )
        conn.commit()
    except DB_ERRORS:
        log.exception("Database operation failed")
        conn.rollback()
        raise
    finally:
        conn.close()


def _delete_orphan_hospitals() -> None:
    """Remove hospitals that no longer have any departments."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                DELETE FROM hospitals
                WHERE hospital_id NOT IN (SELECT DISTINCT hospital_id FROM departments)
                """
            )
        conn.commit()
    except DB_ERRORS:
        log.exception("Database operation failed")
        conn.rollback()
        raise
    finally:
        conn.close()
