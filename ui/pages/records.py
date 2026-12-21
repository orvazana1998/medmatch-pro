from __future__ import annotations

import html

import streamlit as st

from config import (
    COMPONENT_LABELS,
    KNOWN_CERTIFICATIONS,
    KNOWN_HOSPITALS,
    KNOWN_REGIONS,
    KNOWN_SKILLS,
    KNOWN_SPECIALTIES,
)
from models.entities import Department, Intern
from services.db import (
    DB_ERRORS,
    delete_department,
    delete_intern,
    save_intern,
    update_department,
    update_intern,
)
from ui.components import (
    _set_flash,
    card,
    empty_state,
    section_title,
    select_or_manual_multi,
    select_or_manual_single,
)

from utils.validation import validate_department, validate_intern


def _options_with(current: list[str] | str, known: list[str]) -> list[str]:
    """Known options plus any current custom values, de-duplicated, order kept."""
    values = [current] if isinstance(current, str) else list(current)
    return list(dict.fromkeys([*known, *[v for v in values if v]]))


def _persist_intern_update(updated: Intern) -> None:
    if st.session_state.get("db_connected"):
        try:
            update_intern(updated)
        except DB_ERRORS:
            st.error("שמירת העדכון במסד הנתונים נכשלה.")
            return
    st.session_state.interns = [
        updated if i.intern_id == updated.intern_id else i
        for i in st.session_state.interns
    ]
    st.session_state.matching_bundle = None
    _set_flash(
        f"פרטי המועמד {updated.intern_id} עודכנו. יש להריץ שיבוץ מחדש כדי לראות תוצאות עדכניות."
    )
    st.rerun()


def _persist_intern_delete(intern_id: str) -> None:
    if st.session_state.get("db_connected"):
        try:
            delete_intern(intern_id)
        except DB_ERRORS:
            st.error("המחיקה ממסד הנתונים נכשלה.")
            return
    st.session_state.interns = [
        i for i in st.session_state.interns if i.intern_id != intern_id
    ]
    st.session_state.matching_bundle = None
    _set_flash(f"המועמד {intern_id} נמחק מהמערכת.")
    st.rerun()


def _persist_department_update(updated: Department) -> None:
    if st.session_state.get("db_connected"):
        try:
            update_department(updated)
        except DB_ERRORS:
            st.error("שמירת העדכון במסד הנתונים נכשלה.")
            return
    st.session_state.departments = [
        updated if d.department_id == updated.department_id else d
        for d in st.session_state.departments
    ]
    st.session_state.matching_bundle = None
    _set_flash(
        f"המחלקה {updated.department_id} עודכנה. יש להריץ שיבוץ מחדש כדי לראות תוצאות עדכניות."
    )
    st.rerun()


def _persist_department_delete(department_id: str) -> None:
    if st.session_state.get("db_connected"):
        try:
            delete_department(department_id)
        except DB_ERRORS:
            st.error("המחיקה ממסד הנתונים נכשלה.")
            return
    st.session_state.departments = [
        d for d in st.session_state.departments if d.department_id != department_id
    ]
    st.session_state.matching_bundle = None
    _set_flash(f"המחלקה {department_id} נמחקה מהמערכת.")
    st.rerun()


def render_intern_manager(prefix: str) -> None:
    """Edit / delete an existing intern record."""
    with card(f"{prefix}_intern_manager"):
        section_title(
            "✏️",
            "עריכה ומחיקה של מועמדים",
            "בחרו מועמד כדי לעדכן את הפרופיל המקצועי שלו או למחוק אותו.",
        )
        interns = st.session_state.interns
        if not interns:
            empty_state(
                "🗂️",
                "אין מועמדים לעריכה",
                "לאחר הגשת מועמדות היא תופיע כאן לעריכה ולמחיקה.",
            )
            return

        intern_map = {i.intern_id: i for i in interns}
        selected_id = st.selectbox(
            "בחירת מועמד",
            options=list(intern_map),
            format_func=lambda iid: f"{iid} — {intern_map[iid].full_name} ({intern_map[iid].specialty})",
            key=f"{prefix}_intern_select",
        )
        intern = intern_map[selected_id]
        k = f"{prefix}_intern_{selected_id}"

        with st.form(f"{k}_form"):
            c1, c2 = st.columns(2)
            with c1:
                st.text_input(
                    "מזהה מועמד (לא ניתן לשינוי)",
                    value=intern.intern_id,
                    disabled=True,
                    key=f"{k}_id",
                )
                full_name = st.text_input(
                    "שם מלא", value=intern.full_name, key=f"{k}_name"
                )
                spec_options = _options_with(intern.specialty, KNOWN_SPECIALTIES)
                specialty = st.selectbox(
                    "תחום התמחות",
                    spec_options,
                    index=spec_options.index(intern.specialty)
                    if intern.specialty in spec_options
                    else 0,
                    key=f"{k}_specialty",
                )
                gpa = st.number_input(
                    "ממוצע ציונים (טווח 0-100)",
                    min_value=0.0,
                    max_value=100.0,
                    value=float(min(max(intern.gpa, 0.0), 100.0)),
                    key=f"{k}_gpa",
                )
                experience = st.number_input(
                    "שנות ניסיון (בשנים)",
                    min_value=0.0,
                    value=float(max(intern.experience_years, 0.0)),
                    step=0.5,
                    key=f"{k}_exp",
                )
            with c2:
                certifications = st.multiselect(
                    "הסמכות",
                    _options_with(intern.certifications, KNOWN_CERTIFICATIONS),
                    default=list(dict.fromkeys(intern.certifications)),
                    accept_new_options=True,
                    key=f"{k}_certs",
                )
                skills = st.multiselect(
                    "מיומנויות",
                    _options_with(intern.skills, KNOWN_SKILLS),
                    default=list(dict.fromkeys(intern.skills)),
                    accept_new_options=True,
                    key=f"{k}_skills",
                )
                region_options = [""] + _options_with(intern.region, KNOWN_REGIONS)
                region = st.selectbox(
                    "אזור מגורים",
                    region_options,
                    index=region_options.index(intern.region)
                    if intern.region in region_options
                    else 0,
                    key=f"{k}_region",
                )
                interview = st.number_input(
                    "ציון ראיון (טווח 0-100)",
                    min_value=0.0,
                    max_value=100.0,
                    value=float(min(max(intern.interview_score, 0.0), 100.0)),
                    key=f"{k}_interview",
                )
            save = st.form_submit_button("💾 שמירת שינויים", type="primary")

        if save:
            updated = Intern(
                intern_id=intern.intern_id,
                full_name=full_name.strip(),
                specialty=specialty.strip(),
                gpa=float(gpa),
                experience_years=float(experience),
                certifications=certifications,
                skills=skills,
                region=region.strip(),
                interview_score=float(interview),
            )
            errors = validate_intern(updated)
            if errors:
                for err in errors:
                    st.error(err)
            else:
                _persist_intern_update(updated)

        with st.popover("🗑️ מחיקת המועמד", use_container_width=False):
            st.markdown(
                f"**למחוק את {html.escape(intern.full_name)} ({intern.intern_id})?**  \n"
                "הפעולה תמחק את הרשומה מהמערכת וממסד הנתונים, כולל שיבוצים היסטוריים שלה, ואינה ניתנת לביטול."
            )
            if st.button("כן, מחק לצמיתות", type="primary", key=f"{k}_delete_confirm"):
                _persist_intern_delete(intern.intern_id)


def render_department_manager() -> None:
    """Edit / delete an existing department record."""
    with card("department_manager"):
        section_title(
            "✏️",
            "עריכה ומחיקה של מחלקות ותקנים",
            "עדכון קיבולת, דרישות סף ומשקלי התאמה, או מחיקת מחלקה.",
        )
        departments = st.session_state.departments
        if not departments:
            empty_state(
                "🏥",
                "אין מחלקות לעריכה",
                "לאחר הוספת מחלקה היא תופיע כאן לעריכה ולמחיקה.",
            )
            return

        dept_map = {d.department_id: d for d in departments}
        selected_id = st.selectbox(
            "בחירת מחלקה",
            options=list(dept_map),
            format_func=lambda did: f"{did} — {dept_map[did].hospital_name} | {dept_map[did].department_name}",
            key="dept_manager_select",
        )
        dept = dept_map[selected_id]
        k = f"dept_edit_{selected_id}"
        weights_pct = {
            key: int(round(float(dept.weights.get(key, 0.0)) * 100))
            for key in COMPONENT_LABELS
        }

        with st.form(f"{k}_form"):
            c1, c2 = st.columns(2)
            with c1:
                st.text_input(
                    "מזהה מחלקה (לא ניתן לשינוי)",
                    value=dept.department_id,
                    disabled=True,
                    key=f"{k}_id",
                )
                hospital_id = st.text_input(
                    "מזהה מוסד", value=dept.hospital_id, key=f"{k}_hid"
                )
                hosp_options = _options_with(dept.hospital_name, KNOWN_HOSPITALS)
                hospital_name = st.selectbox(
                    "שם בית החולים",
                    hosp_options,
                    index=hosp_options.index(dept.hospital_name)
                    if dept.hospital_name in hosp_options
                    else 0,
                    key=f"{k}_hname",
                )
                department_name = st.text_input(
                    "שם המחלקה", value=dept.department_name, key=f"{k}_dname"
                )
                spec_options = _options_with(dept.required_specialty, KNOWN_SPECIALTIES)
                specialty = st.selectbox(
                    "תחום התמחות נדרש",
                    spec_options,
                    index=spec_options.index(dept.required_specialty)
                    if dept.required_specialty in spec_options
                    else 0,
                    key=f"{k}_spec",
                )
                capacity = st.number_input(
                    "מספר תקנים (יחידות)",
                    min_value=0,
                    value=int(max(dept.capacity, 0)),
                    step=1,
                    key=f"{k}_cap",
                )
            with c2:
                minimum_gpa = st.number_input(
                    "ממוצע ציונים מינימלי (טווח 0-100)",
                    min_value=0.0,
                    max_value=100.0,
                    value=float(min(max(dept.minimum_gpa, 0.0), 100.0)),
                    key=f"{k}_mingpa",
                )
                minimum_experience = st.number_input(
                    "ניסיון מינימלי (בשנים)",
                    min_value=0.0,
                    value=float(max(dept.minimum_experience, 0.0)),
                    step=0.5,
                    key=f"{k}_minexp",
                )
                req_certs = st.multiselect(
                    "הסמכות חובה",
                    _options_with(dept.required_certifications, KNOWN_CERTIFICATIONS),
                    default=list(dict.fromkeys(dept.required_certifications)),
                    accept_new_options=True,
                    key=f"{k}_certs",
                )
                req_skills = st.multiselect(
                    "מיומנויות חובה",
                    _options_with(dept.required_skills, KNOWN_SKILLS),
                    default=list(dict.fromkeys(dept.required_skills)),
                    accept_new_options=True,
                    key=f"{k}_skills",
                )
                region_options = [""] + _options_with(dept.region, KNOWN_REGIONS)
                region = st.selectbox(
                    "אזור",
                    region_options,
                    index=region_options.index(dept.region)
                    if dept.region in region_options
                    else 0,
                    key=f"{k}_region",
                )

            st.markdown("**משקלי התאמה (אחוזים, סה״כ חייב להסתכם ל-100%)**")
            w_cols = st.columns(5)
            new_weights = {}
            for col, key in zip(w_cols, COMPONENT_LABELS):
                with col:
                    new_weights[key] = st.number_input(
                        f"{COMPONENT_LABELS[key]} (%)",
                        min_value=0,
                        max_value=100,
                        value=weights_pct[key],
                        key=f"{k}_w_{key}",
                    )
            save = st.form_submit_button("💾 שמירת שינויים", type="primary")

        if save:
            updated = Department(
                department_id=dept.department_id,
                hospital_id=hospital_id.strip(),
                hospital_name=hospital_name.strip(),
                department_name=department_name.strip(),
                required_specialty=specialty.strip(),
                capacity=int(capacity),
                minimum_gpa=float(minimum_gpa),
                minimum_experience=float(minimum_experience),
                required_certifications=req_certs,
                required_skills=req_skills,
                region=region.strip(),
                weights={key: value / 100 for key, value in new_weights.items()},
            )
            errors = validate_department(updated)
            if not updated.hospital_id:
                errors.append("מזהה מוסד חובה")
            if errors:
                for err in errors:
                    st.error(err)
            else:
                _persist_department_update(updated)

        with st.popover("🗑️ מחיקת המחלקה", use_container_width=False):
            st.markdown(
                f"**למחוק את {html.escape(dept.hospital_name)} — {html.escape(dept.department_name)} ({dept.department_id})?**  \n"
                "הפעולה תמחק את המחלקה מהמערכת וממסד הנתונים, כולל שיבוצים היסטוריים שלה. "
                "בית חולים שלא יישארו לו מחלקות יוסר גם הוא."
            )
            if st.button("כן, מחק לצמיתות", type="primary", key=f"{k}_delete_confirm"):
                _persist_department_delete(dept.department_id)


# ---------------------------------------------------------------------------
# Screens
# ---------------------------------------------------------------------------


def render_intern_form():
    with card("intern_submit"):
        section_title(
            "📝",
            "הגשת מועמדות",
            "מלאו את הפרופיל המקצועי. השדות מסומנים לפי יחידות המידה שלהם.",
        )
        with st.form("intern_form"):
            c1, c2 = st.columns(2)
            with c1:
                intern_id = st.text_input("מזהה מועמד (מזהה ייחודי)")
                full_name = st.text_input("שם מלא")
                specialty = select_or_manual_single(
                    "תחום התמחות", KNOWN_SPECIALTIES, "specialty"
                )
                gpa = st.number_input(
                    "ממוצע ציונים (טווח 0-100)",
                    min_value=0.0,
                    max_value=100.0,
                    value=85.0,
                )
                experience = st.number_input(
                    "שנות ניסיון (בשנים)", min_value=0.0, value=1.0, step=0.5
                )
            with c2:
                certifications = select_or_manual_multi(
                    "הסמכות", KNOWN_CERTIFICATIONS, "certifications"
                )
                skills = select_or_manual_multi("מיומנויות", KNOWN_SKILLS, "skills")
                region = select_or_manual_single("אזור מגורים", KNOWN_REGIONS, "region")
                interview = st.number_input(
                    "ציון ראיון (טווח 0-100)",
                    min_value=0.0,
                    max_value=100.0,
                    value=80.0,
                )
            submitted = st.form_submit_button("הגש מועמדות", type="primary")

        if submitted:
            intern = Intern(
                intern_id=intern_id.strip(),
                full_name=full_name.strip(),
                specialty=specialty.strip(),
                gpa=float(gpa),
                experience_years=float(experience),
                certifications=certifications,
                skills=skills,
                region=region.strip(),
                interview_score=float(interview),
            )
            errors = validate_intern(intern)
            if any(i.intern_id == intern.intern_id for i in st.session_state.interns):
                errors.append("מזהה מועמד כבר קיים")
            if errors:
                for err in errors:
                    st.error(err)
            else:
                if st.session_state.get("db_connected"):
                    try:
                        save_intern(intern)
                    except DB_ERRORS:
                        st.error(
                            "שמירת המועמד נכשלה. בדקו את השדות ואת החיבור ונסו שוב."
                        )
                        return
                st.session_state.interns.append(intern)
                st.session_state.matching_bundle = None
                _set_flash("המועמדות נשמרה בהצלחה")
                st.rerun()
