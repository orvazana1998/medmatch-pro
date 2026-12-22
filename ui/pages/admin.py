import json
import secrets

import pandas as pd
import plotly.express as px
import streamlit as st

from config import KNOWN_CERTIFICATIONS, KNOWN_SKILLS
from services.activity import usage
from services.personal import STATES, rows, valid_url
from ui.components import empty_state, style_plotly
from ui.dashboard import banner, tiles
from ui.pages.auth import finish, users
from ui.pages.candidate import title

S = st.session_state


def admin(db, c, catalog, items, today):
    banner("ניהול המערכת", "בקרת תקנים, הרשאות ומדדי שימוש")
    with st.container(key="admin_menu"):
        page = st.radio(
            "ניהול",
            ["מקורות", "משתמשים", "מדדים ומשוב", "שיבוץ קבוצתי"],
            horizontal=True,
            label_visibility="collapsed",
        )
    if page == "שיבוץ קבוצתי":
        return "staff"
    if page == "משתמשים":
        users(db, c)
        return
    if page == "מדדים ומשוב":
        base = " FROM mm_users u WHERE real_account=1 AND kind='candidate'"
        n = rows(c, "SELECT COUNT(*) n" + base)[0]["n"]
        counts, totals = usage(c)
        stats = {
            "נרשמו": n,
            "מאומתות": len(items),
            "פעילים ביום": counts["active1"],
            "פעילים בשבוע": counts["active7"],
            "פעילים בחודש": counts["active30"],
            "חזרו ביום מאוחר יותר": f"{counts['retained']} ({counts['retained'] / n:.1%})"
            if n
            else "—",
            "בדיקות": totals.get("match", 0),
            "ביקורים פעילים למשתמש": round(counts["visits"] / n, 2) if n else "—",
        }
        stats.update(
            rows(
                c,
                """SELECT COUNT(*) AS 'שמורות', COUNT(IF(step>0,1,NULL)) AS 'מועמדויות'
            FROM mm_tracking JOIN mm_users ON id=uid WHERE real_account=1 AND kind='candidate'""",
            )[0]
        )
        st.subheader("פעילות מועמדים", anchor=False)
        tiles(
            [
                (k, stats[k], icon)
                for k, icon in zip(
                    ["נרשמו", "פעילים ביום", "פעילים בשבוע", "פעילים בחודש"],
                    ["users", "pulse", "calendar", "chart"],
                )
            ]
        )
        st.subheader("מהחיפוש להגשת מועמדות", anchor=False)
        tiles(
            [
                ("תקנים מאומתים", stats["מאומתות"], "check"),
                ("בדיקות התאמה", stats["בדיקות"], "star"),
                ("שמירות", stats["שמורות"], "save"),
                ("מועמדויות", stats["מועמדויות"], "bag"),
            ]
        )
        tiles(
            [
                (k, stats[k], icon)
                for k, icon in [
                    ("חזרו ביום מאוחר יותר", "pulse"),
                    ("ביקורים פעילים למשתמש", "clock"),
                ]
            ]
        )
        st.caption(
            "מועמדים אמיתיים בלבד. פעילים נספרים פעם אחת בחלון של יום, 7 או 30 ימים לפי פתיחת פרטים, מעבר למקור, התאמה, שמירה, עדכון או משוב. חזרה היא פעילות ביום מאוחר מיום ההרשמה."
        )
        st.subheader("אירועים שנרשמו", anchor=False)
        tiles(
            [
                (label, totals.get(action, 0), symbol)
                for label, action, symbol in [
                    ("הרשמות", "register", "users"),
                    ("כניסות", "login", "calendar"),
                    ("צפיות בפרטים", "view", "chart"),
                    ("לחיצות למקור", "source", "pulse"),
                ]
            ]
        )
        tiles(
            [
                ("פעולות שמירה", totals.get("save", 0), "save"),
                ("עדכוני מעקב", totals.get("track", 0), "bag"),
            ]
        )
        st.caption(
            "ספירת אירועים מצטברת מאז הפעלת התיעוד לכל פעולה. לחיצה על קישור אינה הגשה. מספר המועמדויות משקף דיווח ידני שנמצא במעקב כעת."
        )
        feedback = rows(
            c,
            """SELECT relevance, helpful, clarity, reuse, wishes FROM mm_feedback
            JOIN mm_users ON uid=id WHERE real_account=1 AND kind='candidate'""",
        )
        if feedback:
            frame = pd.DataFrame(feedback)
            frame.columns = ["רלוונטיות", "תועלת", "בהירות", "שימוש חוזר", "הצעות"]
            st.subheader(f"שביעות רצון • {len(frame)} משיבים")
            means = frame.iloc[:, :4].mean()
            fig = px.bar(
                x=means.index,
                y=means.values,
                range_y=[0, 5],
                labels={"x": "תחום", "y": "דירוג ממוצע"},
            )
            st.plotly_chart(style_plotly(fig))
            for wish in frame["הצעות"]:
                if wish:
                    st.text(wish)
        else:
            empty_state("◌", "עדיין אין משוב", "משוב ממשתמשים אמיתיים יופיע כאן")
        return
    st.caption(
        "אימות פתיחה תקף ל־14 יום. יש לבדוק את מועד הסגירה ואת פרטי ההגשה במקור הרשמי."
    )
    o = st.selectbox(
        "פרסום",
        [{}] + catalog,
        format_func=lambda x: f"{x['id']} • {title(x)} • {STATES[x['status']]} • {x['source_type']}"
        if x
        else "הוספת פרסום",
    )
    if o and o["status"] == 1 and o not in items:
        st.warning("האימות אינו בתוקף. הפרסום מוסתר מהציבור עד לבדיקה חוזרת.")
    if o:
        st.caption(f"נבדק {o['checked'] or 'טרם נבדק'}")
        if valid_url(o["source"]):
            st.link_button("בדיקת המקור", o["source"])
    rules = json.loads(o.get("criteria", "{}"))
    with st.form("source" + o.get("id", "new")):
        inst = st.text_input("מוסד", o.get("institution", ""), max_chars=200)
        field = st.text_input("תחום", o.get("field", ""), max_chars=150)
        region = st.text_input("אזור", o.get("region", ""), max_chars=80)
        source = st.text_input("מקור", o.get("source", ""))
        official = st.text_input("כתובת רשמית להגשה", o.get("official", ""))
        published = st.date_input(
            "תאריך פרסום אם ידוע", value=o.get("published"), max_value=today
        )
        status = STATES.index(st.selectbox("זמינות", STATES, index=o.get("status", 0)))
        st.write("תנאי סף שפורסמו בלבד")
        data = dict(
            license=st.checkbox("רישיון ישראלי", rules.get("license", False)),
            gpa=st.number_input(
                "ממוצע מינימלי",
                0.0,
                100.0,
                value=float(rules["gpa"]) if rules.get("gpa") is not None else None,
            ),
            years=st.number_input(
                "שנות ניסיון נדרשות",
                0.0,
                80.0,
                value=float(rules["years"]) if rules.get("years") is not None else None,
            ),
            certs=st.multiselect(
                "הסמכות חובה",
                sorted(set(KNOWN_CERTIFICATIONS + rules.get("certs", []))),
                default=rules.get("certs", []),
                accept_new_options=True,
            ),
            skills=st.multiselect(
                "מיומנויות חובה",
                sorted(set(KNOWN_SKILLS + rules.get("skills", []))),
                default=rules.get("skills", []),
                accept_new_options=True,
            ),
        )
        verified = st.checkbox("בדקתי היום את המקור, הזמינות והתנאים")
        if st.form_submit_button("שמירת בדיקה"):
            if not (
                verified
                and inst.strip()
                and field.strip()
                and region.strip()
                and valid_url(source)
                and (valid_url(official) or (not official and status != 1))
            ):
                st.error("השלימו פרטים ואישור בדיקה. לתקן פתוח נדרש קישור רשמי מאובטח.")
                return
            values = (
                inst,
                field,
                region,
                source,
                official,
                published,
                today,
                status,
                json.dumps({k: v for k, v in data.items() if v}, ensure_ascii=False),
            )
            if o:
                c.execute(
                    """UPDATE mm_positions SET institution=%s,field=%s,region=%s,source=%s,official=%s,
                    published=%s,checked=%s,status=%s,criteria=%s,visible_since=IF(%s,NOW(),visible_since)
                    WHERE id=%s""",
                    (*values, status == 1 and o not in items, o["id"]),
                )
            else:
                c.execute(
                    """INSERT INTO mm_positions(institution,field,region,source,official,published,
                    checked,status,criteria,visible_since,id,source_type)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW(),%s,'בדיקה ידנית')""",
                    (*values, secrets.token_hex(12)),
                )
            finish(db, "בדיקת המקור נשמרה")
