from __future__ import annotations

import streamlit as st

from services.db import (
    fetch_matching_runs,
    fetch_run_assignments,
)
from ui.components import (
    card,
    empty_state,
    render_table,
    section_title,
)


def render_history():
    with card("history"):
        section_title(
            "🕓",
            "היסטוריית שיבוצים",
            "כל הרצת שיבוץ נשמרת במסד הנתונים יחד עם המדדים שלה.",
        )
        if not st.session_state.get("db_connected"):
            empty_state(
                "🔌",
                "מסד הנתונים TiDB אינו מחובר כרגע",
                "הגדירו את .streamlit/secrets.toml כדי לשמור ולצפות בהיסטוריית שיבוצים.",
            )
        else:
            runs_df = fetch_matching_runs()
            if runs_df.empty:
                empty_state(
                    "🕓",
                    "עדיין לא נשמרו הרצות שיבוץ",
                    "הריצו שיבוץ בלשונית 'הרצת שיבוץ ובדיקת ביצועים'.",
                )
            else:
                display_runs = runs_df.rename(
                    columns={
                        "run_id": "מזהה הרצה",
                        "run_timestamp": "תאריך ושעה",
                        "total_candidates": "מועמדים",
                        "matched_candidates": "שובצו",
                        "match_rate": "שיעור שיבוץ",
                        "fill_rate": "תפוסה",
                        "avg_compatibility": "התאמה ממוצעת",
                        "blocking_pairs": "זוגות חוסמים",
                        "runtime_seconds": "זמן ריצה (שניות)",
                    }
                )
                render_table(display_runs)

                section_title("🔎", "פירוט שיבוצים להרצה נבחרת")
                selected_run_id = st.selectbox(
                    "בחר מזהה הרצה לצפייה בשיבוצים",
                    options=runs_df["run_id"].tolist(),
                    key="history_run_select",
                )
                assignments_df = fetch_run_assignments(int(selected_run_id))
                render_table(assignments_df)
