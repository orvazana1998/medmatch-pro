"""Synthetic identities for the session-local database only."""

import json
from dataclasses import asdict

from models.entities import Department, Intern
from services.local import Demo
from services.personal import HASH, migrate, rows

ADMIN = "admin@medmatch.com"
PASSWORD = "MedMatchDemo!"
STAFF = ["hadassah", "ichilov", "sheba"]
HOSPITALS = ["הדסה עין כרם", "איכילוב", "שיבא"]
FIELDS = ["קרדיולוגיה", "ילדים", "פנימית"]
REGIONS = ["ירושלים", "מרכז", "מרכז"]


def seed(db):
    if not isinstance(db, Demo):
        raise ValueError("Seed requires a local demo")
    with db.cursor() as c:
        migrate(c)

        def account(email, kind, name, **attrs):
            if not rows(c, "SELECT id FROM mm_users WHERE email=%s", (email,)):
                c.execute(
                    """INSERT INTO mm_users(email,digest,kind,real_account,joined,profile)
                   VALUES (%s,%s,%s,0,NOW(),%s)""",
                    (
                        email,
                        HASH.hash("12345678" if kind == "admin" else PASSWORD),
                        kind,
                        json.dumps(dict(name=name, **attrs), ensure_ascii=False),
                    ),
                )

        account(ADMIN, "admin", "מנהל ההדגמה")
        for i, name in enumerate(["ד״ר עדי לביא", "ד״ר אורי ברק", "ד״ר שרון גל"]):
            hid = f"H{i + 1}"
            account(
                STAFF[i] + "@example.org",
                "hospital",
                name,
                hospital_id=hid,
                hospital=HOSPITALS[i],
                position="רכזת התמחות" if i != 1 else "רכז התמחות",
            )
            d = Department(
                f"D{i + 1}",
                hid,
                HOSPITALS[i],
                FIELDS[i],
                FIELDS[i],
                [1, 2, 2][i],
                80,
                1,
                ["BLS"],
                ["החייאה"],
                REGIONS[i],
            )
            c.execute(
                "INSERT OR IGNORE INTO hospitals VALUES (?,?,?)",
                (hid, d.hospital_name, d.region),
            )
            c.execute(
                "INSERT OR IGNORE INTO departments VALUES (?,?,?,?,?,?,?,?,?,?)",
                (
                    d.department_id,
                    hid,
                    d.department_name,
                    d.required_specialty,
                    d.capacity,
                    80,
                    1,
                    json.dumps(d.required_certifications),
                    json.dumps(d.required_skills),
                    json.dumps(d.weights),
                ),
            )
        for i, name in enumerate(
            ["יעל לוי", "איתי גפן", "נועה מזרחי", "רותם שחר", "אמיר כהן"], 1
        ):
            j = (i - 1) % 3
            intern = Intern(
                f"I{i}",
                name,
                FIELDS[j],
                96 - i,
                3 if i == 1 else 1 + i / 2,
                ["BLS", "ACLS"],
                ["החייאה", "אק״ג"],
                REGIONS[j],
                95 - i,
            )
            account(
                f"candidate{i}@example.org",
                "candidate",
                name,
                intern_id=intern.intern_id,
                phone=f"050000000{i}",
                stage="רופא בעל רישיון",
                israeli_license=True,
                school="האוניברסיטה העברית",
                fields=[intern.specialty],
                regions=[intern.region],
                certs=intern.certifications,
                skills=intern.skills,
                years=intern.experience_years,
                gpa=intern.gpa,
                start="2027-07-01",
            )
            c.execute(
                "INSERT OR IGNORE INTO interns VALUES (?,?,?,?,?,?,?,?,?)",
                tuple(
                    json.dumps(v) if isinstance(v, list) else v
                    for v in asdict(intern).values()
                ),
            )
    db.commit()
