import base64
import html
import json
from secrets import token_hex

import pandas as pd
import streamlit as st

from config import LOGO_PATH
from services.accounts import ROLES, accounts, create, manage, validation
from services.activity import event
from services.personal import authenticate, rows
from ui.components import _set_flash, logo_html, render_table

S = st.session_state


def logout():
    for key in (
        "staff_hospital",
        "candidate_nav",
        "detail",
        "auth",
        "active_kind",
        "auth_digest",
        "mm_flash",
        "thanks",
        "saved_run",
        "db_initialized",
        "interns",
        "departments",
        "matching_bundle",
        "runtime_history",
        "benchmark_results",
        "db_connected",
        "db_error",
    ):
        S.pop(key, None)
    st.rerun()


def header(user=None):
    with st.container(key="header"):
        a, b, c = st.columns([2, 3, 1], vertical_alignment="center")
        a.html('<div class="mm-logo">' + logo_html(50) + "</div>")
        if user:
            p = json.loads(user["profile"] or "{}")
            S.staff_hospital = p.get("hospital_id")
            name = (
                user["email"]
                if user["kind"] == "admin"
                else p.get("name") or user["email"]
            )
            extra = (
                " · ".join(filter(None, [p.get("position"), p.get("hospital")]))
                if user["kind"] == "hospital"
                else ""
            )
            b.markdown(
                f'<strong>{html.escape(name)}</strong> &nbsp; <span class="mm-role">{ROLES[user["kind"]]}</span> <span class="mm-extra">{html.escape(extra)}</span>',
                unsafe_allow_html=True,
            )
            if c.button("התנתקות", use_container_width=True):
                logout()
        else:
            b.markdown(
                '<span class="mm-tagline">התמחות ברפואה &nbsp; / &nbsp; התאמה אישית ושיבוץ מוסדי</span>',
                unsafe_allow_html=True,
            )
            c.markdown(
                '<a class="mm-jump" href="#positions">לצפייה בתקנים ↓</a>',
                unsafe_allow_html=True,
            )


def finish(db, message):
    db.commit()
    _set_flash(message)
    st.rerun()


def login(db, c):
    header()
    with st.container(key="welcome"):
        left, right = st.columns([1.27, 1], gap="medium")
    with left:
        art = base64.b64encode((LOGO_PATH.parent / "campus.svg").read_bytes()).decode(
            "ascii"
        )
        st.html(
            f"""<section class="mm-hero" dir="rtl">
<div class="mm-intro"><span class="mm-kicker">MedMatch Pro</span>
<h1>איפה מתחילה<br>ההתמחות <em>שלך?</em></h1>
<p>מצאו תקנים לפי תחום, אזור וניסיון מקצועי. קבלו הסבר לכל התאמה ועקבו אחרי המועמדויות עד לראיון.</p></div>
<img alt="" src="data:image/svg+xml;base64,{art}"></section>""",
        )
    with right:
        with st.container(border=True, key="loginbox"):
            enter, join = st.tabs(["כניסה", "הרשמה · הצטרפות"])
            with enter, st.form("account_login", border=False):
                st.subheader("כניסה לחשבון", anchor=False)
                st.caption("כניסה אחת למועמדים, לנציגי בתי חולים ולמנהלים")
                email = (
                    st.text_input(
                        "דוא״ל",
                        key="login_email",
                        placeholder="name@example.com",
                        autocomplete="username",
                        max_chars=254,
                    )
                    .strip()
                    .lower()
                )
                password = st.text_input(
                    "סיסמה",
                    type="password",
                    key="login_password",
                    placeholder="••••••••",
                    autocomplete="current-password",
                    max_chars=128,
                )
                error = validation(email, password, False)
                if email and validation(email, "x", False):
                    st.warning("כתובת הדוא״ל אינה תקינה")
                if st.form_submit_button(
                    "כניסה למערכת", type="primary", use_container_width=True
                ):
                    if error:
                        st.error(error)
                    else:
                        session = authenticate(c, email, password, False, False)
                        state = rows(
                            c,
                            """SELECT digest,enabled,locked>NOW() AS blocked FROM mm_users WHERE email=%s""",
                            (email,),
                        )
                        if session:
                            event(c, session[0], session[1], "login")
                        db.commit()
                        if session:
                            S.auth = session
                            S.auth_digest = state[0]["digest"]
                            st.rerun()
                        if state and (not state[0]["enabled"] or state[0]["blocked"]):
                            st.error(
                                "החשבון נעול או ממתין לאישור. אחרי חמישה ניסיונות שגויים יש להמתין 15 דקות."
                            )
                        else:
                            st.error("כתובת הדוא״ל או הסיסמה שגויה")
            with join:
                st.subheader("יצירת חשבון", anchor=False)
                kind = st.selectbox(
                    "סוג חשבון", ["candidate", "hospital"], format_func=ROLES.get
                )
                if kind == "hospital":
                    st.info("ההרשאה תופעל רק לאחר אימות על ידי מנהל המערכת.")
                st.caption(
                    "למדידת השימוש נשמרות פעולות בחשבון, כולל פתיחת פרטים ומעבר לאתר המקור. עדכונים אישיים מופעלים רק לפי בחירתך."
                )
                mail = st.text_input("דוא״ל להרשמה", max_chars=254)
                pwd = st.text_input("סיסמה חדשה", type="password", max_chars=128)
                err = validation(mail, pwd, True)
                if err and (mail or pwd):
                    st.caption(err)
                if st.button("יצירת חשבון", type="primary", use_container_width=True):
                    try:
                        enabled = create(
                            c,
                            mail,
                            pwd,
                            kind,
                            True,
                        )
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        created = rows(
                            c,
                            "SELECT id FROM mm_users WHERE email=%s",
                            (mail.strip().lower(),),
                        )[0]
                        event(c, created["id"], token_hex(16), "register")
                        db.commit()
                        st.success(
                            "החשבון נוצר. אפשר להתחבר."
                            if enabled
                            else "הבקשה נשמרה וממתינה לאישור מנהל",
                        )


def users(db, c):
    uid = S.auth[0]
    data = accounts(c, uid)
    with st.expander("יצירת משתמש"):
        with st.form("create_account"):
            email = st.text_input("כתובת דוא״ל")
            password = st.text_input("סיסמה ראשונית", type="password")
            kind = st.selectbox("תפקיד חדש", list(ROLES), format_func=ROLES.get)
            if st.form_submit_button("יצירה"):
                try:
                    create(
                        c,
                        email,
                        password,
                        kind,
                        True,
                        uid,
                    )
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    finish(db, "המשתמש נוצר")
    a, b, d = st.columns(3)
    query = a.text_input("חיפוש לפי דוא״ל").lower()
    role = b.selectbox("תפקיד", ["הכול", *ROLES.values()])
    status = d.selectbox("מצב חשבון", ["הכול", "פעיל", "נעול"])
    for u in data:
        u["status"] = "נעול" if u["blocked"] else "פעיל"
    data = [
        u
        for u in data
        if query in u["email"]
        and role in ("הכול", ROLES[u["kind"]])
        and status in ("הכול", u["status"])
    ]
    render_table(
        pd.DataFrame(
            [
                {
                    "דוא״ל": u["email"],
                    "תפקיד": ROLES[u["kind"]],
                    "מצב": u["status"],
                    "סוג": "אמיתי" if u["real_account"] else "בדיקה",
                }
                for u in data
            ]
        )
    )
    others = [u for u in data if u["id"] != uid]
    if not others:
        st.caption("אפשר לערוך רק חשבונות אחרים.")
        return
    u = st.selectbox("חשבון לעריכה", others, format_func=lambda u: u["email"])
    with st.form("manage" + str(u["id"])):
        st.caption(
            "נציג בית חולים מורשה לגשת לכל מאגר השיבוץ המשותף. יש לוודא את זהותו לפני אישור."
        )
        role = st.selectbox(
            "הרשאה",
            list(ROLES),
            index=list(ROLES).index(u["kind"]),
            format_func=ROLES.get,
        )
        enabled = st.checkbox("חשבון פעיל ושחרור נעילה", not u["blocked"])
        real = st.checkbox("חשבון אמיתי", bool(u["real_account"]))
        pwd = st.text_input("איפוס סיסמה • ריק לשמירת הקיימת", type="password")
        if st.form_submit_button("שמירת שינויים"):
            try:
                manage(c, uid, u["id"], role, enabled, real, pwd)
            except ValueError as exc:
                st.error(str(exc))
            else:
                finish(db, "ההרשאות עודכנו")
