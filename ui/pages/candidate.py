import json
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from config import KNOWN_CERTIFICATIONS, KNOWN_SKILLS
from services.personal import STEPS, assess, rows
from ui.components import empty_state, render_table, style_plotly
from ui.pages.auth import finish

S = st.session_state


def search(items):
    a, b, d = st.columns(3)
    for col, label, key in [
        (a, "תחום", "field"),
        (b, "מוסד או עיר", "institution"),
        (d, "אזור", "region"),
    ]:
        choice = col.selectbox(label, ["הכול"] + sorted({x[key] for x in items}))
        if choice != "הכול":
            items = [x for x in items if x[key] == choice]
    return items


def title(o):
    return f"{o['field']}  ·  {o['institution']}"


def listing(o):
    st.subheader(title(o))
    st.caption(
        f"{o['region']}  •  פורסם {o['published'] or 'במועד לא ידוע'}  •  אומת {o['checked']}"
    )
    if json.loads(o["criteria"]).get("license"):
        st.caption("דרישה שפורסמה • רישיון ישראלי לעסוק ברפואה")
    st.link_button("לפרטים ולהגשה במקור הרשמי ↗", o["official"])


def profile(p, fields, regions):
    def multi(label, options, key):
        values = p.get(key, [])
        return st.multiselect(
            label,
            sorted(set(options) | set(values)),
            default=values,
            accept_new_options=True,
        )

    stages = ["סטודנט לרפואה", "סטאז׳ר", "רופא בעל רישיון"]
    with st.form("professional"):
        a, b = st.columns(2)
        with a:
            name = st.text_input("שם מלא", p.get("name", ""))
            phone = st.text_input("טלפון", p.get("phone", ""))
            stage = st.selectbox(
                "שלב מקצועי", stages, index=stages.index(p.get("stage", stages[0]))
            )
            licensed = st.checkbox(
                "ברשותי רישיון ישראלי לעסוק ברפואה", p.get("israeli_license", False)
            )
            school = st.text_input("מוסד לימודים", p.get("school", ""))
            interests = multi("תחומים מבוקשים", fields, "fields")
            areas = multi("אזורים מועדפים", regions, "regions")
        with b:
            gpa = st.number_input(
                "ממוצע (רשות)",
                0.0,
                100.0,
                value=float(p["gpa"]) if p.get("gpa") is not None else None,
            )
            years = st.number_input(
                "שנות ניסיון",
                0.0,
                80.0,
                value=float(p["years"]) if p.get("years") is not None else None,
            )
            certs = multi("הסמכות", KNOWN_CERTIFICATIONS, "certs")
            skills = multi("מיומנויות", KNOWN_SKILLS, "skills")
            start = st.date_input(
                "זמינות", value=p.get("start") and date.fromisoformat(p["start"])
            )
        if st.form_submit_button("שמירת פרופיל", type="primary"):
            if name.strip() and interests:
                return dict(
                    name=name,
                    phone=phone,
                    stage=stage,
                    israeli_license=licensed,
                    school=school,
                    fields=interests,
                    regions=areas,
                    gpa=gpa,
                    years=years,
                    certs=certs,
                    skills=skills,
                    start=start.isoformat() if start else None,
                )
            st.warning("יש למלא שם ולבחור תחום אחד לפחות.")


def candidate(db, c, user, catalog, items, today):
    uid, sid, last = S.auth

    def record(action, payload=None):
        c.execute(
            "INSERT INTO mm_events VALUES (%s,%s,NOW(),%s,%s)",
            (uid, sid, action, json.dumps(payload, ensure_ascii=False)),
        )
        finish(
            db,
            {
                "profile": "הפרופיל עודכן",
                "feedback": "תודה על המשוב",
                "save": "ההזדמנות נשמרה",
                "track": "המעקב עודכן",
                "remove": "ההזדמנות הוסרה",
                "match": "הדירוג נשמר בהיסטוריה",
            }[action],
        )

    p = json.loads(user["profile"] or "{}")
    tracking = {
        r["pid"]: r for r in rows(c, "SELECT * FROM mm_tracking WHERE uid=%s", (uid,))
    }
    st.header("האזור האישי")
    keys = [
        "name",
        "phone",
        "stage",
        "school",
        "fields",
        "regions",
        "gpa",
        "years",
        "skills",
        "certs",
        "start",
    ]
    percent = round(100 * sum(p.get(k) not in (None, "", []) for k in keys) / len(keys))
    st.progress(percent, text=f"השלמת פרופיל • {percent}%")
    if p.get("intern_id") and not S.get("demo_replaced"):
        latest = rows(
            c, "SELECT run_id FROM matching_runs ORDER BY run_id DESC LIMIT 1"
        )
        if latest:
            result = rows(
                c,
                """SELECT hospital_name,department_name FROM matching_assignments a
                 JOIN departments d ON d.department_id=a.department_id JOIN hospitals h ON h.hospital_id=d.hospital_id
                 WHERE a.run_id=%s AND a.intern_id=%s""",
                (latest[0]["run_id"], p["intern_id"]),
            )
            if result:
                st.success(
                    f"שיבוץ אחרון • {result[0]['hospital_name']} / {result[0]['department_name']}"
                )
            else:
                st.info("לא נמצא שיבוץ עבורך בהרצה האחרונה")
        else:
            st.caption("עדיין לא בוצע שיבוץ קבוצתי")
    else:
        st.caption("החשבון אינו מקושר כרגע למחזור שיבוץ קבוצתי.")
    if tracking:
        counts = pd.Series([STEPS[t["step"]] for t in tracking.values()]).value_counts()
        st.plotly_chart(
            style_plotly(
                px.bar(
                    x=counts.index,
                    y=counts.values,
                    labels={"x": "שלב", "y": "מועמדויות"},
                ),
                220,
            )
        )
    st.caption("ההמלצות הן הערכה בלבד. קבלה ושיבוץ רשמי מחייבים השתתפות של המוסד.")
    S.setdefault("candidate_nav", "התאמות" if p.get("fields") else "פרופיל")
    page = st.radio(
        "ניווט",
        ["התאמות", "מעקב", "פרופיל", "היסטוריה", "משוב"],
        horizontal=True,
        key="candidate_nav",
    )
    if page == "פרופיל":
        st.text(user["email"])
        updated = profile(
            p,
            [o["field"].split(" – ")[0] for o in catalog] + ["פנימית", "כירורגיה"],
            [o["region"] for o in catalog],
        )
        if updated:
            updated = {**p, **updated}
            c.execute(
                "UPDATE mm_users SET profile=%s WHERE id=%s",
                (json.dumps(updated, ensure_ascii=False), uid),
            )
            record("profile")
    elif page == "היסטוריה":
        history = rows(
            c,
            "SELECT happened,details FROM mm_events WHERE uid=%s AND action='match' ORDER BY happened DESC",
            (uid,),
        )
        if not history:
            empty_state("◌", "ההיסטוריה ריקה", "שמרו דירוג ראשון במסך ההתאמות")
        for r in history:
            with st.expander(str(r["happened"])):
                render_table(pd.DataFrame(json.loads(r["details"])))
    elif page == "משוב":
        with st.form("feedback"):
            scores = [
                st.radio(q, range(1, 6), horizontal=True, index=None)
                for q in [
                    "עד כמה ההמלצות רלוונטיות?",
                    "עד כמה עזרנו בחיפוש?",
                    "האם המידע ברור?",
                    "האם תחזרו להשתמש במערכת?",
                ]
            ]
            wishes = st.text_area("אילו יכולות נוספות תרצו לראות?", max_chars=2000)
            if st.form_submit_button("שליחת משוב"):
                if None in scores:
                    st.warning("יש לדרג את ארבע השאלות מ־1 עד 5")
                else:
                    c.execute(
                        "REPLACE INTO mm_feedback VALUES (%s,%s,%s,%s,%s,%s)",
                        (uid, *scores, wishes),
                    )
                    record("feedback")
    elif page == "מעקב":
        st.caption("עדכון ידני בלבד. שינוי סטטוס כאן אינו שולח מועמדות למוסד.")
        if not tracking:
            st.info("הזדמנויות שתשמרו יופיעו כאן.")
        for o in catalog:
            pid = o["id"]
            if pid not in tracking:
                continue
            t = tracking[pid]
            with st.container(border=True):
                if o in items:
                    listing(o)
                else:
                    st.write(title(o))
                    st.warning("אין אימות עדכני לזמינות התקן")
                with st.form("track" + pid):
                    step = st.selectbox("מצב", STEPS, index=t["step"])
                    task = st.text_input("משימה או הכנה לראיון", t["task"] or "")
                    due = st.date_input("תזכורת להגשה או לראיון", value=t["reminder"])
                    if st.form_submit_button("עדכון"):
                        c.execute(
                            "UPDATE mm_tracking SET step=%s,task=%s,reminder=%s WHERE uid=%s AND pid=%s",
                            (STEPS.index(step), task, due, uid, pid),
                        )
                        record("track")
                if st.button("הסרה מהמעקב", key="remove" + pid):
                    c.execute(
                        "DELETE FROM mm_tracking WHERE uid=%s AND pid=%s", (uid, pid)
                    )
                    record("remove")
    else:
        new = [o for o in items if o["visible_since"] and o["visible_since"] > last]
        a, b, d = st.columns(3)
        a.metric("חדשות מהכניסה הקודמת", len(new))
        b.metric("נשמרו", len(tracking))
        d.metric("בתהליך", sum(0 < t["step"] < 4 for t in tracking.values()))
        for o in catalog:
            t = tracking.get(o["id"])
            if t and t["reminder"] and t["reminder"] <= today + timedelta(days=7):
                st.info(
                    f"{t['reminder']} • {title(o)} • {t['task'] or STEPS[t['step']]}"
                )
        if not p.get("fields"):
            st.info("מלאו פרופיל כדי לקבל המלצות אישיות.")
            return
        if not items:
            st.info("אין כרגע תקנים מאומתים לבדיקה.")
            return
        ranked = sorted(
            [(assess(p, o), o) for o in items],
            key=lambda pair: pair[0][0],
            reverse=True,
        )
        for (rank, _, _), o in ranked:
            if o in new and all(rank[:2]):
                st.success("התאמה חדשה • " + title(o))
        if st.button("בדיקת התאמה ושמירת הדירוג בהיסטוריה", type="primary"):
            result = [
                {"הזדמנות": title(o), "הערכה": score, "הסבר": notes}
                for (_, notes, score), o in ranked
            ]
            record("match", result)
        filtered = search(items)
        for (rank, notes, score), o in ranked:
            if o not in filtered:
                continue
            with st.container(border=True):
                listing(o)
                if score is not None:
                    st.progress(
                        score / 100,
                        text=f"ציון מקצועי משוער {score} מתוך 100 • משקל שווה לממוצע, ניסיון, הסמכות ומיומנויות",
                    )
                (st.write if rank[0] else st.warning)(notes)
                if o["id"] in tracking:
                    st.caption(STEPS[tracking[o["id"]]["step"]])
                elif st.button("שמירה למעקב", key="save" + o["id"]):
                    c.execute(
                        "INSERT INTO mm_tracking(uid,pid,step) VALUES (%s,%s,0)",
                        (uid, o["id"]),
                    )
                    record("save")
