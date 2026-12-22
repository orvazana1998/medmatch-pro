import json
from pathlib import Path
from uuid import UUID

import streamlit as st
import streamlit.components.v1 as components

from services.activity import event, notifications, snapshot
from services.personal import STATES, rows, valid_url

source_component = components.declare_component(
    "medmatch_source", path=str(Path(__file__).with_name("source_link"))
)
S = st.session_state


def alerts(db, c, catalog, tracking, p, today):
    uid, sid, _ = S.auth
    prefs = rows(c, "SELECT baseline FROM mm_alert_settings WHERE uid=%s", (uid,))
    current = snapshot(catalog, today)
    updates = (
        notifications(json.loads(prefs[0]["baseline"]), current, catalog, tracking, p)
        if prefs
        else []
    )
    label = f"עדכונים אישיים · {len(updates)} חדשים" if updates else "עדכונים אישיים"
    with st.expander(label, expanded=bool(updates)):
        st.caption(
            "עדכונים באזור האישי על תקנים פתוחים לפי תחום ואזור ועל שינוי בזמינות של פריטים במעקב. אפשר לבטל בכל עת."
        )
        if not prefs:
            if st.button("הפעלת עדכונים אישיים"):
                c.execute(
                    "REPLACE INTO mm_alert_settings (uid,baseline) VALUES (%s,%s)",
                    (uid, json.dumps(current)),
                )
                event(c, uid, sid, "opt_in")
                db.commit()
                st.rerun()
            return
        for o, reason in updates:
            st.write(f"{reason} · {o['field']} · {o['institution']}")
        if not updates:
            st.caption("אין שינויים מאז הבדיקה האחרונה.")
        if updates and st.button("סימון כל העדכונים כנקראו"):
            c.execute(
                "UPDATE mm_alert_settings SET baseline=%s WHERE uid=%s",
                (json.dumps(current), uid),
            )
            db.commit()
            st.rerun()
        if st.button("ביטול עדכונים"):
            c.execute("DELETE FROM mm_alert_settings WHERE uid=%s", (uid,))
            event(c, uid, sid, "opt_out")
            db.commit()
            st.rerun()


def details(o, db, c, *, verified):
    uid, sid, _ = S.auth
    pid = o["id"]
    key = f"{sid}_{pid}"
    opened = S.get("detail") == key
    if st.button(
        "סגירת פרטים" if opened else "פרטים ופתיחת המקור", key="details_" + key
    ):
        if not opened:
            event(c, uid, sid, "view", {"pid": pid})
            db.commit()
        S.detail = None if opened else key
        st.rerun()
    if not opened:
        return
    rules = json.loads(o["criteria"])
    for field, label in [
        ("gpa", "ממוצע מינימלי"),
        ("years", "ניסיון בשנים"),
        ("certs", "הסמכות חובה"),
        ("skills", "מיומנויות חובה"),
    ]:
        if rules.get(field):
            value = rules[field]
            st.write(
                label
                + " · "
                + (", ".join(value) if isinstance(value, list) else str(value))
            )
    if rules.get("license"):
        st.caption("נדרש רישיון ישראלי לעסוק ברפואה")
    if not any(rules.values()):
        st.caption("תנאי הסף לא תועדו. יש לברר מול המחלקה.")
    url = o["official"] if verified else o.get("source")
    if valid_url(url):
        click = source_component(
            url=url,
            label="לפרטים ולהגשה במקור הרשמי" if verified else "למידע באתר המקור",
            key="source_" + key,
            default=None,
        )
        if not isinstance(click, str) or len(click) != 36:
            return
        try:
            UUID(click)
        except ValueError:
            return
        if S.get("clicked_" + key) != click:
            event(c, uid, sid, "source", {"pid": pid})
            db.commit()
            S["clicked_" + key] = click


def directory(catalog, db=None, c=None, tracking=None):
    entries = [
        o
        for o in catalog
        if o.get("source_type") in ("מסלול", "פרסום מחלקה", "בדיקה ידנית")
        and o["status"] in (0, 2)
        and valid_url(o["source"])
    ]
    if not entries:
        return
    st.subheader("מסלולי התמחות ופרסומים לבירור", anchor=False)
    st.caption(
        "כאן אפשר להכיר מחלקות ולעקוב אחריהן. אין אישור לתקן פתוח במסלולים האלה."
    )
    search = (
        st.text_input("חיפוש במסלולים", placeholder="תחום, מוסד או אזור")
        .strip()
        .casefold()
    )
    entries = [
        o
        for o in entries
        if all(
            word in " ".join([o["field"], o["institution"], o["region"]]).casefold()
            for word in search.split()
        )
    ]
    if not entries:
        st.info("לא נמצאו מסלולים. נסו שם תחום או אזור אחר.")
        return
    entries.sort(key=lambda o: (o["status"] != 2, o["field"], o["institution"]))
    st.caption(f"{len(entries)} מסלולים ופרסומים")
    o = st.selectbox(
        "בחירת מסלול לעיון",
        entries,
        format_func=lambda x: f"{x['field']} · {x['institution']} · {x['region']}",
    )
    with st.container(border=True, key="opening_directory"):
        st.write(f"{o['field']} · {o['institution']} · {o['region']}")
        st.caption(
            f"{STATES[o['status']]} · {o['source_type']} · בדיקת מקור {o['checked']}"
        )
        if db is None:
            st.link_button("למידע באתר המקור ↗", o["source"])
            return
        details(o, db, c, verified=False)
        if o["id"] in tracking:
            st.caption("כבר במעקב שלך")
        elif st.button("שמירת מסלול למעקב"):
            uid, sid, _ = S.auth
            c.execute(
                "INSERT INTO mm_tracking(uid,pid,step) VALUES (%s,%s,0)", (uid, o["id"])
            )
            event(c, uid, sid, "save", {"pid": o["id"]})
            db.commit()
            st.rerun()
