from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from algorithm.eligibility import check_eligibility
from algorithm.scoring import calculate_compatibility_score
from config import (
    CHART_PALETTE,
    COMPONENT_LABELS,
    DARK_BLUE,
    LIGHT_BLUE,
    PRIMARY_BLUE,
    SKY_BLUE,
)
from models.entities import Department, Intern
from ui.components import (
    badge_html,
    card,
    empty_state,
    render_table,
    section_title,
    style_plotly,
)
from ui.insights import reports, safe_frame


def build_solution_quality_table(bundle) -> pd.DataFrame:
    """Verify key invariants of the final Gale–Shapley result."""
    intern_map = {i.intern_id: i for i in st.session_state.interns}
    dept_map = {d.department_id: d for d in st.session_state.departments}
    matches = bundle.result.matches

    assigned = [
        i for group in bundle.result.department_assignments.values() for i in group
    ]
    unique_candidate_ids = len(assigned) == len(set(assigned)) and set(assigned) == set(
        matches
    )

    assigned_counts = {}
    eligible_count = 0
    for intern_id, dept_id in matches.items():
        assigned_counts[dept_id] = assigned_counts.get(dept_id, 0) + 1
        intern = intern_map.get(intern_id)
        department = dept_map.get(dept_id)
        if (
            intern is not None
            and department is not None
            and check_eligibility(intern, department).eligible
        ):
            eligible_count += 1

    capacity_ok = all(
        assigned_counts.get(dept_id, 0) <= department.capacity
        for dept_id, department in dept_map.items()
    )
    all_matches_eligible = eligible_count == len(matches)
    stable = len(bundle.blocking_pairs) == 0

    eligible_pct = 100.0 if not matches else 100.0 * eligible_count / len(matches)

    return pd.DataFrame(
        [
            {
                "בדיקה": "כל מתמחה משובץ לכל היותר פעם אחת",
                "תוצאה": "עבר" if unique_candidate_ids else "נכשל",
                "ערך": "0 כפילויות" if unique_candidate_ids else "נמצאה כפילות",
            },
            {
                "בדיקה": "אין חריגה מקיבולת המחלקות",
                "תוצאה": "עבר" if capacity_ok else "נכשל",
                "ערך": "0 חריגות" if capacity_ok else "נמצאה חריגה",
            },
            {
                "בדיקה": "כל השיבוצים עומדים בתנאי הסף",
                "תוצאה": "עבר" if all_matches_eligible else "נכשל",
                "ערך": f"{eligible_pct:.1f}% שיבוצים תקינים",
            },
            {
                "בדיקה": "שיבוץ יציב",
                "תוצאה": "עבר" if stable else "נכשל",
                "ערך": f"{len(bundle.blocking_pairs)} זוגות חוסמים",
            },
        ]
    )


def render_score_breakdown(
    bundle, intern_map: dict[str, Intern], dept_map: dict[str, Department]
) -> None:
    """Explainability section: break down a matched intern's compatibility score."""
    with card("score_breakdown"):
        section_title(
            "🔍",
            "הסברתיות לציון ההתאמה (Score Breakdown)",
            "בחרו מתמחה משובץ כדי לראות את פירוט 5 רכיבי ציון ההתאמה, "
            "המשקל של כל רכיב במחלקה, והתרומה שלו לציון הסופי.",
        )

        matched_ids = list(bundle.result.matches.keys())
        if not matched_ids:
            empty_state(
                "🔍", "אין שיבוצים להסברה", "הריצו שיבוץ שבו לפחות מתמחה אחד שובץ."
            )
            return

        option_labels = {
            intern_id: f"{intern_id} — {intern_map[intern_id].full_name} ({dept_map[bundle.result.matches[intern_id]].hospital_name} | {dept_map[bundle.result.matches[intern_id]].department_name})"
            for intern_id in matched_ids
        }
        selected_id = st.selectbox(
            "בחירת מתמחה משובץ",
            options=matched_ids,
            format_func=lambda cid: option_labels[cid],
            key="score_breakdown_intern",
        )

        intern = intern_map[selected_id]
        dept_id = bundle.result.matches[selected_id]
        dept = dept_map[dept_id]
        breakdown = calculate_compatibility_score(intern, dept)
        dept_rank = bundle.department_rankings[dept_id][selected_id]

        m1, m2, m3 = st.columns(3)
        m1.metric("מחלקה משובצת", f"{dept.hospital_name} — {dept.department_name}")
        m2.metric("ציון התאמה סופי", f"{breakdown.total:.2f} / 100")
        m3.metric("דירוג במחלקה", f"#{dept_rank}")

        rows = []
        for key, comp_score in breakdown.components.items():
            weight = dept.weights[key]
            rows.append(
                {
                    "רכיב": COMPONENT_LABELS.get(key, key),
                    "ציון רכיב (0-100)": comp_score,
                    "משקל במחלקה (%)": round(weight * 100, 1),
                    "תרומה לציון הסופי": round(comp_score * weight, 2),
                }
            )
        breakdown_df = pd.DataFrame(rows)

        col_table, col_chart = st.columns([1.1, 1.2])
        with col_table:
            render_table(breakdown_df)
        with col_chart:
            fig = px.bar(
                breakdown_df,
                x="ציון רכיב (0-100)",
                y="רכיב",
                orientation="h",
                text="ציון רכיב (0-100)",
                color_discrete_sequence=[PRIMARY_BLUE],
            )
            fig.update_traces(
                texttemplate="%{text:.1f}",
                textposition="outside",
                marker_color=CHART_PALETTE[: len(breakdown_df)],
                hovertemplate="<b>%{y}</b><br>ציון רכיב: %{x:.1f}<extra></extra>",
            )
            fig.update_xaxes(range=[0, 112], title="ציון (0-100)")
            fig.update_yaxes(title="", autorange="reversed")
            st.plotly_chart(style_plotly(fig, height=300), use_container_width=True)


def render_results():
    bundle = st.session_state.matching_bundle
    if not bundle:
        empty_state(
            "📊",
            "אין תוצאות להצגה",
            "הריצו שיבוץ בלשונית 'הרצת שיבוץ ובדיקת ביצועים'. תוצאות מתאפסות אוטומטית אחרי כל שינוי בנתונים.",
        )
    else:
        metrics = bundle.metrics
        reports(bundle)
        section_title("📌", "מדדי ביצוע מרכזיים")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("משובצים", int(metrics["matched_candidates"]))
        c2.metric("שיעור שיבוץ", f"{metrics['match_rate']:.1f}%")
        c3.metric("תפוסה", f"{metrics['fill_rate']:.1f}%")
        c4.metric("זוגות חוסמים", int(metrics["blocking_pairs"]))

        c5, c6, c7 = st.columns(3)
        c5.metric("התאמה ממוצעת", f"{metrics['average_compatibility']:.1f}")
        c6.metric("הצעות", int(metrics["proposals"]))
        c7.metric("זמן בשניות", f"{metrics['runtime_seconds']:.6f}s")

        st.markdown(
            '<div class="mm-badges">'
            + badge_html(
                f"כיסוי תקנים: {metrics['fill_rate']:.1f}%",
                ok=metrics["fill_rate"] >= 99.99,
            )
            + badge_html(
                "שיבוץ יציב — לא נמצאו זוגות חוסמים"
                if not bundle.blocking_pairs
                else f"שיבוץ לא יציב — נמצאו {len(bundle.blocking_pairs)} זוגות חוסמים",
                ok=not bundle.blocking_pairs,
            )
            + "</div>",
            unsafe_allow_html=True,
        )

        intern_map = {i.intern_id: i for i in st.session_state.interns}
        dept_map = {d.department_id: d for d in st.session_state.departments}

        rows = []
        for intern_id, dept_id in bundle.result.matches.items():
            i = intern_map[intern_id]
            d = dept_map[dept_id]
            rows.append(
                {
                    "מזהה מועמד": intern_id,
                    "שם מועמד": i.full_name,
                    "מוסד": d.hospital_name,
                    "מחלקה": d.department_name,
                    "ציון התאמה (0-100)": bundle.scores[(intern_id, dept_id)],
                    "דירוג במחלקה": bundle.department_rankings[dept_id][intern_id],
                    "סטטוס": "שובץ",
                }
            )
        matches_df = pd.DataFrame(rows)
        with card("final_matching"):
            section_title("🧾", "שיבוץ סופי", f"{len(matches_df)} שיבוצים")
            if not matches_df.empty:
                render_table(matches_df)
                st.download_button(
                    "⬇️ הורד שיבוץ סופי (CSV)",
                    data=safe_frame(matches_df).to_csv(index=False).encode("utf-8-sig"),
                    file_name="matching_results.csv",
                    mime="text/csv",
                )
            else:
                empty_state(
                    "📭",
                    "אין שיבוצים להצגה",
                    "ייתכן שאף מועמד לא עמד בתנאי הסף של המחלקות.",
                )

        render_score_breakdown(bundle, intern_map, dept_map)

        chart_col1, chart_col2 = st.columns(2)
        with chart_col1:
            with card("score_distribution"):
                section_title("📶", "התפלגות ציוני התאמה")
                if not matches_df.empty:
                    bins = list(range(0, 101, 10))
                    labels = [f"{b}-{b + 10}" for b in bins[:-1]]
                    score_bins = pd.cut(
                        matches_df["ציון התאמה (0-100)"],
                        bins=bins,
                        labels=labels,
                        include_lowest=True,
                    )
                    score_dist = (
                        score_bins.value_counts()
                        .sort_index()
                        .rename_axis("טווח ציון")
                        .reset_index(name="מספר שיבוצים")
                    )
                    fig_score = px.bar(
                        score_dist,
                        x="טווח ציון",
                        y="מספר שיבוצים",
                        text="מספר שיבוצים",
                        color_discrete_sequence=[PRIMARY_BLUE],
                    )
                    fig_score.update_traces(
                        textposition="outside",
                        hovertemplate="<b>טווח %{x}</b><br>מספר שיבוצים: %{y}<extra></extra>",
                    )
                    st.plotly_chart(style_plotly(fig_score), use_container_width=True)
                else:
                    empty_state("📭", "אין שיבוצים להצגה")

        with chart_col2:
            with card("fill_rate_chart"):
                section_title("🏥", "אחוז איוש לפי בית חולים")
                if st.session_state.departments:
                    fill_rows = []
                    for d in st.session_state.departments:
                        assigned = len(
                            bundle.result.department_assignments.get(
                                d.department_id, []
                            )
                        )
                        pct = (
                            0.0
                            if d.capacity == 0
                            else round(100.0 * assigned / d.capacity, 1)
                        )
                        fill_rows.append(
                            {"בית חולים": d.hospital_name, "אחוז איוש (%)": pct}
                        )
                    fill_df = (
                        pd.DataFrame(fill_rows)
                        .groupby("בית חולים", as_index=False)
                        .mean()
                    )
                    fig_fill = px.bar(
                        fill_df,
                        x="בית חולים",
                        y="אחוז איוש (%)",
                        text="אחוז איוש (%)",
                        color_discrete_sequence=[DARK_BLUE],
                    )
                    fig_fill.update_traces(
                        texttemplate="%{text:.1f}%",
                        textposition="outside",
                        marker_color=[
                            DARK_BLUE
                            if v >= 99.99
                            else (PRIMARY_BLUE if v >= 75 else LIGHT_BLUE)
                            for v in fill_df["אחוז איוש (%)"]
                        ],
                        hovertemplate="<b>%{x}</b><br>אחוז איוש: %{y:.1f}%<extra></extra>",
                    )
                    fig_fill.update_xaxes(title="")
                    fig_fill.update_yaxes(range=[0, 115])
                    st.plotly_chart(style_plotly(fig_fill), use_container_width=True)
                else:
                    empty_state("📭", "אין מחלקות להצגה")

        table_col1, table_col2 = st.columns(2)

        with table_col1:
            with card("unmatched"):
                section_title("🙋", "מתמחים שלא שובצו")
                unmatched_rows = []
                for intern_id in bundle.result.unmatched_candidates:
                    prefs = bundle.candidate_rankings.get(intern_id, [])
                    if not prefs:
                        reason = "אין אף מחלקה שעבורה המועמד עומד בכל תנאי הסף"
                    else:
                        reason = (
                            "כל התקנים המתאימים אוישו על ידי מועמדים המדורגים גבוה יותר"
                        )
                    unmatched_rows.append({"מזהה מועמד": intern_id, "סיבה": reason})
                if unmatched_rows:
                    unmatched_df = pd.DataFrame(unmatched_rows)
                    render_table(unmatched_df)
                    st.download_button(
                        "⬇️ הורד לא שובצו (CSV)",
                        data=safe_frame(unmatched_df)
                        .to_csv(index=False)
                        .encode("utf-8-sig"),
                        file_name="unmatched_candidates.csv",
                        mime="text/csv",
                        key="download_unmatched",
                    )
                    section_title("📊", "סיבות לאי-שיבוץ")
                    reason_counts = (
                        unmatched_df["סיבה"]
                        .value_counts()
                        .rename_axis("סיבה")
                        .reset_index(name="כמות")
                    )
                    fig_reason = px.bar(
                        reason_counts,
                        x="כמות",
                        y="סיבה",
                        orientation="h",
                        text="כמות",
                        color_discrete_sequence=[DARK_BLUE],
                    )
                    fig_reason.update_traces(
                        textposition="outside",
                        marker_color=CHART_PALETTE[: len(reason_counts)],
                        hovertemplate="<b>%{y}</b><br>כמות: %{x}<extra></extra>",
                    )
                    fig_reason.update_yaxes(title="")
                    st.plotly_chart(
                        style_plotly(fig_reason, height=240),
                        use_container_width=True,
                    )
                else:
                    st.success("כל המתמחים שובצו.")

        with table_col2:
            with card("unfilled"):
                section_title("🪑", "תקנים שלא אוישו")
                unfilled_rows = []
                for dept_id, remaining in bundle.result.unfilled_positions.items():
                    if remaining > 0:
                        d = dept_map[dept_id]
                        unfilled_rows.append(
                            {
                                "מוסד": d.hospital_name,
                                "מחלקה": d.department_name,
                                "קיבולת": d.capacity,
                                "שובצו": d.capacity - remaining,
                                "תקנים פנויים": remaining,
                            }
                        )
                if unfilled_rows:
                    unfilled_df = pd.DataFrame(unfilled_rows)
                    render_table(unfilled_df)
                    st.download_button(
                        "⬇️ הורד תקנים לא מאוישים (CSV)",
                        data=safe_frame(unfilled_df)
                        .to_csv(index=False)
                        .encode("utf-8-sig"),
                        file_name="unfilled_positions.csv",
                        mime="text/csv",
                        key="download_unfilled",
                    )
                    section_title("📊", "תקנים פנויים לפי מחלקה")
                    unfilled_df["תווית"] = (
                        unfilled_df["מוסד"] + " — " + unfilled_df["מחלקה"]
                    )
                    fig_unfilled = px.bar(
                        unfilled_df,
                        x="תווית",
                        y="תקנים פנויים",
                        text="תקנים פנויים",
                        color_discrete_sequence=[SKY_BLUE],
                    )
                    fig_unfilled.update_traces(
                        textposition="outside",
                        hovertemplate="<b>%{x}</b><br>תקנים פנויים: %{y}<extra></extra>",
                    )
                    fig_unfilled.update_xaxes(title="")
                    fig_unfilled.update_yaxes(title="תקנים פנויים")
                    st.plotly_chart(
                        style_plotly(fig_unfilled, height=280),
                        use_container_width=True,
                    )
                else:
                    st.success("כל התקנים אוישו.")
