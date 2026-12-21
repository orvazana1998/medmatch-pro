from __future__ import annotations

import streamlit as st

from models.entities import Department, Intern
from services.db import (
    DB_ERRORS,
    clear_database,
    fetch_departments,
    fetch_interns,
    save_bulk_data,
)


def sync_from_db() -> None:
    """Load interns and departments from TiDB into session state."""
    try:
        st.session_state.departments = fetch_departments()
        st.session_state.interns = fetch_interns()
        st.session_state.db_connected = True
        st.session_state.db_error = None
    except DB_ERRORS:
        st.session_state.db_connected = False
        raise


def load_sample_data() -> None:
    """Load a larger demo scenario: 50 candidates and 12 departments across 6 hospitals."""
    equal_weights = {
        "gpa": 0.2,
        "experience": 0.2,
        "certifications": 0.2,
        "skills": 0.2,
        "interview": 0.2,
    }

    departments = [
        Department(
            department_id="D1",
            hospital_id="H1",
            hospital_name="הדסה עין כרם",
            department_name="קרדיולוגיה",
            required_specialty="קרדיולוגיה",
            capacity=4,
            minimum_gpa=80.0,
            minimum_experience=1.0,
            required_certifications=["BLS", "ACLS"],
            required_skills=["אולטרסאונד"],
            region="ירושלים",
            weights=equal_weights,
        ),
        Department(
            department_id="D2",
            hospital_id="H1",
            hospital_name="הדסה עין כרם",
            department_name="רפואה פנימית",
            required_specialty="רפואה פנימית",
            capacity=4,
            minimum_gpa=76.0,
            minimum_experience=0.5,
            required_certifications=["BLS"],
            required_skills=[],
            region="ירושלים",
            weights=equal_weights,
        ),
        Department(
            department_id="D3",
            hospital_id="H2",
            hospital_name="איכילוב",
            department_name="קרדיולוגיה",
            required_specialty="קרדיולוגיה",
            capacity=4,
            minimum_gpa=82.0,
            minimum_experience=1.0,
            required_certifications=["BLS", "ACLS"],
            required_skills=[],
            region="תל אביב",
            weights=equal_weights,
        ),
        Department(
            department_id="D4",
            hospital_id="H2",
            hospital_name="איכילוב",
            department_name="רפואת חירום",
            required_specialty="רפואת חירום",
            capacity=4,
            minimum_gpa=75.0,
            minimum_experience=0.5,
            required_certifications=["ACLS"],
            required_skills=[],
            region="תל אביב",
            weights=equal_weights,
        ),
        Department(
            department_id="D5",
            hospital_id="H3",
            hospital_name="שערי צדק",
            department_name="רפואת ילדים",
            required_specialty="רפואת ילדים",
            capacity=4,
            minimum_gpa=80.0,
            minimum_experience=1.0,
            required_certifications=["PALS"],
            required_skills=["הוראה קלינית"],
            region="ירושלים",
            weights=equal_weights,
        ),
        Department(
            department_id="D6",
            hospital_id="H3",
            hospital_name="שערי צדק",
            department_name="רפואה פנימית",
            required_specialty="רפואה פנימית",
            capacity=4,
            minimum_gpa=78.0,
            minimum_experience=0.5,
            required_certifications=["BLS"],
            required_skills=["מחקר קליני"],
            region="ירושלים",
            weights=equal_weights,
        ),
        Department(
            department_id="D7",
            hospital_id="H4",
            hospital_name="רמב״ם",
            department_name="רפואת ילדים",
            required_specialty="רפואת ילדים",
            capacity=4,
            minimum_gpa=82.0,
            minimum_experience=1.0,
            required_certifications=["PALS"],
            required_skills=[],
            region="חיפה",
            weights=equal_weights,
        ),
        Department(
            department_id="D8",
            hospital_id="H4",
            hospital_name="רמב״ם",
            department_name="נוירולוגיה",
            required_specialty="נוירולוגיה",
            capacity=4,
            minimum_gpa=80.0,
            minimum_experience=1.0,
            required_certifications=["BLS"],
            required_skills=["מחקר קליני"],
            region="חיפה",
            weights=equal_weights,
        ),
        Department(
            department_id="D9",
            hospital_id="H5",
            hospital_name="סורוקה",
            department_name="רפואת חירום",
            required_specialty="רפואת חירום",
            capacity=4,
            minimum_gpa=72.0,
            minimum_experience=0.5,
            required_certifications=["ACLS"],
            required_skills=[],
            region="דרום",
            weights=equal_weights,
        ),
        Department(
            department_id="D10",
            hospital_id="H5",
            hospital_name="סורוקה",
            department_name="אורתופדיה",
            required_specialty="אורתופדיה",
            capacity=4,
            minimum_gpa=76.0,
            minimum_experience=1.0,
            required_certifications=["BLS"],
            required_skills=["ניתוח זעיר פולשני"],
            region="דרום",
            weights=equal_weights,
        ),
        Department(
            department_id="D11",
            hospital_id="H6",
            hospital_name="בילינסון",
            department_name="נוירולוגיה",
            required_specialty="נוירולוגיה",
            capacity=4,
            minimum_gpa=82.0,
            minimum_experience=1.0,
            required_certifications=["BLS"],
            required_skills=[],
            region="מרכז",
            weights=equal_weights,
        ),
        Department(
            department_id="D12",
            hospital_id="H6",
            hospital_name="בילינסון",
            department_name="אורתופדיה",
            required_specialty="אורתופדיה",
            capacity=4,
            minimum_gpa=78.0,
            minimum_experience=1.0,
            required_certifications=["BLS"],
            required_skills=[],
            region="מרכז",
            weights=equal_weights,
        ),
    ]

    first_names = [
        "דנה",
        "יוסי",
        "מאיה",
        "עומר",
        "נועה",
        "אלי",
        "רותם",
        "טל",
        "שירה",
        "איתי",
        "יעל",
        "נועם",
        "ליאור",
        "מיכל",
        "רועי",
        "אור",
        "שחר",
        "עמית",
        "גילי",
        "תומר",
        "איילת",
        "אופיר",
        "רוני",
        "ניב",
        "הדר",
        "עידן",
        "מעיין",
        "אביב",
        "שקד",
        "בר",
        "ליה",
        "אריאל",
        "מור",
        "יהב",
        "גל",
        "נטע",
        "אדם",
        "נועה",
        "אורי",
        "הילה",
        "דניאל",
        "סיון",
        "אייל",
        "חן",
        "עדי",
        "אלון",
        "שרון",
        "יובל",
        "לירון",
        "עמית",
    ]
    last_names = [
        "כהן",
        "לוי",
        "אברהם",
        "פרץ",
        "שפירא",
        "מזרחי",
        "דיין",
        "גולן",
        "ברק",
        "רוזן",
        "אדרי",
        "מלכה",
        "שליו",
        "בן דוד",
        "ישראלי",
        "אלון",
        "מור",
        "סגל",
        "שלום",
        "גבאי",
        "כץ",
        "הררי",
        "אביטל",
        "דקל",
        "עמר",
        "שרעבי",
        "אזולאי",
        "חזן",
        "ביטון",
        "שמש",
        "וייס",
        "פרידמן",
        "גרין",
        "אמסלם",
        "קורן",
        "נחום",
        "סויסה",
        "דהן",
        "צברי",
        "קפלן",
        "ארז",
        "שטרן",
        "זמיר",
        "לביא",
        "צדוק",
        "שרון",
        "דרור",
        "בן חיים",
        "רפאלי",
        "פלג",
    ]

    specialty_plan = (
        ["קרדיולוגיה"] * 9
        + ["רפואה פנימית"] * 9
        + ["רפואת ילדים"] * 8
        + ["רפואת חירום"] * 8
        + ["נוירולוגיה"] * 8
        + ["אורתופדיה"] * 8
    )

    profile_by_specialty = {
        "קרדיולוגיה": (["BLS", "ACLS"], ["אולטרסאונד", "מחקר קליני"]),
        "רפואה פנימית": (["BLS"], ["מחקר קליני", "ניהול צוות"]),
        "רפואת ילדים": (["PALS", "BLS"], ["הוראה קלינית", "ניהול צוות"]),
        "רפואת חירום": (["ACLS", "BLS"], ["טיפול נמרץ", "ניהול צוות"]),
        "נוירולוגיה": (["BLS"], ["מחקר קליני", "אנגלית רפואית"]),
        "אורתופדיה": (["BLS", "ATLS"], ["ניתוח זעיר פולשני", "ניהול צוות"]),
    }
    region_cycle = ["ירושלים", "תל אביב", "מרכז", "חיפה", "דרום", "צפון"]

    interns = []
    for idx, specialty in enumerate(specialty_plan, start=1):
        certifications, skills = profile_by_specialty[specialty]

        gpa = float(76 + ((idx * 7) % 20))
        experience = float(0.5 + ((idx * 3) % 8) * 0.5)
        interview = float(68 + ((idx * 11) % 29))
        region = region_cycle[(idx - 1) % len(region_cycle)]

        candidate_certs = list(certifications)
        candidate_skills = list(skills)
        if idx % 4 == 0 and "קורס החייאה מתקדם" not in candidate_certs:
            candidate_certs.append("קורס החייאה מתקדם")
        if idx % 5 == 0 and "אנגלית רפואית" not in candidate_skills:
            candidate_skills.append("אנגלית רפואית")

        interns.append(
            Intern(
                f"I{idx:02d}",
                f"{first_names[idx - 1]} {last_names[idx - 1]}",
                specialty,
                gpa,
                experience,
                candidate_certs,
                candidate_skills,
                region,
                interview,
            )
        )

    if st.session_state.get("db_connected"):
        save_bulk_data(interns, departments)

    st.session_state.departments = departments
    st.session_state.interns = interns
    st.session_state.matching_bundle = None
    st.session_state.runtime_history = []


def clear_all_data() -> None:
    if st.session_state.get("db_connected"):
        clear_database()
    st.session_state.interns = []
    st.session_state.departments = []
    st.session_state.matching_bundle = None
    st.session_state.runtime_history = []
    st.session_state.benchmark_results = None


def init_state() -> None:
    st.session_state.setdefault("interns", [])
    st.session_state.setdefault("departments", [])
    st.session_state.setdefault("matching_bundle", None)
    st.session_state.setdefault("role", None)
    st.session_state.setdefault("runtime_history", [])
    st.session_state.setdefault("benchmark_results", None)
    st.session_state.setdefault("db_connected", False)
    st.session_state.setdefault("db_error", None)

    if "db_initialized" not in st.session_state:
        sync_from_db()
        st.session_state.db_initialized = True
