from __future__ import annotations

import pandas as pd
import streamlit as st

from algorithm.eligibility import check_eligibility
from algorithm.scoring import calculate_compatibility_score
from ui.components import (
    _set_flash,
    empty_state,
    render_table,
)
from ui.dashboard import banner
from ui.insights import overview
from ui.pages.candidates import render_candidates
from ui.pages.departments import render_departments
from ui.pages.history import render_history
from ui.pages.quality import render_quality
from ui.pages.results import render_results
from ui.pages.simulation import render_simulation
from ui.state import sync_from_db


def render_hospital_portal():
    if st.session_state.active_kind == "hospital":
        banner(
            "מרכז השיבוץ",
            "ניהול תקנים ומועמדים, בדיקת תרחישים ושיבוץ לפי התאמה וקיבולת",
        )
    overview()
    match_options, refresh = st.columns([4, 1])
    with match_options.expander("מועמדים מתאימים לפי מחלקה"):
        depts = st.session_state.departments
        if depts:
            hid = st.session_state.get("staff_hospital")
            dept = st.selectbox(
                "בחירת מחלקה",
                depts,
                index=next((i for i, d in enumerate(depts) if d.hospital_id == hid), 0),
                format_func=lambda d: f"{d.hospital_name} · {d.department_name} ({d.department_id})",
            )
            eligible = [
                i
                for i in st.session_state.interns
                if check_eligibility(i, dept).eligible
            ]
            st.caption(f"{len(eligible)} עומדים בתנאי הסף · {dept.capacity} תקנים")
            if eligible:
                render_table(
                    pd.DataFrame(
                        [
                            {
                                "מועמד": i.full_name,
                                "התאמה": calculate_compatibility_score(i, dept).total,
                            }
                            for i in eligible
                        ]
                    ).sort_values("התאמה", ascending=False)
                )
            else:
                empty_state(
                    "◌", "אין מועמדים כשירים", "בדקו את נתוני המועמדים ואת תנאי הסף"
                )
        else:
            st.caption("הוסיפו מחלקה כדי לראות התאמות.")
    with refresh:
        if st.button("רענון נתונים", use_container_width=True):
            sync_from_db()
            st.session_state.matching_bundle = None
            _set_flash("הנתונים עודכנו")
            st.rerun()
    with st.container(key="hospital_menu"):
        tabs = st.tabs(
            [
                "מחלקות ותקנים",
                "מועמדים",
                "הרצת שיבוץ",
                "תוצאות",
                "איכות ויציבות",
                "היסטוריה",
            ]
        )

    with tabs[0]:
        render_departments()
    with tabs[1]:
        render_candidates()
    with tabs[2]:
        render_simulation()
    with tabs[3]:
        render_results()
    with tabs[4]:
        render_quality()
    with tabs[5]:
        render_history()
