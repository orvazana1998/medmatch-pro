"""Candidate workspace. All writes use the caller's transaction."""

import csv
import json
import re
import secrets
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from algorithm.eligibility import check_eligibility
from algorithm.scoring import calculate_compatibility_score
from models.entities import Department, Intern

HASH = PasswordHasher()
SEED = Path(__file__).resolve().parents[1] / "opportunities.csv"
STATES = ["ממתין לאימות", "פתוח ומאומת", "תקן עתידי", "נסגר"]
STEPS = ["נשמרה", "הוגשה", "ממתין לתשובה", "זימון לראיון", "התקבל", "לא התקבל"]
SCHEMA = {
    "mm_alert_settings": "uid BIGINT PRIMARY KEY, baseline MEDIUMTEXT NOT NULL",
    "mm_users": """id BIGINT PRIMARY KEY AUTO_INCREMENT, email VARCHAR(254) UNIQUE,
        digest VARCHAR(255), kind VARCHAR(20) DEFAULT 'candidate', real_account INT DEFAULT 1,
        joined DATETIME, last_login DATETIME, failures INT DEFAULT 0, locked DATETIME,
        profile TEXT, enabled INT DEFAULT 1""",
    "mm_positions": """id VARCHAR(40) PRIMARY KEY, institution VARCHAR(200), field VARCHAR(150),
        region VARCHAR(80), source_type VARCHAR(30), source TEXT, official TEXT, published DATE, checked DATE,
        status INT, criteria TEXT, visible_since DATETIME""",
    "mm_tracking": """uid BIGINT, pid VARCHAR(40), step INT, reminder DATE, task TEXT,
        PRIMARY KEY(uid,pid)""",
    "mm_events": """uid BIGINT, sid VARCHAR(40), happened DATETIME, action VARCHAR(30),
        details MEDIUMTEXT, INDEX(uid,happened)""",
    "mm_feedback": "uid BIGINT PRIMARY KEY, relevance INT, helpful INT, clarity INT, reuse INT, wishes TEXT",
}


def rows(c, sql, args=()):
    c.execute(sql, args)
    return list(c.fetchall())


def migrate(c):
    existing = {next(iter(r.values())).lower() for r in rows(c, "SHOW TABLES")}
    for name, definition in SCHEMA.items():
        if name not in existing:
            c.execute(
                f"CREATE TABLE IF NOT EXISTS {name} ({definition}) DEFAULT CHARSET=utf8mb4"
            )
    with SEED.open(encoding="utf-8-sig") as f:
        for item in csv.DictReader(f):
            c.execute(
                """INSERT INTO mm_positions
                (id,institution,field,region,source_type,source,published,checked,status,criteria,official,visible_since)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW())
                ON DUPLICATE KEY UPDATE id=id""",
                (
                    item["id"],
                    item["institution"],
                    item["field"],
                    item["region"],
                    item["type"],
                    item["source"],
                    item["published"] or None,
                    item["checked"] or None,
                    item["status"],
                    json.dumps({"license": True} if item["id"] in ("14", "17") else {}),
                    item["source"] if item["status"] == "1" else "",
                ),
            )


def authenticate(c, email, password, register, real):
    email = email.strip().lower()
    if (
        not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)
        or len(email) > 254
        or not (12 if register else 1) <= len(password) <= 128
    ):
        return
    if register:
        c.execute(
            """INSERT INTO mm_users(email,digest,joined,real_account)
            VALUES (%s,%s,NOW(),%s) ON DUPLICATE KEY UPDATE id=id""",
            (email, HASH.hash(password), int(real)),
        )
        if c.rowcount != 1:
            return
    found = rows(
        c,
        """SELECT * FROM mm_users WHERE email=%s AND enabled=1
        AND (locked IS NULL OR locked<=NOW()) FOR UPDATE""",
        (email,),
    )
    if not found:
        return
    user = found[0]
    try:
        HASH.verify(user["digest"], password)
    except (VerificationError, InvalidHashError):
        c.execute(
            """UPDATE mm_users SET locked=IF(failures>=4,DATE_ADD(NOW(),INTERVAL 15 MINUTE),NULL),
            failures=MOD(failures+1,5) WHERE id=%s""",
            (user["id"],),
        )
        return
    c.execute(
        "UPDATE mm_users SET failures=0,locked=NULL,last_login=NOW() WHERE id=%s",
        (user["id"],),
    )
    return user["id"], secrets.token_hex(16), user["last_login"] or user["joined"]


def valid_url(url):
    try:
        parsed = urlsplit(url)
        return (
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and not parsed.username
            and not re.search(r"[\s\\]", url)
        )
    except ValueError:
        return False


def available(o, today):
    return (
        o["status"] == 1
        and valid_url(o["official"])
        and o["checked"] is not None
        and today - timedelta(days=14) <= o["checked"] <= today
    )


def split(value):
    return [s.strip() for s in value.split(",") if s.strip()]


def assess(p, o):
    rules = json.loads(o["criteria"])
    field = o["field"].split(" – ")[0]
    if field.startswith(("פנימית ", "כירורגיה ")):
        field = field.split()[0]
    interest = field in p["fields"] or o["field"] in p["fields"]
    nearby = o["region"] in p["regions"]
    intern = Intern(
        "self", "", field, p["gpa"] or 0, p["years"] or 0, p["certs"], p["skills"]
    )
    dept = Department(
        o["id"],
        "",
        o["institution"],
        o["field"],
        field,
        1,
        rules.get("gpa", 0),
        rules.get("years", 0),
        rules.get("certs", []),
        rules.get("skills", []),
        weights=dict(
            gpa=0.25, experience=0.25, certifications=0.25, skills=0.25, interview=0
        ),
    )
    gaps = check_eligibility(intern, dept).reasons
    unknown = [k for k in ("gpa", "years") if k in rules and p[k] is None]
    if unknown:
        gaps = [
            g
            for g in gaps
            if not any(
                g.startswith(v)
                for k, v in (("years", "ניסיון"), ("gpa", "ממוצע"))
                if k in unknown
            )
        ]
        gaps.append("יש להשלים נתוני ממוצע או ניסיון כדי לבדוק את הסף")
    if rules.get("license") and not p.get("israeli_license"):
        gaps.append("נדרש רישיון ישראלי לעסוק ברפואה")
    score = None
    if not gaps and all(rules.get(k) for k in ("gpa", "years", "certs", "skills")):
        score = round(calculate_compatibility_score(intern, dept).total, 1)
    notes = ["תחום מבוקש" if interest else "מחוץ לתחומים שנבחרו"]
    if rules.get("license") and p.get("israeli_license"):
        notes.append("רישיון ישראלי לפי הצהרתך")
    if nearby:
        notes.append("אזור מועדף")
    if score is None:
        notes.append("מידע חלקי • יש לברר דרישות מול המחלקה")
    return (not gaps, interest, nearby, score or 0), " · ".join(notes + gaps), score
