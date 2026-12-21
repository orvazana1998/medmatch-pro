import html
import json

import pandas as pd
import streamlit as st

from services.accounts import ROLES, accounts, create, manage, validation
from services.demo import ADMIN, PASSWORD
from services.personal import authenticate, rows
from ui.components import _set_flash, logo_html, render_table

S = st.session_state


def logout():
    for key in (
        "staff_hospital",
        "candidate_nav",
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
        a.markdown(logo_html(54), unsafe_allow_html=True)
        if user:
            p = json.loads(user["profile"] or "{}")
            S.staff_hospital = p.get("hospital_id")
            name = p.get("name") or user["email"]
            extra = (
                " · ".join(filter(None, [p.get("position"), p.get("hospital")]))
                if user["kind"] == "hospital"
                else ""
            )
            b.markdown(
                f'<strong>{html.escape(name)}</strong> &nbsp; <span class="mm-role">{ROLES[user["kind"]]}</span> {html.escape(extra)}',
                unsafe_allow_html=True,
            )
            if c.button("התנתקות", use_container_width=True):
                logout()
        else:
            b.caption("התאמה אישית למועמדים  /  שיבוץ יציב למוסדות")


def finish(db, message):
    db.commit()
    _set_flash(message)
    st.rerun()


def login(db, c):
    header()
    left, right = st.columns([1.1, 1], gap="large")
    with left:
        st.markdown(
            """<div class="mm-hero"><h1>הדרך להתמחות שלך</h1>
        <p>בדקו אילו תקנים מתאימים לניסיון שלכם, קבלו הסבר לכל המלצה ועקבו אחרי השלבים הבאים עד לראיון.</p></div>""",
            unsafe_allow_html=True,
        )
        if "_demo" in S:
            with st.expander("חשבונות הדגמה לבודק", expanded=True):
                for role, email, pwd in [
                    ("מנהל", ADMIN, "12345678"),
                    ("בית חולים", "hadassah@example.org", PASSWORD),
                    ("מועמד", "candidate1@example.org", PASSWORD),
                ]:
                    if st.button("מילוי פרטי " + role, key="demo_" + role):
                        S.login_email = email
                        S.login_password = pwd
                    st.code(email + "   /   " + pwd, language=None)
    with right:
        with st.container(border=True):
            enter, join = st.tabs(["כניסה", "הרשמה"])
            with enter:
                email = (
                    st.text_input("דוא״ל", key="login_email", max_chars=254)
                    .strip()
                    .lower()
                )
                password = st.text_input(
                    "סיסמה", type="password", key="login_password", max_chars=128
                )
                error = validation(email, password, False)
                if email and validation(email, "x", False):
                    st.warning("כתובת הדוא״ל אינה תקינה")
                if st.button("כניסה למערכת", type="primary", use_container_width=True):
                    if error:
                        st.error(error)
                    else:
                        session = authenticate(c, email, password, False, False)
                        state = rows(
                            c,
                            """SELECT digest,enabled,locked>NOW() AS blocked FROM mm_users WHERE email=%s""",
                            (email,),
                        )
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
                kind = st.selectbox(
                    "סוג חשבון", ["candidate", "hospital"], format_func=ROLES.get
                )
                if kind == "hospital":
                    st.info("ההרשאה תופעל רק לאחר אימות על ידי מנהל המערכת.")
                mail = st.text_input("דוא״ל להרשמה", max_chars=254)
                pwd = st.text_input("סיסמה חדשה", type="password", max_chars=128)
                err = validation(mail, pwd, True)
                if err and (mail or pwd):
                    st.caption(err)
                if st.button("יצירת חשבון", type="primary"):
                    try:
                        enabled = create(
                            c,
                            mail,
                            pwd,
                            kind,
                            "_demo" not in S and st.secrets.get("production", False),
                        )
                    except ValueError as exc:
                        st.error(str(exc))
                    else:
                        db.commit()
                        st.toast(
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
                        "_demo" not in S and st.secrets.get("production", False),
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
        real = st.checkbox(
            "חשבון אמיתי", bool(u["real_account"]), disabled="_demo" in S
        )
        pwd = st.text_input("איפוס סיסמה • ריק לשמירת הקיימת", type="password")
        if st.form_submit_button("שמירת שינויים"):
            try:
                manage(c, uid, u["id"], role, enabled, real, pwd)
            except ValueError as exc:
                st.error(str(exc))
            else:
                finish(db, "ההרשאות עודכנו")
