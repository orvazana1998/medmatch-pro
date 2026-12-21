from dataclasses import replace
from io import BytesIO

import pandas as pd
import streamlit as st

from services.matching_service import run_matching
from ui.components import render_table
from ui.dashboard import tiles

S = st.session_state


def stats(bundle):
    ranks = [
        bundle.candidate_rankings[i].index(d) + 1
        for i, d in bundle.result.matches.items()
    ]
    return {
        "שיעור שיבוץ (%)": round(bundle.metrics["match_rate"], 1),
        "תפוסה (%)": round(bundle.metrics["fill_rate"], 1),
        "עדיפות ממוצעת": round(sum(ranks) / len(ranks), 2) if ranks else "—",
        "יציבות": "יציב" if not bundle.blocking_pairs else "לא יציב",
        "זוגות חוסמים": len(bundle.blocking_pairs),
    }


def overview():
    b = S.matching_bundle
    tiles(
        [
            ("מועמדים", len(S.interns), "users"),
            ("מחלקות", len(S.departments), "building"),
            ("סה״כ תקנים", sum(o.capacity for o in S.departments), "bag"),
        ]
    )
    if b:
        tiles(
            [
                ("שיעור שיבוץ", f"{b.metrics['match_rate']:.1f}%", "check"),
                ("תפוסה", f"{b.metrics['fill_rate']:.1f}%", "chart"),
                ("עדיפות ממוצעת", stats(b)["עדיפות ממוצעת"], "star"),
                ("יציבות", stats(b)["יציבות"], "shield"),
            ]
        )
        st.caption("העדיפות מחושבת לפי דירוג ההתאמה המקצועית של המערכת בקרב המשובצים.")


def compare(interns, depts, selected, capacity):
    revised = [
        replace(d, capacity=capacity) if d.department_id == selected else d
        for d in depts
    ]
    return [
        dict(תרחיש=label, **stats(run_matching(interns, ds)))
        for label, ds in [("נוכחי", depts), ("הדמיה", revised)]
    ]


def scenario():
    with st.expander("מה יקרה אם נשנה את קיבולת המחלקה?"):
        if not S.departments or not S.interns:
            st.info("להשוואה יש להזין מועמדים ומחלקות.")
            return
        d = st.selectbox(
            "מחלקה להדמיה",
            S.departments,
            format_func=lambda o: f"{o.hospital_name} · {o.department_name} ({o.department_id})",
        )
        capacity = st.number_input(
            "קיבולת חלופית",
            0,
            value=int(d.capacity) + 1,
            key="scenario_" + d.department_id,
        )
        st.caption(
            f"קיבולת נוכחית {d.capacity} • ההדמיה לא תשנה את השיבוץ או ההיסטוריה"
        )
        if st.button("השוואת תרחישים"):
            with st.spinner("בודק את שני התרחישים…"):
                render_table(
                    pd.DataFrame(
                        compare(S.interns, S.departments, d.department_id, capacity)
                    )
                )


def safe_frame(frame):
    return frame.map(
        lambda v: "'" + v
        if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
        else v
    )


def workbook(bundle, interns, depts):
    by_id = {d.department_id: d for d in depts}
    table = []
    for i in interns:
        did = bundle.result.matches.get(i.intern_id)
        d = by_id.get(did)
        table.append(
            {
                "מזהה מועמד": i.intern_id,
                "שם": i.full_name,
                "מוסד": d.hospital_name if d else "לא שובץ",
                "מחלקה": d.department_name if d else "",
                "התאמה": bundle.scores.get((i.intern_id, did)),
            }
        )
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for name, df in [
            ("תוצאות", safe_frame(pd.DataFrame(table))),
            ("מדדים", pd.DataFrame([stats(bundle)])),
        ]:
            df.to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.sheet_view.rightToLeft = True
            sheet.freeze_panes = "A2"
            for column in sheet.columns:
                sheet.column_dimensions[column[0].column_letter].width = 24
    return buf.getvalue()


def reports(bundle):
    a, b = st.columns(2)
    a.download_button(
        "דוח שיבוץ ומדדים · Excel",
        workbook(bundle, S.interns, S.departments),
        "medmatch.xlsx",
    )
    b.download_button(
        "מדדי השיבוץ · CSV",
        pd.DataFrame([stats(bundle)]).to_csv(index=False).encode("utf-8-sig"),
        "metrics.csv",
    )
