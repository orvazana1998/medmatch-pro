from __future__ import annotations

import pandas as pd
import streamlit as st

from config import (
    KNOWN_CERTIFICATIONS,
    KNOWN_HOSPITALS,
    KNOWN_REGIONS,
    KNOWN_SKILLS,
    KNOWN_SPECIALTIES,
)
from models.entities import Department
from services.db import (
    fetch_hospitals,
    save_department,
)
from ui.components import (
    _set_flash,
    card,
    empty_state,
    render_table,
    section_title,
    select_or_manual_multi,
    select_or_manual_single,
)
from ui.pages.records import (
    render_department_manager,
)
from utils.validation import validate_department


def render_departments():
    with card("hospitals_table"):
        section_title("🏥", "טבלת בתי חולים", "סיכום מחלקות ותקנים לכל בית חולים.")
        if st.session_state.get("db_connected"):
            hospitals_df = fetch_hospitals()
            if not hospitals_df.empty:
                hospitals_df = hospitals_df.rename(
                    columns={
                        "hospital_id": "מזהה מוסד",
                        "hospital_name": "בית חולים",
                        "region": "אזור",
                        "departments_count": "מספר מחלקות",
                        "total_capacity": "סה״כ תקנים",
                    }
                )
            render_table(hospitals_df)
        elif st.session_state.departments:
            hosp_rows = []
            for d in st.session_state.departments:
                hosp_rows.append(
                    {
                        "מזהה מוסד": d.hospital_id,
                        "בית חולים": d.hospital_name,
                        "אזור": d.region,
                        "תקנים": d.capacity,
                    }
                )
            hosp_df = (
                pd.DataFrame(hosp_rows)
                .groupby(["מזהה מוסד", "בית חולים", "אזור"], as_index=False)
                .agg(מספר_מחלקות=("תקנים", "count"), סהכ_תקנים=("תקנים", "sum"))
                .rename(
                    columns={
                        "מספר_מחלקות": "מספר מחלקות",
                        "סהכ_תקנים": "סה״כ תקנים",
                    }
                )
            )
            render_table(hosp_df)
        else:
            empty_state(
                "🏥",
                "אין בתי חולים רשומים עדיין",
                "הוסיפו מחלקה בטופס למטה או טענו נתוני דוגמה.",
            )

    with card("department_add"):
        section_title(
            "➕",
            "הוספת מחלקה / תקן",
            "הגדירו דרישות סף, קיבולת ומשקלי התאמה למחלקה חדשה.",
        )
        with st.form("department_form"):
            c1, c2 = st.columns(2)
            with c1:
                hospital_id = st.text_input("מזהה מוסד (מזהה ייחודי)")
                hospital_name = select_or_manual_single(
                    "שם בית החולים", KNOWN_HOSPITALS, "hospital_name"
                )
                department_id = st.text_input("מזהה מחלקה (מזהה ייחודי)")
                department_name = st.text_input("שם המחלקה")
                specialty = select_or_manual_single(
                    "תחום התמחות נדרש", KNOWN_SPECIALTIES, "req_specialty"
                )
                capacity = st.number_input(
                    "מספר תקנים (יחידות)", min_value=0, value=1, step=1
                )
            with c2:
                minimum_gpa = st.number_input(
                    "ממוצע ציונים מינימלי (טווח 0-100)",
                    min_value=0.0,
                    max_value=100.0,
                    value=80.0,
                )
                minimum_experience = st.number_input(
                    "ניסיון מינימלי (בשנים)", min_value=0.0, value=0.0, step=0.5
                )
                required_certs = select_or_manual_multi(
                    "הסמכות חובה", KNOWN_CERTIFICATIONS, "req_certs"
                )
                required_skills = select_or_manual_multi(
                    "מיומנויות חובה", KNOWN_SKILLS, "req_skills"
                )
                region = select_or_manual_single("אזור", KNOWN_REGIONS, "dept_region")

            st.markdown("**משקלי התאמה (אחוזים, סה״כ חייב להסתכם ל-100%)**")
            w1, w2, w3, w4, w5 = st.columns(5)
            with w1:
                gpa_w = st.number_input(
                    "ממוצע ציונים (%)", min_value=0, max_value=100, value=20
                )
            with w2:
                exp_w = st.number_input(
                    "ניסיון (%)", min_value=0, max_value=100, value=20
                )
            with w3:
                cert_w = st.number_input(
                    "הסמכות (%)", min_value=0, max_value=100, value=20
                )
            with w4:
                skill_w = st.number_input(
                    "מיומנויות (%)", min_value=0, max_value=100, value=20
                )
            with w5:
                interview_w = st.number_input(
                    "ראיון (%)", min_value=0, max_value=100, value=20
                )

            submitted = st.form_submit_button("שמור תקן", type="primary")

        if submitted:
            weights = {
                "gpa": gpa_w / 100,
                "experience": exp_w / 100,
                "certifications": cert_w / 100,
                "skills": skill_w / 100,
                "interview": interview_w / 100,
            }
            dept = Department(
                department_id=department_id.strip(),
                hospital_id=hospital_id.strip(),
                hospital_name=hospital_name.strip(),
                department_name=department_name.strip(),
                required_specialty=specialty.strip(),
                capacity=int(capacity),
                minimum_gpa=float(minimum_gpa),
                minimum_experience=float(minimum_experience),
                required_certifications=required_certs,
                required_skills=required_skills,
                region=region.strip(),
                weights=weights,
            )
            errors = validate_department(dept)
            if any(
                d.department_id == dept.department_id
                for d in st.session_state.departments
            ):
                errors.append("מזהה מחלקה כבר קיים")
            if errors:
                for err in errors:
                    st.error(err)
            else:
                if st.session_state.get("db_connected"):
                    save_department(dept)
                st.session_state.departments.append(dept)
                st.session_state.matching_bundle = None
                _set_flash("התקן נשמר בהצלחה")
                st.rerun()

    with card("departments_list"):
        section_title(
            "📋",
            "רשימת תקנים ומחלקות",
            f"{len(st.session_state.departments)} מחלקות רשומות",
        )
        if st.session_state.departments:
            departments_table = pd.DataFrame(
                [
                    {
                        "מזהה מחלקה": d.department_id,
                        "מוסד": d.hospital_name,
                        "מחלקה": d.department_name,
                        "התמחות": d.required_specialty,
                        "קיבולת": d.capacity,
                        "ממוצע מינימלי": d.minimum_gpa,
                        "ניסיון מינימלי בשנים": d.minimum_experience,
                        "הסמכות חובה": ", ".join(d.required_certifications),
                        "מיומנויות חובה": ", ".join(d.required_skills),
                    }
                    for d in st.session_state.departments
                ]
            )
            render_table(departments_table)
        else:
            empty_state("📭", "אין תקנים רשומים עדיין", "תקנים שתוסיפו יופיעו כאן.")

    render_department_manager()
