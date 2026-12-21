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
from ui.insights import overview
from ui.pages.candidates import render_candidates
from ui.pages.departments import render_departments
from ui.pages.history import render_history
from ui.pages.quality import render_quality
from ui.pages.results import render_results
from ui.pages.simulation import render_simulation
from ui.state import clear_all_data, load_sample_data, sync_from_db


def render_hospital_portal():
    st.header("מרכז השיבוץ")
    overview()
    with st.expander("מועמדים מתאימים לפי מחלקה"):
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
    with st.expander("ניהול נתונים"):
        if st.button("רענון נתונים", use_container_width=True):
            sync_from_db()
            st.session_state.matching_bundle = None
            _set_flash("הנתונים עודכנו")
            st.rerun()
        if st.session_state.get("_demo") and st.session_state.active_kind == "admin":
            st.caption(
                "הפעולות מחליפות את נתוני השיבוץ ואת היסטוריית ההדגמה בלשונית זו."
            )
            if st.checkbox("אישור החלפת נתוני השיבוץ"):
                left, right = st.columns(2)
                if left.button("טעינת 50 מועמדים ו־12 מחלקות"):
                    load_sample_data()
                    st.session_state.demo_replaced = True
                    _set_flash("נתוני ההדגמה נטענו")
                    st.rerun()
                if right.button("ניקוי נתוני השיבוץ"):
                    clear_all_data()
                    st.session_state.demo_replaced = True
                    _set_flash("נתוני השיבוץ נוקו")
                    st.rerun()

    tabs = st.tabs(
        [
            "🏥 בתי חולים ותקנים",
            "👥 רשימת מועמדים",
            "🚀 הרצת שיבוץ ובדיקת ביצועים",
            "📊 תוצאות",
            "✅ בדיקות ואיכות פתרון",
            "🕓 היסטוריית שיבוצים",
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
