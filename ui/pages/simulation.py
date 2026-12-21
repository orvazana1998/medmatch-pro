from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from config import (
    DARK_BLUE,
    PRIMARY_BLUE,
    SKY_BLUE,
)
from services.benchmark import run_full_benchmark
from services.db import (
    save_matching_run,
)
from services.matching_service import run_matching
from ui.components import (
    _set_flash,
    card,
    empty_state,
    render_table,
    section_title,
    style_plotly,
)
from ui.insights import scenario


def render_simulation():
    scenario()
    with card("run_matching"):
        section_title(
            "🚀",
            "הרצת Gale–Shapley",
            "הפעלת מנוע השיבוץ על הנתונים הטעונים כעת במערכת.",
        )
        st.markdown(
            f'<div class="mm-kv"><span>מועמדים <b>{len(st.session_state.interns)}</b></span>'
            f"<span>מחלקות <b>{len(st.session_state.departments)}</b></span>"
            f"<span>תקנים <b>{sum(max(0, d.capacity) for d in st.session_state.departments)}</b></span></div>",
            unsafe_allow_html=True,
        )
        if st.button("🚀 בצע שיבוץ", type="primary"):
            if not st.session_state.interns:
                st.error("אין מתמחים במערכת")
            elif not st.session_state.departments:
                st.error("אין תקנים במערכת")
            else:
                with st.spinner("מחשב שיבוץ ובודק יציבות…"):
                    bundle = run_matching(
                        st.session_state.interns,
                        st.session_state.departments,
                    )
                if st.session_state.get("db_connected"):
                    run_id = save_matching_run(bundle)
                    _set_flash(f"השיבוץ הסתיים ונשמר בהיסטוריה (הרצה #{run_id}).")
                else:
                    _set_flash("השיבוץ הסתיים")
                st.session_state.matching_bundle = bundle
                st.session_state.runtime_history.append(
                    {
                        "מספר מועמדים": len(st.session_state.interns),
                        "זמן בשניות": bundle.metrics["runtime_seconds"],
                    }
                )
                st.rerun()

    with card("benchmark"):
        section_title(
            "⏱️",
            "בדיקת ביצועים מלאה — זמן ריצה כתלות בגודל הקלט",
            "הבדיקה מריצה את מנוע השיבוץ על 10, 50, 100, 250, 500 ו-1000 מועמדים, "
            "5 פעמים לכל גודל. נתוני בדיקת הביצועים סינתטיים וקבועים לצורך השוואה הוגנת, "
            "והם אינם משנים את נתוני המועמדים והתקנים שכבר טעונים במערכת.",
        )

        if st.button("📊 הרץ בדיקת ביצועים מלאה"):
            with st.spinner("מריץ 30 בדיקות ביצועים..."):
                st.session_state.benchmark_results = run_full_benchmark()
            st.success("בדיקת הביצועים הסתיימה בהצלחה.")

        benchmark_df = st.session_state.benchmark_results
        if benchmark_df is not None and not benchmark_df.empty:
            render_table(benchmark_df.round(8))

            section_title("📈", "זמן ריצה ממוצע כתלות במספר המועמדים")
            fig_bench = px.line(
                benchmark_df,
                x="מספר מועמדים",
                y="זמן ממוצע בשניות",
                markers=True,
                color_discrete_sequence=[DARK_BLUE],
            )
            fig_bench.update_traces(
                line=dict(width=3, shape="spline"),
                marker=dict(
                    size=9, color=SKY_BLUE, line=dict(width=2, color="#FFFFFF")
                ),
                fill="tozeroy",
                fillcolor="rgba(21, 101, 192, 0.08)",
                hovertemplate="<b>%{x} מועמדים</b><br>זמן ריצה ממוצע: %{y:.6f} שניות<extra></extra>",
            )
            fig_bench.update_xaxes(title="מספר מועמדים")
            fig_bench.update_yaxes(title="זמן ריצה ממוצע (שניות)")
            st.plotly_chart(style_plotly(fig_bench), use_container_width=True)

            st.caption(
                "לדיון בדוח: Gale–Shapley הקלאסי הוא בעל סיבוכיות ריבועית במקרה הגרוע "
                "במספר המשתתפים/העדפות. ביישום Many-to-One בפועל זמן הריצה תלוי גם "
                "במספר המחלקות, בקיבולות ובמספר ההצעות שנוצרו."
            )
        else:
            empty_state(
                "⏱️",
                "עדיין לא הורצה בדיקת ביצועים",
                "לחצו על 'הרץ בדיקת ביצועים מלאה' כדי למדוד זמני ריצה.",
            )

    if len(st.session_state.runtime_history) >= 2:
        with card("runtime_history"):
            section_title("🕓", "הרצות רגילות שבוצעו בסשן הנוכחי")
            history_df = pd.DataFrame(st.session_state.runtime_history).sort_values(
                "מספר מועמדים"
            )
            fig_hist = px.line(
                history_df,
                x="מספר מועמדים",
                y="זמן בשניות",
                markers=True,
                color_discrete_sequence=[PRIMARY_BLUE],
            )
            fig_hist.update_traces(
                line=dict(width=3),
                marker=dict(
                    size=9, color=PRIMARY_BLUE, line=dict(width=2, color="#FFFFFF")
                ),
                hovertemplate="<b>%{x} מועמדים</b><br>זמן ריצה: %{y:.6f} שניות<extra></extra>",
            )
            fig_hist.update_xaxes(title="מספר מועמדים")
            fig_hist.update_yaxes(title="זמן ריצה (שניות)")
            st.plotly_chart(style_plotly(fig_hist), use_container_width=True)
