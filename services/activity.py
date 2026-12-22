"""Candidate activity is recorded within the same transaction as the action."""

import json

from services.personal import STATES, assess, available, rows

ACTIVE = ("view", "source", "save", "remove", "track", "profile", "match", "feedback")


def event(c, uid, sid, action, details=None):
    c.execute(
        "INSERT INTO mm_events (uid,sid,happened,action,details) VALUES (%s,%s,NOW(),%s,%s)",
        (uid, sid, action, json.dumps(details, ensure_ascii=False)),
    )


def usage(c):
    base = """ FROM mm_events e JOIN mm_users u ON u.id=e.uid
             WHERE u.real_account=1 AND u.kind='candidate' """
    meaningful = base + " AND action IN (" + ",".join(["%s"] * len(ACTIVE)) + ")"
    windows = ",".join(
        f"COUNT(DISTINCT CASE WHEN happened>=DATE_SUB(NOW(),INTERVAL {days} DAY) THEN uid END) AS active{days}"
        for days in (1, 7, 30)
    )
    metrics = rows(
        c,
        "SELECT "
        + windows
        + """,COUNT(DISTINCT sid) AS visits,
        COUNT(DISTINCT CASE WHEN DATE(happened)>DATE(joined) THEN uid END) AS retained"""
        + meaningful,
        ACTIVE,
    )[0]
    counts = rows(c, "SELECT action,COUNT(*) AS total" + base + " GROUP BY action")
    return metrics, {r["action"]: r["total"] for r in counts}


def snapshot(catalog, today):
    return {
        o["id"]: [
            1 if available(o, today) else (0 if o["status"] == 1 else o["status"]),
            str(o.get("visible_since")),
        ]
        for o in catalog
    }


def notifications(previous, current, catalog, tracking, profile):
    updates = []
    for o in catalog:
        pid = o["id"]
        status = current[pid][0]
        before = previous.get(pid)
        if before == current[pid]:
            continue
        if pid in tracking and before and status != before[0]:
            updates.append((o, "זמינות השתנתה · " + STATES[status]))
        elif status == 1 and profile.get("fields"):
            rank, _, _ = assess(profile, o)
            if (
                rank[0]
                and rank[1]
                and (not profile.get("regions") or rank[2] or o["region"] == "ארצי")
            ):
                updates.append((o, "התאמה חדשה"))
    return updates
