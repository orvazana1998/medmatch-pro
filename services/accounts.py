import re

from services.personal import HASH, rows

ROLES = {"candidate": "מועמד", "hospital": "נציג בית חולים", "admin": "מנהל מערכת"}


def validation(email, password, creating):
    if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()):
        return "כתובת הדוא״ל אינה תקינה"
    if not password or len(password) > 128:
        return "יש להזין סיסמה באורך עד 128 תווים"
    if creating and (
        len(password) < 12
        or not any(ch.isalpha() for ch in password)
        or not any(ch.isdigit() for ch in password)
    ):
        return "הסיסמה חלשה. נדרשים לפחות 12 תווים, כולל אות וספרה."


def require_admin(c, uid):
    if not rows(
        c,
        """SELECT id FROM mm_users WHERE id=%s AND kind='admin' AND enabled=1
        AND (locked IS NULL OR locked<=NOW()) FOR UPDATE""",
        (uid,),
    ):
        raise PermissionError("נדרשת הרשאת מנהל")


def create(c, email, password, kind, real, actor=None):
    if actor is not None:
        require_admin(c, actor)
    elif kind not in ("candidate", "hospital"):
        raise PermissionError
    if kind not in ROLES:
        raise ValueError("תפקיד לא תקין")
    problem = validation(email, password, True)
    if problem:
        raise ValueError(problem)
    enabled = actor is not None or kind == "candidate"
    c.execute(
        """INSERT INTO mm_users(email,digest,kind,enabled,real_account,joined)
        VALUES (%s,%s,%s,%s,%s,NOW()) ON DUPLICATE KEY UPDATE id=id""",
        (email.strip().lower(), HASH.hash(password), kind, int(enabled), int(real)),
    )
    if c.rowcount != 1:
        raise ValueError("כתובת הדוא״ל כבר רשומה")
    return enabled


def manage(c, actor, target, kind, enabled, real, new_password):
    require_admin(c, actor)
    if actor == target or kind not in ROLES:
        raise PermissionError("אין לשנות את החשבון הפעיל")
    if new_password:
        problem = validation("user@example.org", new_password, True)
        if problem:
            raise ValueError(problem)
        c.execute(
            "UPDATE mm_users SET digest=%s WHERE id=%s",
            (HASH.hash(new_password), target),
        )
    c.execute(
        """UPDATE mm_users SET enabled=%s,kind=%s,real_account=%s,failures=0,locked=NULL
              WHERE id=%s""",
        (int(enabled), kind, int(real), target),
    )


def accounts(c, actor):
    require_admin(c, actor)
    return rows(
        c,
        """SELECT id,email,kind,enabled,real_account,
        CASE WHEN enabled=0 OR locked>NOW() THEN 1 ELSE 0 END AS blocked
        FROM mm_users ORDER BY email""",
    )
