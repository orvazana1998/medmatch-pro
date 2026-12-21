from __future__ import annotations

import streamlit as st

from services.db import (
    DB_ERRORS,
    fetch_departments,
    fetch_interns,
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
