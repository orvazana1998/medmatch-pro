import json
from datetime import date, timedelta
from html import escape

import pandas as pd
import plotly.express as px
import streamlit as st

from config import KNOWN_CERTIFICATIONS, KNOWN_SKILLS
from services.activity import event
from services.personal import STEPS, assess, rows
from ui.components import empty_state, render_table, style_plotly
from ui.dashboard import banner, tiles
from ui.engagement import alerts, details, directory
from ui.pages.auth import finish

S = st.session_state


def search(items):
    if not items:
        return []
    with st.container(key="filters"):
        cols = st.columns(3)
        filters = {}
        for col, (label, key, all_label) in zip(
            cols,
            [
                ("תחום התמחות", "field", "כל התחומים"),
                ("מוסד או עיר", "institution", "כל המוסדות"),
                ("אזור", "region", "כל האזורים"),
            ],
        ):
            selected = col.selectbox(
                label, [all_label] + sorted({x[key] for x in items})
            )
            if selected != all_label:
                filters[key] = selected
        if filters:
            items = [o for o in items if all(o[k] == v for k, v in filters.items())]
            st.caption(f"תקנים לפי הסינון שלך · {len(items)}")
    return items


def title(o):
    return f"{o['field']}  ·  {o['institution']}"


def listing(o, db=None, c=None):
    checked = o["checked"].strftime("%d.%m.%Y")
    published = o["published"].strftime("%d.%m.%Y") if o["published"] else ""
    st.markdown(
        f"""<div class="mm-opportunity">
<div><h3>{escape(o["field"])}</h3><p>{escape(o["institution"])} &nbsp; · &nbsp; {escape(o["region"])}</p></div>
<span class="mm-status">פתוח ומאומת</span></div>""",
        unsafe_allow_html=True,
    )
    st.caption(
        ("פורסם ב־" + published + "   ·   " if published else "")
        + "זמינות נבדקה ב־"
        + checked
    )
    if json.loads(o["criteria"]).get("license"):
        st.caption("דרישה שפורסמה • רישיון ישראלי לעסוק ברפואה")
    if db is None:
        st.link_button("לפרטים ולהגשה במקור הרשמי ↗", o["official"])
    else:
        details(o, db, c, verified=True)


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
            st.markdown("**פרטים אישיים והעדפות**")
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
            st.markdown("**ניסיון וכישורים**")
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
        event(c, uid, sid, action, payload)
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
    first = p["name"].split()[0] if p.get("name", "").strip() else ""
    heading = f"שלום, {first}" if first else "ברוכים הבאים"
    summary = "  ·  ".join(
        filter(None, [", ".join(p.get("fields", [])), ", ".join(p.get("regions", []))])
    )
    banner(heading, summary or "השלימו את הפרופיל כדי לקבל התאמות אישיות", percent)
    if p.get("intern_id"):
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
    S.setdefault("candidate_nav", "התאמות" if p.get("fields") else "פרופיל")
    with st.container(key="candidate_menu"):
        page = st.radio(
            "ניווט",
            ["התאמות", "מעקב", "פרופיל", "היסטוריה", "משוב"],
            horizontal=True,
            key="candidate_nav",
            label_visibility="collapsed",
        )
    if page == "פרופיל":
        if not p.get("intern_id"):
            st.caption("החשבון אינו מקושר כרגע למחזור שיבוץ קבוצתי.")
        st.caption("פרטי החשבון  ·  " + user["email"])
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
        st.subheader("איך הייתה החוויה שלך?", anchor=False)
        st.caption("1 – כלל לא  ·  5 – במידה רבה מאוד")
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
        alerts(db, c, catalog, tracking, p, today)
        if len(tracking) > 1:
            counts = pd.Series(
                [STEPS[t["step"]] for t in tracking.values()]
            ).value_counts()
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
        st.caption("עדכון ידני בלבד. שינוי סטטוס כאן אינו שולח מועמדות למוסד.")
        if not tracking:
            st.info("הזדמנויות שתשמרו יופיעו כאן.")
        timeline = {}
        for entry in rows(
            c,
            "SELECT happened,details FROM mm_events WHERE uid=%s AND action='track' ORDER BY happened DESC",
            (uid,),
        ):
            data = json.loads(entry["details"] or "null")
            if data and data.get("old") != data.get("new"):
                timeline.setdefault(data["pid"], []).append((entry["happened"], data))
        for o in catalog:
            pid = o["id"]
            if pid not in tracking:
                continue
            t = tracking[pid]
            with st.container(border=True, key="opening_" + str(o["id"])):
                if o in items:
                    listing(o, db, c)
                else:
                    st.write(title(o))
                    st.warning(
                        {2: "תקן עתידי", 3: "התקן נסגר"}.get(
                            o["status"], "אין אימות עדכני לזמינות התקן"
                        )
                    )
                    details(o, db, c, verified=False)
                if pid in timeline:
                    with st.expander("היסטוריית מועמדות"):
                        for when, change in timeline[pid]:
                            st.caption(
                                f"{when} · {STEPS[change['old']]} ← {STEPS[change['new']]}"
                            )
                with st.form("track" + pid):
                    step = st.selectbox("מצב", STEPS, index=t["step"])
                    task = st.text_input("משימה או הכנה לראיון", t["task"] or "")
                    due = st.date_input("תזכורת להגשה או לראיון", value=t["reminder"])
                    if st.form_submit_button("עדכון"):
                        if (
                            step == STEPS[t["step"]]
                            and task == (t["task"] or "")
                            and due == t["reminder"]
                        ):
                            st.info("אין שינויים לשמירה")
                            continue
                        c.execute(
                            "UPDATE mm_tracking SET step=%s,task=%s,reminder=%s WHERE uid=%s AND pid=%s",
                            (STEPS.index(step), task, due, uid, pid),
                        )
                        record(
                            "track",
                            {"pid": pid, "old": t["step"], "new": STEPS.index(step)},
                        )
                if st.checkbox("הסרה מהמעקב", key="confirm" + pid) and st.button(
                    "אישור הסרה", key="remove" + pid
                ):
                    c.execute(
                        "DELETE FROM mm_tracking WHERE uid=%s AND pid=%s", (uid, pid)
                    )
                    record("remove", {"pid": pid})
    else:
        alerts(db, c, catalog, tracking, p, today)
        new = [
            o
            for o in items
            if o["visible_since"] and last and o["visible_since"] > last
        ]
        tiles(
            [
                ("תקנים חדשים", len(new), "star"),
                ("נשמרו", len(tracking), "save"),
                ("בתהליך", sum(0 < t["step"] < 4 for t in tracking.values()), "bag"),
            ]
        )
        for o in catalog:
            t = tracking.get(o["id"])
            if t and t["reminder"] and t["reminder"] <= today + timedelta(days=7):
                st.info(
                    f"{t['reminder']} • {title(o)} • {t['task'] or STEPS[t['step']]}"
                )
        if not p.get("fields"):
            st.info("מלאו פרופיל כדי לקבל המלצות אישיות.")
            directory(catalog, db, c, tracking)
            return
        if not items:
            empty_state(
                "◌",
                "אין כרגע תקנים מאומתים לבדיקה",
                "אפשר לעדכן העדפות בפרופיל או לבדוק משימות במסך המעקב.",
            )
            directory(catalog, db, c, tracking)
            return
        ranked = sorted(
            [(assess(p, o), o) for o in items],
            key=lambda pair: pair[0][0],
            reverse=True,
        )
        st.subheader("ההתאמות שלי", anchor=False)
        st.caption("הדירוג הוא הערכה לפי המידע הזמין. קבלה להתמחות נקבעת על ידי המוסד.")
        if st.button("בדיקת התאמה ושמירת הדירוג בהיסטוריה", type="primary"):
            result = [
                {"הזדמנות": title(o), "הערכה": score, "הסבר": notes}
                for (_, notes, score), o in ranked
            ]
            record("match", result)
        filtered = search(items) if len(items) > 1 else items
        if not filtered:
            empty_state(
                "◌",
                "לא נמצאו תקנים בסינון הזה",
                "נסו להרחיב את האזור או לבחור בכל המוסדות.",
            )
        for (rank, notes, score), o in ranked:
            if o not in filtered:
                continue
            with st.container(border=True, key="opening_" + str(o["id"])):
                listing(o, db, c)
                if score is not None:
                    st.progress(
                        score / 100,
                        text=f"ציון מקצועי משוער {score} מתוך 100 • משקל שווה לממוצע, ניסיון, הסמכות ומיומנויות",
                    )
                (st.write if rank[0] else st.warning)(notes)
                if o["id"] in tracking:
                    st.success("במעקב · " + STEPS[tracking[o["id"]]["step"]])
                elif st.button("שמירה למעקב", key="save" + o["id"]):
                    c.execute(
                        "INSERT INTO mm_tracking(uid,pid,step) VALUES (%s,%s,0)",
                        (uid, o["id"]),
                    )
                    record("save", {"pid": o["id"]})

        directory(catalog, db, c, tracking)
