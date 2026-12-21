import logging
from contextlib import closing
from datetime import date

import streamlit as st

from services.db import DB_ERRORS, get_connection
from services.demo import seed
from services.local import Demo
from services.personal import available, migrate, rows
from ui.components import empty_state, render_flash
from ui.pages.admin import admin
from ui.pages.auth import header, login, logout
from ui.pages.candidate import candidate, listing, search
from ui.pages.hospital import render_hospital_portal
from ui.state import init_state

S = st.session_state
log = logging.getLogger(__name__)


@st.cache_resource
def initialize():
    with closing(get_connection()) as db, db.cursor() as c:
        migrate(c)
        db.commit()
    return True


def connect():
    if "_demo" in S:
        return
    try:
        if "tidb" in st.secrets and not st.secrets.get("local_demo", False):
            initialize()
            with closing(get_connection()) as db, db.cursor() as c:
                c.execute("SELECT 1")
            return
    except (FileNotFoundError, KeyError, *DB_ERRORS) as exc:
        log.info("Local workspace selected (%s)", type(exc).__name__)
    with st.spinner("מכין סביבת הדגמה פרטית…"):
        demo = Demo()
        seed(demo)
        S._demo = demo
    if "auth" in S:
        logout()


def dispatch(db, c):
    catalog = rows(c, "SELECT * FROM mm_positions ORDER BY published DESC,id")
    today = rows(c, "SELECT CURRENT_DATE() AS d")[0]["d"]
    if isinstance(today, str):
        today = date.fromisoformat(today)
    items = [o for o in catalog if available(o, today)]
    if "auth" not in S:
        login(db, c)
        st.subheader("תקנים שאומתו לאחרונה")
        filtered = search(items)
        if not filtered:
            empty_state(
                "◌",
                "אין תקנים מאומתים בבחירה זו",
                "אפשר לעדכן את מסנני החיפוש או לחזור בהמשך",
            )
        for o in filtered:
            with st.container(border=True):
                listing(o)
        return
    current = rows(
        c,
        """SELECT id,email,kind,profile,digest FROM mm_users WHERE id=%s AND enabled=1
                    AND (locked IS NULL OR locked<=NOW())""",
        (S.auth[0],),
    )
    if not current:
        logout()
    user = current[0]
    kind = user["kind"]
    if S.get("active_kind", kind) != kind or S.get("auth_digest") != user["digest"]:
        logout()
    S.active_kind = kind
    header(user)
    if kind == "candidate":
        return candidate(db, c, user, catalog, items, today)
    if kind == "admin":
        return admin(db, c, catalog, items, today)
    if kind == "hospital":
        return "staff"
    logout()


def route():
    connect()
    if "_demo" in S:
        st.info(
            "●  הדגמה מקומית  ·  SQLite  ·  הנתונים זמניים ומבודדים ללשונית זו. אין להזין מידע אמיתי."
        )
    render_flash()
    try:
        with closing(get_connection()) as db, db.cursor() as c:
            page = dispatch(db, c)
        if page == "staff":
            init_state()
            render_hospital_portal()
    except DB_ERRORS as exc:
        log.exception("Operation failed (%s)", type(exc).__name__)
        st.error("לא ניתן להשלים את הפעולה. בדקו את החיבור ואת הנתונים ונסו שוב.")
