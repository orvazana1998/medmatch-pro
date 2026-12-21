from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from config import (
    PRIMARY_BLUE,
)
from ui.components import (
    card,
    empty_state,
    render_table,
    section_title,
    style_plotly,
)
from ui.pages.records import (
    render_intern_form,
    render_intern_manager,
)


def render_candidates():
    with st.expander("הוספת מועמד לצוות השיבוץ"):
        render_intern_form()
    with card("candidates_list"):
        section_title(
            "👥",
            "רשימת מתמחים שהגישו מועמדות",
            f"{len(st.session_state.interns)} מועמדים רשומים",
        )
        if st.session_state.interns:
            candidates_table = pd.DataFrame(
                [
                    {
                        "מזהה מועמד": i.intern_id,
                        "שם": i.full_name,
                        "התמחות": i.specialty,
                        "ממוצע ציונים (0-100)": i.gpa,
                        "שנות ניסיון": i.experience_years,
                        "הסמכות": ", ".join(i.certifications),
                        "מיומנויות": ", ".join(i.skills),
                    }
                    for i in st.session_state.interns
                ]
            )
            render_table(candidates_table)
        else:
            empty_state(
                "🩺",
                "אין מועמדים במערכת",
                "מועמדים יופיעו כאן לאחר הוספה במאגר השיבוץ או טעינת נתוני דוגמה.",
            )

    if st.session_state.interns:
        with card("candidates_chart"):
            section_title("📊", "מועמדים לפי תחום התמחות")
            specialty_counts = (
                pd.Series([i.specialty for i in st.session_state.interns])
                .value_counts()
                .rename_axis("תחום התמחות")
                .reset_index(name="מספר מועמדים")
            )
            fig_spec = px.bar(
                specialty_counts,
                x="תחום התמחות",
                y="מספר מועמדים",
                text="מספר מועמדים",
                color_discrete_sequence=[PRIMARY_BLUE],
            )
            fig_spec.update_traces(
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>מספר מועמדים: %{y}<extra></extra>",
            )
            fig_spec.update_xaxes(title="")
            st.plotly_chart(style_plotly(fig_spec), use_container_width=True)

    render_intern_manager("hp")
