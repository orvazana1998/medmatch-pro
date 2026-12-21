from __future__ import annotations

import pandas as pd
import streamlit as st

from ui.components import (
    card,
    empty_state,
    render_table,
    section_title,
)
from ui.pages.results import build_solution_quality_table


def render_quality():
    bundle = st.session_state.matching_bundle
    if bundle is None:
        empty_state(
            "✅",
            "אין עדיין תוצאה לבדיקה",
            "כדי לבצע בדיקות איכות יש להריץ שיבוץ תחילה.",
        )
    else:
        with card("quality_checks"):
            section_title(
                "✅",
                "בדיקות מערכת ואיכות פתרון",
                "המסך מבצע בדיקות אוטומטיות על תוצאת השיבוץ האחרון, "
                "כדי לוודא שהפתרון תקין, יציב ועומד בתנאי הסף ובקיבולות שהוגדרו.",
            )
            quality_df = build_solution_quality_table(bundle)
            render_table(quality_df)

            all_pass = bool((quality_df["תוצאה"] == "עבר").all())
            if all_pass:
                st.success("✅ כל בדיקות האיכות עברו בהצלחה.")
            else:
                st.error("❌ לפחות בדיקת איכות אחת נכשלה. יש לבדוק את תוצאות השיבוץ.")

        with card("quality_metrics"):
            section_title("📐", "מדדי איכות נוספים")
            quality_metrics = pd.DataFrame(
                [
                    {
                        "מדד": "שיעור שיבוץ",
                        "ערך": round(float(bundle.metrics["match_rate"]), 2),
                    },
                    {
                        "מדד": "תפוסה",
                        "ערך": round(float(bundle.metrics["fill_rate"]), 2),
                    },
                    {
                        "מדד": "התאמה ממוצעת",
                        "ערך": round(float(bundle.metrics["average_compatibility"]), 2),
                    },
                    {
                        "מדד": "זוגות חוסמים",
                        "ערך": int(bundle.metrics["blocking_pairs"]),
                    },
                ]
            )
            render_table(quality_metrics)
