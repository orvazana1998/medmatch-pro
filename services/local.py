"""Session-owned SQLite demo. Only fixed SQL statements from our repositories are adapted."""

import re
import sqlite3
import weakref
from datetime import date, datetime

sqlite3.register_adapter(datetime, lambda x: x.isoformat(" "))
sqlite3.register_adapter(date, date.isoformat)
sqlite3.register_converter("DATE", lambda x: date.fromisoformat(x.decode()))
sqlite3.register_converter("DATETIME", lambda x: datetime.fromisoformat(x.decode()))

GROUP_SCHEMA = """
CREATE TABLE hospitals(hospital_id TEXT PRIMARY KEY,hospital_name TEXT,region TEXT);
CREATE TABLE departments(department_id TEXT PRIMARY KEY,hospital_id TEXT,department_name TEXT,
 required_specialty TEXT,capacity INTEGER,minimum_gpa REAL,minimum_experience REAL,
 required_certifications TEXT,required_skills TEXT,weights TEXT);
CREATE TABLE interns(intern_id TEXT PRIMARY KEY,full_name TEXT,specialty TEXT,gpa REAL,
 experience_years REAL, certifications TEXT, skills TEXT, region TEXT, interview_score REAL);
CREATE TABLE matching_runs(run_id INTEGER PRIMARY KEY,run_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
 total_candidates INTEGER,matched_candidates INTEGER,match_rate REAL,fill_rate REAL,
 avg_compatibility REAL,blocking_pairs INTEGER,runtime_seconds REAL);
CREATE TABLE matching_assignments(run_id INTEGER,intern_id TEXT,department_id TEXT,
 compatibility_score REAL, department_rank INTEGER);
"""


def dialect(sql):
    if sql == "SHOW TABLES":
        return "SELECT name FROM sqlite_master WHERE type='table'"
    sql = sql.replace("BIGINT PRIMARY KEY AUTO_INCREMENT", "INTEGER PRIMARY KEY")
    sql = sql.replace(" DEFAULT CHARSET=utf8mb4", "").replace(
        ", INDEX(uid,happened)", ""
    )
    sql = (
        sql.replace(" FOR UPDATE", "")
        .replace("%s", "?")
        .replace("CURRENT_DATE()", "CURRENT_DATE")
    )
    sql = sql.replace(
        "DATE_ADD(NOW(),INTERVAL 15 MINUTE)", "datetime('now','+15 minutes')"
    )
    sql = re.sub(
        r"DATE_SUB\(NOW\(\),INTERVAL (\d+) DAY\)", r"datetime('now','-\1 days')", sql
    )
    sql = sql.replace("NOW()", "CURRENT_TIMESTAMP").replace("IF(", "IIF(")
    if "ON DUPLICATE KEY UPDATE" in sql:
        prefix, updates = sql.split("ON DUPLICATE KEY UPDATE")
        if updates.strip() == "id=id":
            return prefix + " ON CONFLICT DO NOTHING"
        return (
            prefix
            + " ON CONFLICT DO UPDATE SET "
            + re.sub(r"VALUES\((\w+)\)", r"excluded.\1", updates)
        )
    return sql


class Cursor(sqlite3.Cursor):
    def execute(self, sql, args=()):
        return super().execute(dialect(sql), args)

    def executemany(self, sql, args):
        return super().executemany(dialect(sql), args)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class Demo:
    def __init__(self):
        self.conn = sqlite3.connect(
            ":memory:", check_same_thread=False, detect_types=sqlite3.PARSE_DECLTYPES
        )
        self.dispose = weakref.finalize(self, self.conn.close)
        self.conn.row_factory = lambda c, row: dict(
            zip([d[0] for d in c.description], row)
        )
        self.conn.create_function("MOD", 2, lambda a, b: a % b)
        self.conn.executescript(GROUP_SCHEMA)

    def cursor(self):
        return self.conn.cursor(Cursor)

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        # The Streamlit session owns the underlying connection.
        if self.conn.in_transaction:
            self.rollback()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
