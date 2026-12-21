from __future__ import annotations

import base64
import html
import math
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from algorithm.eligibility import check_eligibility
from algorithm.scoring import calculate_compatibility_score
from models.entities import Department, Intern
from services.db import (
    clear_database,
    fetch_departments,
    fetch_hospitals,
    fetch_interns,
    fetch_matching_runs,
    fetch_run_assignments,
    save_bulk_data,
    save_department,
    save_intern,
    save_matching_run,
    delete_department,
    delete_intern,
    update_department,
    update_intern,
)
from services.matching_service import run_matching
from utils.converters import parse_list
from utils.validation import validate_department, validate_intern

st.set_page_config(page_title="MedMatch Pro", page_icon="🏥", layout="wide")

PRIMARY_BLUE = "#1565C0"
DARK_BLUE = "#0D47A1"
SKY_BLUE = "#0284C7"
SOFT_BLUE = "#DBEAFE"
SUCCESS_GREEN = "#059669"
DANGER_RED = "#DC2626"
WARNING_AMBER = "#D97706"
SLATE_TEXT = "#0F172A"
SLATE_MUTED = "#64748B"
BORDER_COLOR = "#E2E8F0"
LIGHT_BLUE = "#7DD3FC"

# Unified chart palette (navy → sky), used by every Plotly figure.
CHART_PALETTE = ["#0D47A1", "#1565C0", "#0284C7", "#38BDF8", "#7DD3FC"]

LOGO_PATH = Path(__file__).parent / "assets" / "logo.png"

# Cell values that are rendered as colored status pills inside tables.
STATUS_BADGES = {
    "PASS": "pass",
    "FAIL": "fail",
    "Matched": "info",
}

COMPONENT_LABELS = {
    "gpa": "ממוצע ציונים (GPA)",
    "experience": "שנות ניסיון",
    "certifications": "הסמכות",
    "skills": "מיומנויות",
    "interview": "ציון ראיון",
}

KNOWN_SPECIALTIES = [
    "קרדיולוגיה",
    "כירורגיה כללית",
    "רפואת ילדים",
    "רפואה פנימית",
    "אורתופדיה",
    "נוירולוגיה",
    "גינקולוגיה ומיילדות",
    "רפואת חירום",
    "הרדמה",
    "פסיכיאטריה",
    "רדיולוגיה",
    "אונקולוגיה",
]

KNOWN_CERTIFICATIONS = [
    "BLS",
    "ACLS",
    "PALS",
    "ATLS",
    "רישיון רפואה עצמאי",
    "הסמכת התמחות ראשונה",
    "קורס החייאה מתקדם",
]

KNOWN_SKILLS = [
    "אולטרסאונד",
    "אנדוסקופיה",
    "ניתוח זעיר פולשני",
    "ניהול צוות",
    "מחקר קליני",
    "הוראה קלינית",
    "טיפול נמרץ",
    "אנגלית רפואית",
]

KNOWN_REGIONS = [
    "צפון",
    "חיפה",
    "מרכז",
    "תל אביב",
    "ירושלים",
    "דרום",
]

KNOWN_HOSPITALS = [
    "הדסה עין כרם",
    "איכילוב",
    "שערי צדק",
    "רמב״ם",
    "סורוקה",
    "בילינסון",
]


def inject_rtl_style() -> None:
    """Force right-to-left layout and apply a modern medical-SaaS visual theme."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Rubik:wght@300;400;500;600;700&display=swap');

        :root {
            --mm-bg: #F8FAFC;
            --mm-card: #FFFFFF;
            --mm-border: #E2E8F0;
            --mm-navy: #0D47A1;
            --mm-blue: #1565C0;
            --mm-sky: #0284C7;
            --mm-soft: #EFF6FF;
            --mm-text: #0F172A;
            --mm-muted: #64748B;
            --mm-radius: 14px;
            --mm-shadow: 0 1px 2px rgba(15, 23, 42, 0.04), 0 4px 16px rgba(15, 23, 42, 0.05);
            --mm-shadow-hover: 0 4px 10px rgba(15, 23, 42, 0.06), 0 12px 28px rgba(13, 71, 161, 0.10);
        }

        /* ---------- Base layout & RTL ---------- */
        html, body, [class*="css"], .stApp {
            direction: rtl;
            font-family: 'Rubik', sans-serif;
        }
        /* keep Streamlit's icon font intact */
        [data-testid="stIconMaterial"], .material-symbols-rounded {
            font-family: 'Material Symbols Rounded' !important;
        }
        .stApp {
            background: var(--mm-bg);
            color: var(--mm-text);
        }
        [data-testid="stHeader"] {
            background: transparent;
        }
        .block-container {
            padding-top: 2rem;
            padding-bottom: 4rem;
            max-width: 1320px;
        }
        footer { visibility: hidden; }

        .stMarkdown, .stText, .stTextInput, .stNumberInput, .stSelectbox,
        .stMultiSelect, .stDataFrame, .stTable, .stButton, .stTabs,
        .stAlert, .stMetric, h1, h2, h3, h4, h5, h6, p, label, span {
            text-align: right;
        }
        .stTextInput > div > div > input,
        .stNumberInput > div > div > input {
            direction: rtl;
            text-align: right;
        }
        section[data-testid="stSidebar"] {
            direction: rtl;
            text-align: right;
        }

        /* ---------- Typography ---------- */
        h1 { color: var(--mm-navy); font-weight: 700; letter-spacing: -0.01em; }
        h2, h3 { color: var(--mm-navy); font-weight: 600; letter-spacing: -0.005em; }
        h4, h5 { color: #1E293B; font-weight: 600; }
        [data-testid="stCaptionContainer"], .stCaption { color: var(--mm-muted); }
        hr { border-color: var(--mm-border) !important; margin: 1.6rem 0 !important; }

        /* ---------- Buttons ---------- */
        .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
            font-family: 'Rubik', sans-serif;
            font-weight: 500;
            border-radius: 10px;
            padding: 0.55rem 1.15rem;
            transition: all 0.18s ease;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
        }
        /* secondary (default) buttons — refined outline */
        .stButton > button, .stDownloadButton > button {
            background: #FFFFFF;
            color: var(--mm-blue);
            border: 1px solid #BFDBFE;
        }
        .stButton > button:hover, .stDownloadButton > button:hover {
            background: var(--mm-soft);
            color: var(--mm-navy);
            border-color: var(--mm-blue);
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(21, 101, 192, 0.14);
        }
        .stButton > button:focus:not(:active) {
            color: var(--mm-navy);
            border-color: var(--mm-blue);
        }
        /* primary buttons — bold gradient */
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button,
        [data-testid="baseButton-primary"],
        [data-testid="stBaseButton-primary"],
        [data-testid="baseButton-primaryFormSubmit"],
        [data-testid="stBaseButton-primaryFormSubmit"],
        [data-testid="baseButton-secondaryFormSubmit"],
        [data-testid="stBaseButton-secondaryFormSubmit"] {
            background: linear-gradient(135deg, #1565C0 0%, #0D47A1 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            box-shadow: 0 4px 12px rgba(13, 71, 161, 0.22);
        }
        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button:hover,
        [data-testid="baseButton-primary"]:hover,
        [data-testid="stBaseButton-primary"]:hover {
            background: linear-gradient(135deg, #1976D2 0%, #0D47A1 100%) !important;
            color: #FFFFFF !important;
            transform: translateY(-1px);
            box-shadow: 0 8px 20px rgba(13, 71, 161, 0.28);
        }

        /* ---------- Forms & inputs ---------- */
        [data-testid="stForm"] {
            background: var(--mm-card);
            border: 1px solid var(--mm-border);
            border-radius: var(--mm-radius);
            box-shadow: var(--mm-shadow);
            padding: 1.6rem 1.8rem 1.2rem 1.8rem;
        }
        [data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {
            border-radius: 10px !important;
            border-color: #CBD5E1 !important;
            background-color: #FFFFFF !important;
            transition: border-color 0.15s ease, box-shadow 0.15s ease;
        }
        [data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within {
            border-color: var(--mm-sky) !important;
            box-shadow: 0 0 0 3px rgba(2, 132, 199, 0.14) !important;
        }
        [data-baseweb="input"] input { background-color: #FFFFFF !important; }
        .stTextInput label, .stNumberInput label, .stSelectbox label, .stMultiSelect label {
            color: #334155 !important;
            font-weight: 500;
        }
        [data-baseweb="tag"] {
            background-color: #DBEAFE !important;
            color: var(--mm-navy) !important;
            border-radius: 999px !important;
        }
        [data-baseweb="tag"] span { color: var(--mm-navy) !important; }
        [data-testid="stMultiSelectTagsContainer"] [data-tag] {
            background-color: #DBEAFE !important;
            color: var(--mm-navy) !important;
            border: 1px solid #BFDBFE !important;
            border-radius: 999px !important;
        }
        [data-testid="stMultiSelectTagsContainer"] [data-tag] span,
        [data-testid="stMultiSelectTagsContainer"] [data-tag] button { color: var(--mm-navy) !important; }

        /* ---------- Tabs (pill style) ---------- */
        .stTabs [data-baseweb="tab-list"], .stTabs [role="tablist"] {
            direction: rtl;
            gap: 6px;
            background: var(--mm-card);
            border: 1px solid var(--mm-border);
            border-radius: 999px;
            padding: 6px;
            box-shadow: var(--mm-shadow);
            flex-wrap: wrap;
            margin-bottom: 1.2rem;
        }
        .stTabs [data-baseweb="tab"], .stTabs [role="tab"] {
            height: auto !important;
            padding: 8px 18px !important;
            margin: 0 !important;
            cursor: pointer;
            border-radius: 999px;
            color: #475569;
            font-weight: 500;
            background: transparent;
            transition: all 0.18s ease;
        }
        .stTabs [data-baseweb="tab"] p, .stTabs [role="tab"] p { font-size: 0.95rem; margin: 0; }
        .stTabs [data-baseweb="tab"]:hover, .stTabs [role="tab"]:hover {
            background: var(--mm-soft);
            color: var(--mm-blue);
        }
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, #1565C0 0%, #0D47A1 100%) !important;
            color: #FFFFFF !important;
            box-shadow: 0 4px 12px rgba(13, 71, 161, 0.25);
        }
        .stTabs [aria-selected="true"] p { color: #FFFFFF !important; }
        .stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"],
        .stTabs .react-aria-SelectionIndicator, .stTabs [role="tablist"]::after {
            display: none !important;
        }

        /* ---------- KPI metric cards ---------- */
        [data-testid="stMetric"] {
            background: var(--mm-card);
            border: 1px solid var(--mm-border);
            --mm-accent: var(--mm-sky);
            border-radius: var(--mm-radius);
            box-shadow: inset -4px 0 0 var(--mm-accent), var(--mm-shadow);
            padding: 16px 20px;
            transition: box-shadow 0.2s ease, transform 0.2s ease;
        }
        [data-testid="stMetric"]:hover {
            box-shadow: inset -4px 0 0 var(--mm-accent), var(--mm-shadow-hover);
            transform: translateY(-2px);
        }
        [data-testid="stMetricLabel"], [data-testid="stMetricValue"] {
            text-align: right;
        }
        [data-testid="stMetricLabel"] p {
            color: var(--mm-muted) !important;
            font-size: 0.82rem !important;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.03em;
        }
        [data-testid="stMetricValue"] {
            color: var(--mm-navy);
            font-weight: 700;
            font-size: 1.75rem;
        }
        [data-testid="column"]:nth-child(2) [data-testid="stMetric"],
        [data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"] { --mm-accent: var(--mm-blue); }
        [data-testid="column"]:nth-child(3) [data-testid="stMetric"],
        [data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"] { --mm-accent: var(--mm-navy); }
        [data-testid="column"]:nth-child(4) [data-testid="stMetric"],
        [data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] { --mm-accent: #059669; }

        /* ---------- Alerts ---------- */
        .stAlert, [data-testid="stAlert"] {
            border-radius: 12px;
        }
        [data-testid="stAlert"] > div {
            border-radius: 12px;
            border: 1px solid var(--mm-border);
        }

        /* ---------- Plotly chart cards ---------- */
        [data-testid="stPlotlyChart"] {
            background: var(--mm-card);
            border: 1px solid var(--mm-border);
            border-radius: var(--mm-radius);
            box-shadow: var(--mm-shadow);
            padding: 10px 8px 4px 8px;
            overflow: hidden;
        }

        /* ---------- App header ---------- */
        .mm-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 20px;
            background: var(--mm-card);
            border: 1px solid var(--mm-border);
            border-radius: 18px;
            box-shadow: var(--mm-shadow);
            padding: 16px 26px;
            margin-bottom: 1.2rem;
            position: relative;
            overflow: hidden;
        }
        .mm-header::before {
            content: "";
            position: absolute;
            inset: 0 0 auto 0;
            height: 4px;
            background: linear-gradient(90deg, #0284C7 0%, #1565C0 50%, #0D47A1 100%);
        }
        .mm-header .mm-brand { display: flex; align-items: center; gap: 16px; }
        .mm-header img { height: 58px; width: auto; display: block; }
        .mm-header .mm-titles { display: flex; flex-direction: column; gap: 2px; }
        .mm-header .mm-portal {
            font-size: 1.35rem; font-weight: 700; color: var(--mm-navy); margin: 0; line-height: 1.2;
        }
        .mm-header .mm-sub {
            font-size: 0.9rem; color: var(--mm-muted); margin: 0;
        }
        .mm-chip {
            display: inline-flex; align-items: center; gap: 6px;
            background: var(--mm-soft); color: var(--mm-blue);
            border: 1px solid #BFDBFE; border-radius: 999px;
            padding: 5px 12px; font-size: 0.8rem; font-weight: 600; white-space: nowrap;
        }
        .mm-fallback-logo {
            display: flex; align-items: center; gap: 10px; direction: ltr;
        }
        .mm-fallback-logo .mm-mark {
            width: 46px; height: 46px; border-radius: 12px;
            background: linear-gradient(135deg, #1565C0 0%, #0D47A1 100%);
            color: #fff; display: flex; align-items: center; justify-content: center;
            font-size: 28px; font-weight: 700; box-shadow: 0 4px 12px rgba(13,71,161,0.25);
        }
        .mm-fallback-logo .mm-word {
            font-size: 1.5rem; font-weight: 700; color: var(--mm-navy); letter-spacing: -0.01em;
        }

        /* ---------- Home hero ---------- */
        .mm-hero {
            text-align: center;
            background: radial-gradient(1200px 300px at 50% -40%, #DBEAFE 0%, rgba(219,234,254,0) 70%), var(--mm-card);
            border: 1px solid var(--mm-border);
            border-radius: 22px;
            box-shadow: var(--mm-shadow);
            padding: 34px 30px 26px 30px;
            margin-bottom: 1.4rem;
        }
        .mm-hero img { max-width: 260px; width: 60%; height: auto; margin: 0 auto 10px auto; display: block; }
        .mm-hero .mm-fallback-logo { justify-content: center; margin-bottom: 12px; }
        .mm-hero h3 {
            text-align: center !important; color: #1E293B; font-weight: 500;
            font-size: 1.15rem; margin: 6px 0 14px 0; direction: ltr; unicode-bidi: isolate;
        }
        .mm-hero p.mm-lead {
            text-align: center !important; color: var(--mm-muted); max-width: 720px;
            margin: 0 auto 14px auto; font-size: 1rem; line-height: 1.7;
        }
        .mm-hero .mm-status { text-align: center; }
        .mm-hero .mm-status .badge { margin: 4px 0 0 0; }
        .mm-flow {
            display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; margin: 6px 0 16px 0;
        }
        .mm-flow span {
            background: #F1F5F9; color: #334155; border-radius: 999px;
            padding: 4px 12px; font-size: 0.8rem; font-weight: 500;
        }
        .mm-flow span.arrow { background: transparent; color: #94A3B8; padding: 4px 0; }

        .mm-role-card {
            background: var(--mm-card);
            border: 1px solid var(--mm-border);
            border-radius: 18px;
            box-shadow: var(--mm-shadow);
            padding: 26px 26px 18px 26px;
            min-height: 230px;
            transition: all 0.22s ease;
            position: relative;
            overflow: hidden;
        }
        .mm-role-card:hover {
            box-shadow: var(--mm-shadow-hover);
            transform: translateY(-3px);
            border-color: #BFDBFE;
        }
        .mm-role-card .mm-icon {
            width: 56px; height: 56px; border-radius: 16px;
            display: flex; align-items: center; justify-content: center;
            font-size: 28px; margin-bottom: 14px;
        }
        .mm-role-card.intern .mm-icon { background: #E0F2FE; }
        .mm-role-card.hospital .mm-icon { background: #DBEAFE; }
        .mm-role-card h4 { margin: 0 0 6px 0; color: var(--mm-navy); font-size: 1.25rem; font-weight: 700; }
        .mm-role-card p { color: var(--mm-muted); margin: 0 0 12px 0; line-height: 1.65; font-size: 0.95rem; }
        .mm-role-card ul { margin: 0; padding: 0 18px 0 0; color: #334155; font-size: 0.9rem; line-height: 1.9; }
        .mm-role-card::after {
            content: ""; position: absolute; top: 0; right: 0; width: 5px; height: 100%;
        }
        .mm-role-card.intern::after { background: linear-gradient(180deg, #0284C7, #38BDF8); }
        .mm-role-card.hospital::after { background: linear-gradient(180deg, #0D47A1, #1565C0); }

        /* ---------- Status badges ---------- */
        .badge {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 6px 14px;
            border-radius: 999px;
            font-weight: 600;
            font-size: 0.88rem;
            margin: 4px 0 12px 0;
        }
        .badge::before {
            content: ""; width: 8px; height: 8px; border-radius: 50%; display: inline-block;
        }
        .badge.ok {
            background-color: #ECFDF5;
            color: #047857;
            border: 1px solid #A7F3D0;
        }
        .badge.ok::before { background: #10B981; box-shadow: 0 0 0 3px rgba(16,185,129,0.18); }
        .badge.warn {
            background-color: #FEF2F2;
            color: #B91C1C;
            border: 1px solid #FECACA;
        }
        .badge.warn::before { background: #EF4444; box-shadow: 0 0 0 3px rgba(239,68,68,0.18); }

        /* ---------- Custom HTML tables ---------- */
        .medmatch-table-wrap {
            direction: rtl;
            overflow: auto;
            max-height: 520px;
            background: var(--mm-card);
            border-radius: var(--mm-radius);
            border: 1px solid var(--mm-border);
            box-shadow: var(--mm-shadow);
            margin-bottom: 1rem;
        }
        table.medmatch-table {
            direction: rtl;
            text-align: right;
            border-collapse: separate;
            border-spacing: 0;
            width: 100%;
            font-family: 'Rubik', sans-serif;
            font-size: 0.9rem;
            color: #1E293B;
        }
        table.medmatch-table thead th {
            position: sticky;
            top: 0;
            z-index: 2;
            background: #F1F5F9;
            color: #334155;
            font-weight: 600;
            font-size: 0.8rem;
            letter-spacing: 0.02em;
            padding: 12px 16px;
            text-align: right;
            white-space: nowrap;
            border-bottom: 1px solid var(--mm-border);
        }
        table.medmatch-table thead th:first-child { box-shadow: inset -3px 0 0 #1565C0; }
        table.medmatch-table td {
            padding: 11px 16px;
            text-align: right;
            border-bottom: 1px solid #F1F5F9;
            white-space: nowrap;
            transition: background-color 0.12s ease;
        }
        table.medmatch-table tbody tr:last-child td { border-bottom: none; }
        table.medmatch-table tbody tr:nth-child(even) td { background-color: #FBFDFF; }
        table.medmatch-table tbody tr:hover td { background-color: #EFF6FF; }
        .mm-pill {
            display: inline-block;
            padding: 3px 12px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            letter-spacing: 0.02em;
        }
        .mm-pill.pass { background: #ECFDF5; color: #047857; border: 1px solid #A7F3D0; }
        .mm-pill.fail { background: #FEF2F2; color: #B91C1C; border: 1px solid #FECACA; }

        /* ---------- Section titles ---------- */
        .mm-section {
            display: flex; align-items: center; gap: 10px; margin: 0.4rem 0 0.7rem 0;
        }
        .mm-section .mm-bar {
            width: 4px; height: 22px; border-radius: 4px;
            background: linear-gradient(180deg, #0284C7, #0D47A1);
        }
        .mm-section h4 { margin: 0; padding: 0; color: #1E293B; font-size: 1.05rem; font-weight: 600; }

        /* =====================================================
           Executive layer — cards, header, sections, empty states
           ===================================================== */
        .block-container { padding-top: 1.4rem; }
        [data-testid="stVerticalBlock"] { gap: 1.1rem; }

        /* White cards (keyed containers) */
        [class*="st-key-mmcard_"] {
            background: var(--mm-card) !important;
            border: 1px solid var(--mm-border) !important;
            border-radius: 14px !important;
            box-shadow: var(--mm-shadow);
            padding: 1.3rem 1.5rem 1.1rem 1.5rem !important;
        }
        /* inside a card, inner widgets drop their own card chrome */
        [class*="st-key-mmcard_"] [data-testid="stForm"] {
            border: none; box-shadow: none; padding: 0.2rem 0 0 0; background: transparent;
        }
        [class*="st-key-mmcard_"] [data-testid="stPlotlyChart"] {
            border: none; box-shadow: none; padding: 0;
        }
        [class*="st-key-mmcard_"] .medmatch-table-wrap { box-shadow: none; }
        [class*="st-key-mmcard_"] [data-testid="stMetric"] { box-shadow: inset -4px 0 0 var(--mm-accent); }

        /* Unified top header */
        .st-key-mmtopheader {
            background: var(--mm-card);
            border: 1px solid var(--mm-border);
            border-radius: 18px;
            box-shadow: var(--mm-shadow);
            padding: 14px 22px 12px 22px !important;
            position: relative;
            overflow: hidden;
            margin-bottom: 0.4rem;
        }
        .st-key-mmtopheader::before {
            content: ""; position: absolute; inset: 0 0 auto 0; height: 4px;
            background: linear-gradient(90deg, #0284C7 0%, #1565C0 50%, #0D47A1 100%);
        }
        .mm-brand { display: flex; align-items: center; gap: 16px; }
        .mm-brand img { height: 54px; width: auto; display: block; }
        .mm-titles { display: flex; flex-direction: column; gap: 1px; }
        .mm-eyebrow {
            font-size: 0.72rem; font-weight: 600; letter-spacing: 0.12em; text-transform: uppercase;
            color: var(--mm-sky); direction: ltr; text-align: right;
        }
        .mm-portal { font-size: 1.35rem; font-weight: 700; color: var(--mm-navy); margin: 0 !important; line-height: 1.25; }
        .mm-sub { font-size: 0.88rem; color: var(--mm-muted); margin: 0 !important; }
        .mm-header-status { text-align: center; }
        .mm-header-status .badge { margin: 0; }

        /* Section titles */
        .mm-section { display: flex; align-items: flex-start; gap: 12px; margin: 0.1rem 0 0.9rem 0; }
        .mm-section-icon {
            flex: 0 0 auto; width: 36px; height: 36px; border-radius: 10px;
            background: linear-gradient(135deg, #EFF6FF 0%, #DBEAFE 100%);
            border: 1px solid #BFDBFE;
            display: flex; align-items: center; justify-content: center; font-size: 17px;
        }
        .mm-section h4 { margin: 0 !important; padding: 0 !important; color: #0F172A; font-size: 1.08rem; font-weight: 600; line-height: 1.5; }
        .mm-section-cap { margin: 2px 0 0 0 !important; color: var(--mm-muted); font-size: 0.86rem; line-height: 1.55; }

        /* Empty states */
        .mm-empty {
            text-align: center; padding: 30px 20px; border: 1.5px dashed #CBD5E1; border-radius: 14px;
            background: linear-gradient(180deg, #FBFDFF 0%, #F8FAFC 100%);
        }
        .mm-empty-icon {
            width: 56px; height: 56px; margin: 0 auto 10px auto; border-radius: 50%;
            background: #EFF6FF; display: flex; align-items: center; justify-content: center; font-size: 26px;
        }
        .mm-empty h5 { text-align: center !important; margin: 0 0 4px 0; color: #1E293B; font-weight: 600; font-size: 1rem; }
        .mm-empty p { text-align: center !important; margin: 0 auto; color: var(--mm-muted); font-size: 0.88rem; max-width: 520px; }

        /* Key-value strip & badge row */
        .mm-kv { display: flex; flex-wrap: wrap; gap: 10px; margin: 0 0 14px 0; }
        .mm-kv span {
            background: #F1F5F9; border: 1px solid var(--mm-border); border-radius: 10px;
            padding: 8px 14px; color: var(--mm-muted); font-size: 0.88rem;
        }
        .mm-kv b { color: var(--mm-navy); font-size: 1.05rem; margin-right: 6px; }
        .mm-badges { display: flex; flex-wrap: wrap; gap: 10px; margin: 4px 0 6px 0; }
        .mm-badges .badge { margin: 0; }

        /* Status pill: Matched in blue */
        .mm-pill.info { background: #EFF6FF; color: #1D4ED8; border: 1px solid #BFDBFE; }

        /* Smooth horizontal scrolling for tables */
        .medmatch-table-wrap { scroll-behavior: smooth; scrollbar-width: thin; scrollbar-color: #CBD5E1 transparent; }
        .medmatch-table-wrap::-webkit-scrollbar { height: 8px; width: 8px; }
        .medmatch-table-wrap::-webkit-scrollbar-thumb { background: #CBD5E1; border-radius: 8px; }

        /* Delete popover trigger — muted danger */
        [data-testid="stPopover"] button {
            color: #B91C1C !important; border-color: #FECACA !important; background: #FFFFFF !important;
        }
        [data-testid="stPopover"] button:hover { background: #FEF2F2 !important; }
        [data-testid="stPopoverBody"] { direction: rtl; text-align: right; border-radius: 14px; }
        [data-testid="stPopoverBody"] button[kind="primary"],
        [data-testid="stPopoverBody"] [data-testid="stBaseButton-primary"] {
            background: linear-gradient(135deg, #DC2626 0%, #B91C1C 100%) !important;
            box-shadow: 0 4px 12px rgba(185, 28, 28, 0.25) !important;
        }

        /* Disabled inputs (immutable IDs) */
        input:disabled { color: #64748B !important; -webkit-text-fill-color: #64748B !important; background: #F1F5F9 !important; }

        .mm-footer { text-align: center !important; color: #94A3B8; font-size: 0.8rem; margin-top: 2rem; letter-spacing: 0.02em; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def style_plotly(fig, height: int = 340):
    """Apply consistent MedMatch visual styling to Plotly figures."""
    fig.update_layout(
        font=dict(family="Rubik, sans-serif", size=13, color="#334155"),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        margin=dict(l=24, r=24, t=24, b=36),
        height=height,
        showlegend=False,
        bargap=0.35,
        barcornerradius=6,
        hoverlabel=dict(
            bgcolor="#0F172A",
            bordercolor="#0F172A",
            font=dict(family="Rubik, sans-serif", size=13, color="#FFFFFF"),
            align="right",
        ),
        colorway=CHART_PALETTE,
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor=BORDER_COLOR,
        tickfont=dict(color=SLATE_MUTED, size=12),
        title_font=dict(color="#475569", size=13),
        zeroline=False,
    )
    fig.update_yaxes(
        gridcolor="#F1F5F9",
        gridwidth=1,
        linecolor="rgba(0,0,0,0)",
        tickfont=dict(color=SLATE_MUTED, size=12),
        title_font=dict(color="#475569", size=13),
        zeroline=False,
    )
    return fig


def _format_cell(value) -> str:
    """Escape a table cell and render known statuses as colored pills."""
    text = "" if value is None else str(value)
    pill = STATUS_BADGES.get(text)
    if pill:
        return f'<span class="mm-pill {pill}">{html.escape(text)}</span>'
    return html.escape(text)


def render_table(df: pd.DataFrame) -> None:
    """Render a DataFrame as a clean, fully right-to-left HTML table."""
    if df.empty:
        st.info("אין נתונים להצגה.")
        return
    display_df = df.copy()
    display_df.columns = [html.escape(str(c)) for c in display_df.columns]
    display_df = display_df.astype(object).where(pd.notna(display_df), "")
    for col in display_df.columns:
        display_df[col] = display_df[col].map(_format_cell)
    html_table = display_df.to_html(index=False, escape=False, border=0, classes="medmatch-table")
    st.markdown(f'<div class="medmatch-table-wrap">{html_table}</div>', unsafe_allow_html=True)


def render_badge(text: str, ok: bool) -> None:
    """Render a small colored pill badge — green when `ok`, red otherwise."""
    css_class = "ok" if ok else "warn"
    st.markdown(f'<span class="badge {css_class}">{html.escape(text)}</span>', unsafe_allow_html=True)


def badge_html(text: str, ok: bool) -> str:
    """Return the HTML of a status badge (for embedding inside custom layouts)."""
    css_class = "ok" if ok else "warn"
    return f'<span class="badge {css_class}">{html.escape(text)}</span>'


@st.cache_data(show_spinner=False)
def _load_logo_b64(path: str) -> str | None:
    try:
        return base64.b64encode(Path(path).read_bytes()).decode("ascii")
    except OSError:
        return None


def logo_html(height: int | None = None) -> str:
    """Return an <img> for assets/logo.png, or a clean text/icon fallback."""
    b64 = _load_logo_b64(str(LOGO_PATH))
    if b64:
        style = f' style="height:{height}px;"' if height else ""
        return f'<img src="data:image/png;base64,{b64}" alt="MedMatch Pro"{style}/>'
    return (
        '<div class="mm-fallback-logo" translate="no">'
        '<div class="mm-mark">+</div><div class="mm-word">MedMatch Pro</div></div>'
    )


def card(name: str, border: bool = True):
    """White card container. Uses a CSS-addressable key where Streamlit supports it."""
    try:
        return st.container(border=border, key=f"mmcard_{name}")
    except TypeError:  # Streamlit < 1.39 has no `key` on containers
        return st.container(border=border)


def render_top_header(portal_title: str, subtitle: str) -> None:
    """Unified top header: logo, system + portal name, TiDB status and back navigation."""
    db_ok = bool(st.session_state.get("db_connected"))
    try:
        header = st.container(key="mmtopheader")
    except TypeError:
        header = st.container(border=True)
    with header:
        c_brand, c_status, c_nav = st.columns([5.2, 2.8, 1.6], vertical_alignment="center")
        with c_brand:
            st.markdown(
                f"""
                <div class="mm-brand">
                    {logo_html(height=54)}
                    <div class="mm-titles">
                        <span class="mm-eyebrow" translate="no">MedMatch Pro</span>
                        <p class="mm-portal">{html.escape(portal_title)}</p>
                        <p class="mm-sub">{html.escape(subtitle)}</p>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with c_status:
            st.markdown(
                '<div class="mm-header-status">'
                + badge_html("TiDB Cloud: מחובר" if db_ok else "TiDB Cloud: מצב זיכרון מקומי", ok=db_ok)
                + "</div>",
                unsafe_allow_html=True,
            )
        with c_nav:
            if st.button("← חזרה למסך הראשי", use_container_width=True):
                go_home()
    if not db_ok and st.session_state.get("db_error"):
        st.caption(f"שגיאת חיבור ל-TiDB: {st.session_state.db_error}")


def section_title(icon: str, text: str, caption: str | None = None) -> None:
    """Section title with a soft icon tile and an optional caption."""
    caption_html = f'<p class="mm-section-cap">{html.escape(caption)}</p>' if caption else ""
    st.markdown(
        f'<div class="mm-section"><span class="mm-section-icon">{icon}</span>'
        f'<div><h4>{html.escape(text)}</h4>{caption_html}</div></div>',
        unsafe_allow_html=True,
    )


def empty_state(icon: str, title: str, hint: str = "") -> None:
    """Friendly empty-state panel used instead of plain info boxes."""
    hint_html = f"<p>{html.escape(hint)}</p>" if hint else ""
    st.markdown(
        f'<div class="mm-empty"><div class="mm-empty-icon">{icon}</div>'
        f"<h5>{html.escape(title)}</h5>{hint_html}</div>",
        unsafe_allow_html=True,
    )


def sync_from_db() -> None:
    """Load interns and departments from TiDB into session state."""
    try:
        st.session_state.departments = fetch_departments()
        st.session_state.interns = fetch_interns()
        st.session_state.db_connected = True
        st.session_state.db_error = None
    except Exception as exc:
        st.session_state.db_connected = False
        st.session_state.db_error = "החיבור נכשל"


def load_sample_data() -> None:
    """Load a larger demo scenario: 50 candidates and 12 departments across 6 hospitals."""
    equal_weights = {
        "gpa": 0.2, "experience": 0.2, "certifications": 0.2,
        "skills": 0.2, "interview": 0.2,
    }

    departments = [
        Department(
            department_id="D1", hospital_id="H1", hospital_name="הדסה עין כרם",
            department_name="קרדיולוגיה", required_specialty="קרדיולוגיה",
            capacity=4, minimum_gpa=80.0, minimum_experience=1.0,
            required_certifications=["BLS", "ACLS"], required_skills=["אולטרסאונד"],
            region="ירושלים", weights=equal_weights,
        ),
        Department(
            department_id="D2", hospital_id="H1", hospital_name="הדסה עין כרם",
            department_name="רפואה פנימית", required_specialty="רפואה פנימית",
            capacity=4, minimum_gpa=76.0, minimum_experience=0.5,
            required_certifications=["BLS"], required_skills=[],
            region="ירושלים", weights=equal_weights,
        ),
        Department(
            department_id="D3", hospital_id="H2", hospital_name="איכילוב",
            department_name="קרדיולוגיה", required_specialty="קרדיולוגיה",
            capacity=4, minimum_gpa=82.0, minimum_experience=1.0,
            required_certifications=["BLS", "ACLS"], required_skills=[],
            region="תל אביב", weights=equal_weights,
        ),
        Department(
            department_id="D4", hospital_id="H2", hospital_name="איכילוב",
            department_name="רפואת חירום", required_specialty="רפואת חירום",
            capacity=4, minimum_gpa=75.0, minimum_experience=0.5,
            required_certifications=["ACLS"], required_skills=[],
            region="תל אביב", weights=equal_weights,
        ),
        Department(
            department_id="D5", hospital_id="H3", hospital_name="שערי צדק",
            department_name="רפואת ילדים", required_specialty="רפואת ילדים",
            capacity=4, minimum_gpa=80.0, minimum_experience=1.0,
            required_certifications=["PALS"], required_skills=["הוראה קלינית"],
            region="ירושלים", weights=equal_weights,
        ),
        Department(
            department_id="D6", hospital_id="H3", hospital_name="שערי צדק",
            department_name="רפואה פנימית", required_specialty="רפואה פנימית",
            capacity=4, minimum_gpa=78.0, minimum_experience=0.5,
            required_certifications=["BLS"], required_skills=["מחקר קליני"],
            region="ירושלים", weights=equal_weights,
        ),
        Department(
            department_id="D7", hospital_id="H4", hospital_name="רמב״ם",
            department_name="רפואת ילדים", required_specialty="רפואת ילדים",
            capacity=4, minimum_gpa=82.0, minimum_experience=1.0,
            required_certifications=["PALS"], required_skills=[],
            region="חיפה", weights=equal_weights,
        ),
        Department(
            department_id="D8", hospital_id="H4", hospital_name="רמב״ם",
            department_name="נוירולוגיה", required_specialty="נוירולוגיה",
            capacity=4, minimum_gpa=80.0, minimum_experience=1.0,
            required_certifications=["BLS"], required_skills=["מחקר קליני"],
            region="חיפה", weights=equal_weights,
        ),
        Department(
            department_id="D9", hospital_id="H5", hospital_name="סורוקה",
            department_name="רפואת חירום", required_specialty="רפואת חירום",
            capacity=4, minimum_gpa=72.0, minimum_experience=0.5,
            required_certifications=["ACLS"], required_skills=[],
            region="דרום", weights=equal_weights,
        ),
        Department(
            department_id="D10", hospital_id="H5", hospital_name="סורוקה",
            department_name="אורתופדיה", required_specialty="אורתופדיה",
            capacity=4, minimum_gpa=76.0, minimum_experience=1.0,
            required_certifications=["BLS"], required_skills=["ניתוח זעיר פולשני"],
            region="דרום", weights=equal_weights,
        ),
        Department(
            department_id="D11", hospital_id="H6", hospital_name="בילינסון",
            department_name="נוירולוגיה", required_specialty="נוירולוגיה",
            capacity=4, minimum_gpa=82.0, minimum_experience=1.0,
            required_certifications=["BLS"], required_skills=[],
            region="מרכז", weights=equal_weights,
        ),
        Department(
            department_id="D12", hospital_id="H6", hospital_name="בילינסון",
            department_name="אורתופדיה", required_specialty="אורתופדיה",
            capacity=4, minimum_gpa=78.0, minimum_experience=1.0,
            required_certifications=["BLS"], required_skills=[],
            region="מרכז", weights=equal_weights,
        ),
    ]

    first_names = [
        "דנה", "יוסי", "מאיה", "עומר", "נועה", "אלי", "רותם", "טל", "שירה", "איתי",
        "יעל", "נועם", "ליאור", "מיכל", "רועי", "אור", "שחר", "עמית", "גילי", "תומר",
        "איילת", "אופיר", "רוני", "ניב", "הדר", "עידן", "מעיין", "אביב", "שקד", "בר",
        "ליה", "אריאל", "מור", "יהב", "גל", "נטע", "אדם", "נועה", "אורי", "הילה",
        "דניאל", "סיון", "אייל", "חן", "עדי", "אלון", "שרון", "יובל", "לירון", "עמית",
    ]
    last_names = [
        "כהן", "לוי", "אברהם", "פרץ", "שפירא", "מזרחי", "דיין", "גולן", "ברק", "רוזן",
        "אדרי", "מלכה", "שליו", "בן דוד", "ישראלי", "אלון", "מור", "סגל", "שלום", "גבאי",
        "כץ", "הררי", "אביטל", "דקל", "עמר", "שרעבי", "אזולאי", "חזן", "ביטון", "שמש",
        "וייס", "פרידמן", "גרין", "אמסלם", "קורן", "נחום", "סויסה", "דהן", "צברי", "קפלן",
        "ארז", "שטרן", "זמיר", "לביא", "צדוק", "שרון", "דרור", "בן חיים", "רפאלי", "פלג",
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


def build_benchmark_dataset(candidate_count: int) -> tuple[list[Intern], list[Department]]:
    """Create deterministic synthetic data for controlled runtime benchmarking."""
    equal_weights = {
        "gpa": 0.2,
        "experience": 0.2,
        "certifications": 0.2,
        "skills": 0.2,
        "interview": 0.2,
    }

    capacity_per_department = max(1, math.ceil(candidate_count / 12))

    department_specs = [
        ("B01", "BH1", "הדסה עין כרם", "קרדיולוגיה", "קרדיולוגיה", 78.0, 0.5, ["BLS", "ACLS"], []),
        ("B02", "BH1", "הדסה עין כרם", "רפואה פנימית", "רפואה פנימית", 75.0, 0.0, ["BLS"], []),
        ("B03", "BH2", "איכילוב", "קרדיולוגיה", "קרדיולוגיה", 80.0, 1.0, ["BLS", "ACLS"], []),
        ("B04", "BH2", "איכילוב", "רפואת חירום", "רפואת חירום", 74.0, 0.5, ["ACLS"], []),
        ("B05", "BH3", "שערי צדק", "רפואת ילדים", "רפואת ילדים", 78.0, 0.5, ["PALS"], []),
        ("B06", "BH3", "שערי צדק", "רפואה פנימית", "רפואה פנימית", 77.0, 0.5, ["BLS"], []),
        ("B07", "BH4", "רמב״ם", "רפואת ילדים", "רפואת ילדים", 80.0, 1.0, ["PALS"], []),
        ("B08", "BH4", "רמב״ם", "נוירולוגיה", "נוירולוגיה", 78.0, 0.5, ["BLS"], []),
        ("B09", "BH5", "סורוקה", "רפואת חירום", "רפואת חירום", 72.0, 0.0, ["ACLS"], []),
        ("B10", "BH5", "סורוקה", "אורתופדיה", "אורתופדיה", 76.0, 0.5, ["BLS"], []),
        ("B11", "BH6", "בילינסון", "נוירולוגיה", "נוירולוגיה", 80.0, 1.0, ["BLS"], []),
        ("B12", "BH6", "בילינסון", "אורתופדיה", "אורתופדיה", 78.0, 1.0, ["BLS"], []),
    ]

    regions_by_hospital = {
        "BH1": "ירושלים",
        "BH2": "תל אביב",
        "BH3": "ירושלים",
        "BH4": "חיפה",
        "BH5": "דרום",
        "BH6": "מרכז",
    }

    departments = [
        Department(
            department_id=dept_id,
            hospital_id=hospital_id,
            hospital_name=hospital_name,
            department_name=department_name,
            required_specialty=specialty,
            capacity=capacity_per_department,
            minimum_gpa=min_gpa,
            minimum_experience=min_exp,
            required_certifications=req_certs,
            required_skills=req_skills,
            region=regions_by_hospital[hospital_id],
            weights=equal_weights,
        )
        for (
            dept_id,
            hospital_id,
            hospital_name,
            department_name,
            specialty,
            min_gpa,
            min_exp,
            req_certs,
            req_skills,
        ) in department_specs
    ]

    specialties = [
        "קרדיולוגיה",
        "רפואה פנימית",
        "רפואת ילדים",
        "רפואת חירום",
        "נוירולוגיה",
        "אורתופדיה",
    ]
    profiles = {
        "קרדיולוגיה": (["BLS", "ACLS"], ["אולטרסאונד", "מחקר קליני"]),
        "רפואה פנימית": (["BLS"], ["מחקר קליני", "ניהול צוות"]),
        "רפואת ילדים": (["PALS", "BLS"], ["הוראה קלינית", "ניהול צוות"]),
        "רפואת חירום": (["ACLS", "BLS"], ["טיפול נמרץ", "ניהול צוות"]),
        "נוירולוגיה": (["BLS"], ["מחקר קליני", "אנגלית רפואית"]),
        "אורתופדיה": (["BLS", "ATLS"], ["ניתוח זעיר פולשני", "ניהול צוות"]),
    }
    regions = ["ירושלים", "תל אביב", "מרכז", "חיפה", "דרום", "צפון"]

    interns = []
    for idx in range(1, candidate_count + 1):
        specialty = specialties[(idx - 1) % len(specialties)]
        certifications, skills = profiles[specialty]

        gpa = float(76 + ((idx * 7) % 20))
        experience = float(0.5 + ((idx * 3) % 8) * 0.5)
        interview = float(68 + ((idx * 11) % 29))
        region = regions[(idx - 1) % len(regions)]

        interns.append(
            Intern(
                f"BI{idx:04d}",
                f"Benchmark Candidate {idx:04d}",
                specialty,
                gpa,
                experience,
                list(certifications),
                list(skills),
                region,
                interview,
            )
        )

    return interns, departments


def run_full_benchmark() -> pd.DataFrame:
    """Run 5 repetitions for each required input size and summarize runtime."""
    sizes = [10, 50, 100, 250, 500, 1000]
    repetitions = 5
    rows = []

    for size in sizes:
        runtimes = []
        proposals = []
        matched = []

        benchmark_interns, benchmark_departments = build_benchmark_dataset(size)

        for _ in range(repetitions):
            bundle = run_matching(benchmark_interns, benchmark_departments)
            runtimes.append(float(bundle.metrics["runtime_seconds"]))
            proposals.append(int(bundle.metrics["proposals"]))
            matched.append(int(bundle.metrics["matched_candidates"]))

        rows.append({
            "Number of Candidates": size,
            "Runs": repetitions,
            "Average Runtime (seconds)": sum(runtimes) / len(runtimes),
            "Min Runtime (seconds)": min(runtimes),
            "Max Runtime (seconds)": max(runtimes),
            "Average Proposals": sum(proposals) / len(proposals),
            "Average Matched": sum(matched) / len(matched),
        })

    return pd.DataFrame(rows)


def build_solution_quality_table(bundle) -> pd.DataFrame:
    """Verify key invariants of the final Gale–Shapley result."""
    intern_map = {i.intern_id: i for i in st.session_state.interns}
    dept_map = {d.department_id: d for d in st.session_state.departments}
    matches = bundle.result.matches

    unique_candidate_ids = len(matches) == len(set(matches.keys()))

    assigned_counts = {}
    eligible_count = 0
    for intern_id, dept_id in matches.items():
        assigned_counts[dept_id] = assigned_counts.get(dept_id, 0) + 1
        intern = intern_map.get(intern_id)
        department = dept_map.get(dept_id)
        if intern is not None and department is not None and check_eligibility(intern, department).eligible:
            eligible_count += 1

    capacity_ok = all(
        assigned_counts.get(dept_id, 0) <= department.capacity
        for dept_id, department in dept_map.items()
    )
    all_matches_eligible = eligible_count == len(matches)
    stable = len(bundle.blocking_pairs) == 0

    eligible_pct = 100.0 if not matches else 100.0 * eligible_count / len(matches)

    return pd.DataFrame([
        {
            "בדיקה": "כל מתמחה משובץ לכל היותר פעם אחת",
            "תוצאה": "PASS" if unique_candidate_ids else "FAIL",
            "ערך": "0 כפילויות" if unique_candidate_ids else "נמצאה כפילות",
        },
        {
            "בדיקה": "אין חריגה מקיבולת המחלקות",
            "תוצאה": "PASS" if capacity_ok else "FAIL",
            "ערך": "0 חריגות" if capacity_ok else "נמצאה חריגה",
        },
        {
            "בדיקה": "כל השיבוצים עומדים בתנאי הסף",
            "תוצאה": "PASS" if all_matches_eligible else "FAIL",
            "ערך": f"{eligible_pct:.1f}% שיבוצים תקינים",
        },
        {
            "בדיקה": "Stable Matching",
            "תוצאה": "PASS" if stable else "FAIL",
            "ערך": f"{len(bundle.blocking_pairs)} Blocking Pairs",
        },
    ])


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


def go_home() -> None:
    st.session_state.role = None
    st.rerun()


def select_or_manual_single(label: str, options: list[str], key: str) -> str:
    """Render a select box + manual text input pair and return a single value."""
    choice = st.selectbox(f"{label} — בחירה מרשימה", [""] + options, key=f"{key}_choice")
    manual = st.text_input(f"{label} — או הזנה ידנית", key=f"{key}_manual")
    return manual.strip() if manual.strip() else choice


def select_or_manual_multi(label: str, options: list[str], key: str) -> list[str]:
    """Render a multiselect + manual text input pair and return a merged list."""
    chosen = st.multiselect(f"{label} — בחירה מרשימה", options, key=f"{key}_choice")
    manual = st.text_input(f"{label} — הוספה ידנית (מופרדת בפסיקים)", key=f"{key}_manual")
    combined = list(dict.fromkeys([*chosen, *parse_list(manual)]))
    return combined


def render_db_status() -> None:
    if st.session_state.get("db_connected"):
        render_badge("TiDB Cloud: מחובר (הנתונים נשמרים לצמיתות)", ok=True)
    else:
        render_badge("TiDB Cloud: לא מחובר (מצב זיכרון מקומי)", ok=False)
        if st.session_state.get("db_error"):
            st.caption(f"שגיאת חיבור: {st.session_state.db_error}")


# ---------------------------------------------------------------------------
# Record management (edit / delete) — keeps TiDB and session_state in sync
# ---------------------------------------------------------------------------

def _set_flash(message: str, kind: str = "success") -> None:
    st.session_state["mm_flash"] = (kind, message)


def render_flash() -> None:
    """Show (once) the result message of the last edit/delete action."""
    flash = st.session_state.pop("mm_flash", None)
    if flash:
        kind, message = flash
        (st.success if kind == "success" else st.error)(message)


def _options_with(current: list[str] | str, known: list[str]) -> list[str]:
    """Known options plus any current custom values, de-duplicated, order kept."""
    values = [current] if isinstance(current, str) else list(current)
    return list(dict.fromkeys([*known, *[v for v in values if v]]))


def _persist_intern_update(updated: Intern) -> None:
    if st.session_state.get("db_connected"):
        try:
            update_intern(updated)
        except Exception as exc:
            st.error(f"שמירת העדכון ב-TiDB נכשלה.")
            return
    st.session_state.interns = [
        updated if i.intern_id == updated.intern_id else i for i in st.session_state.interns
    ]
    st.session_state.matching_bundle = None
    _set_flash(f"פרטי המועמד {updated.intern_id} עודכנו. יש להריץ שיבוץ מחדש כדי לראות תוצאות עדכניות.")
    st.rerun()


def _persist_intern_delete(intern_id: str) -> None:
    if st.session_state.get("db_connected"):
        try:
            delete_intern(intern_id)
        except Exception as exc:
            st.error(f"המחיקה מ-TiDB נכשלה.")
            return
    st.session_state.interns = [i for i in st.session_state.interns if i.intern_id != intern_id]
    st.session_state.matching_bundle = None
    _set_flash(f"המועמד {intern_id} נמחק מהמערכת.")
    st.rerun()


def _persist_department_update(updated: Department) -> None:
    if st.session_state.get("db_connected"):
        try:
            update_department(updated)
        except Exception as exc:
            st.error(f"שמירת העדכון ב-TiDB נכשלה.")
            return
    st.session_state.departments = [
        updated if d.department_id == updated.department_id else d for d in st.session_state.departments
    ]
    st.session_state.matching_bundle = None
    _set_flash(f"המחלקה {updated.department_id} עודכנה. יש להריץ שיבוץ מחדש כדי לראות תוצאות עדכניות.")
    st.rerun()


def _persist_department_delete(department_id: str) -> None:
    if st.session_state.get("db_connected"):
        try:
            delete_department(department_id)
        except Exception as exc:
            st.error(f"המחיקה מ-TiDB נכשלה.")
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
        section_title("✏️", "עריכה ומחיקה של מועמדים", "בחרו מועמד כדי לעדכן את הפרופיל המקצועי שלו או למחוק אותו.")
        interns = st.session_state.interns
        if not interns:
            empty_state("🗂️", "אין מועמדים לעריכה", "לאחר הגשת מועמדות היא תופיע כאן לעריכה ולמחיקה.")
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
                st.text_input("InternID (לא ניתן לשינוי)", value=intern.intern_id, disabled=True, key=f"{k}_id")
                full_name = st.text_input("שם מלא", value=intern.full_name, key=f"{k}_name")
                spec_options = _options_with(intern.specialty, KNOWN_SPECIALTIES)
                specialty = st.selectbox(
                    "תחום התמחות", spec_options,
                    index=spec_options.index(intern.specialty) if intern.specialty in spec_options else 0,
                    key=f"{k}_specialty",
                )
                gpa = st.number_input(
                    "GPA (טווח 0-100)", min_value=0.0, max_value=100.0,
                    value=float(min(max(intern.gpa, 0.0), 100.0)), key=f"{k}_gpa",
                )
                experience = st.number_input(
                    "שנות ניסיון (בשנים)", min_value=0.0, value=float(max(intern.experience_years, 0.0)),
                    step=0.5, key=f"{k}_exp",
                )
            with c2:
                certifications = st.multiselect(
                    "הסמכות", _options_with(intern.certifications, KNOWN_CERTIFICATIONS),
                    default=list(dict.fromkeys(intern.certifications)), key=f"{k}_certs",
                )
                extra_certs = st.text_input("הוספת הסמכות ידנית (מופרדות בפסיקים)", key=f"{k}_certs_manual")
                skills = st.multiselect(
                    "מיומנויות", _options_with(intern.skills, KNOWN_SKILLS),
                    default=list(dict.fromkeys(intern.skills)), key=f"{k}_skills",
                )
                extra_skills = st.text_input("הוספת מיומנויות ידנית (מופרדות בפסיקים)", key=f"{k}_skills_manual")
                region_options = [""] + _options_with(intern.region, KNOWN_REGIONS)
                region = st.selectbox(
                    "אזור מגורים", region_options,
                    index=region_options.index(intern.region) if intern.region in region_options else 0,
                    key=f"{k}_region",
                )
                interview = st.number_input(
                    "ציון ראיון (טווח 0-100)", min_value=0.0, max_value=100.0,
                    value=float(min(max(intern.interview_score, 0.0), 100.0)), key=f"{k}_interview",
                )
            save = st.form_submit_button("💾 שמירת שינויים", type="primary")

        if save:
            updated = Intern(
                intern_id=intern.intern_id,
                full_name=full_name.strip(),
                specialty=specialty.strip(),
                gpa=float(gpa),
                experience_years=float(experience),
                certifications=list(dict.fromkeys([*certifications, *parse_list(extra_certs)])),
                skills=list(dict.fromkeys([*skills, *parse_list(extra_skills)])),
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
                "הפעולה תמחק את הרשומה מהמערכת ומ-TiDB, כולל שיבוצים היסטוריים שלה, ואינה ניתנת לביטול."
            )
            if st.button("כן, מחק לצמיתות", type="primary", key=f"{k}_delete_confirm"):
                _persist_intern_delete(intern.intern_id)


def render_department_manager() -> None:
    """Edit / delete an existing department record."""
    with card("department_manager"):
        section_title("✏️", "עריכה ומחיקה של מחלקות ותקנים", "עדכון קיבולת, דרישות סף ומשקלי התאמה, או מחיקת מחלקה.")
        departments = st.session_state.departments
        if not departments:
            empty_state("🏥", "אין מחלקות לעריכה", "לאחר הוספת מחלקה היא תופיע כאן לעריכה ולמחיקה.")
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
        weights_pct = {key: int(round(float(dept.weights.get(key, 0.0)) * 100)) for key in COMPONENT_LABELS}

        with st.form(f"{k}_form"):
            c1, c2 = st.columns(2)
            with c1:
                st.text_input("DepartmentID (לא ניתן לשינוי)", value=dept.department_id, disabled=True, key=f"{k}_id")
                hospital_id = st.text_input("HospitalID", value=dept.hospital_id, key=f"{k}_hid")
                hosp_options = _options_with(dept.hospital_name, KNOWN_HOSPITALS)
                hospital_name = st.selectbox(
                    "שם בית החולים", hosp_options,
                    index=hosp_options.index(dept.hospital_name) if dept.hospital_name in hosp_options else 0,
                    key=f"{k}_hname",
                )
                department_name = st.text_input("שם המחלקה", value=dept.department_name, key=f"{k}_dname")
                spec_options = _options_with(dept.required_specialty, KNOWN_SPECIALTIES)
                specialty = st.selectbox(
                    "תחום התמחות נדרש", spec_options,
                    index=spec_options.index(dept.required_specialty) if dept.required_specialty in spec_options else 0,
                    key=f"{k}_spec",
                )
                capacity = st.number_input(
                    "מספר תקנים (יחידות)", min_value=0, value=int(max(dept.capacity, 0)), step=1, key=f"{k}_cap",
                )
            with c2:
                minimum_gpa = st.number_input(
                    "GPA מינימלי (טווח 0-100)", min_value=0.0, max_value=100.0,
                    value=float(min(max(dept.minimum_gpa, 0.0), 100.0)), key=f"{k}_mingpa",
                )
                minimum_experience = st.number_input(
                    "ניסיון מינימלי (בשנים)", min_value=0.0, value=float(max(dept.minimum_experience, 0.0)),
                    step=0.5, key=f"{k}_minexp",
                )
                req_certs = st.multiselect(
                    "הסמכות חובה", _options_with(dept.required_certifications, KNOWN_CERTIFICATIONS),
                    default=list(dict.fromkeys(dept.required_certifications)), key=f"{k}_certs",
                )
                req_skills = st.multiselect(
                    "מיומנויות חובה", _options_with(dept.required_skills, KNOWN_SKILLS),
                    default=list(dict.fromkeys(dept.required_skills)), key=f"{k}_skills",
                )
                region_options = [""] + _options_with(dept.region, KNOWN_REGIONS)
                region = st.selectbox(
                    "אזור", region_options,
                    index=region_options.index(dept.region) if dept.region in region_options else 0,
                    key=f"{k}_region",
                )

            st.markdown("**משקלי התאמה (אחוזים, סה״כ חייב להסתכם ל-100%)**")
            w_cols = st.columns(5)
            new_weights = {}
            for col, key in zip(w_cols, COMPONENT_LABELS):
                with col:
                    new_weights[key] = st.number_input(
                        f"{COMPONENT_LABELS[key]} (%)", min_value=0, max_value=100,
                        value=weights_pct[key], key=f"{k}_w_{key}",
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
                errors.append("HospitalID חובה")
            if errors:
                for err in errors:
                    st.error(err)
            else:
                _persist_department_update(updated)

        with st.popover("🗑️ מחיקת המחלקה", use_container_width=False):
            st.markdown(
                f"**למחוק את {html.escape(dept.hospital_name)} — {html.escape(dept.department_name)} ({dept.department_id})?**  \n"
                "הפעולה תמחק את המחלקה מהמערכת ומ-TiDB, כולל שיבוצים היסטוריים שלה. "
                "בית חולים שלא יישארו לו מחלקות יוסר גם הוא."
            )
            if st.button("כן, מחק לצמיתות", type="primary", key=f"{k}_delete_confirm"):
                _persist_department_delete(dept.department_id)


# ---------------------------------------------------------------------------
# Screens
# ---------------------------------------------------------------------------

def render_home() -> None:
    db_ok = bool(st.session_state.get("db_connected"))
    db_badge = badge_html(
        "TiDB Cloud: מחובר (הנתונים נשמרים לצמיתות)" if db_ok
        else "TiDB Cloud: לא מחובר (מצב זיכרון מקומי)",
        ok=db_ok,
    )
    st.markdown(
        f"""
        <div class="mm-hero">
            {logo_html()}
            <h3 translate="no" class="notranslate">
                A Decision Support System for Matching Medical Interns to Residency Positions
            </h3>
            <p class="mm-lead">
                המתמחים מזינים פרופיל מקצועי. בתי החולים מגדירים תקנים ודרישות.
                המערכת מחשבת התאמה מקצועית ומפעילה Gale–Shapley לקבלת Stable Matching.
            </p>
            <div class="mm-flow" dir="rtl">
                <span>① תנאי סף</span><span class="arrow">←</span>
                <span>② ציון התאמה</span><span class="arrow">←</span>
                <span>③ דירוג</span><span class="arrow">←</span>
                <span>④ Gale–Shapley</span><span class="arrow">←</span>
                <span>⑤ בדיקת יציבות</span><span class="arrow">←</span>
                <span>⑥ מדדים</span>
            </div>
            <div class="mm-status">{db_badge}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not db_ok and st.session_state.get("db_error"):
        st.caption(f"שגיאת חיבור: {st.session_state.db_error}")

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown(
            """
            <div class="mm-role-card intern">
                <div class="mm-icon">👨‍⚕️</div>
                <h4>פורטל מתמחים</h4>
                <p>הגשת מועמדות והזנת פרופיל מקצועי. השיבוץ מחושב אוטומטית לפי התאמה מקצועית, ללא דירוג אישי של בתי חולים.</p>
                <ul>
                    <li>תחום התמחות, ממוצע וניסיון</li>
                    <li>הסמכות ומיומנויות</li>
                    <li>עדכון ומחיקה של מועמדות</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("👨‍⚕️ כניסה כמתמחה", type="primary", use_container_width=True):
            st.session_state.role = "intern"
            st.rerun()
    with col2:
        st.markdown(
            """
            <div class="mm-role-card hospital">
                <div class="mm-icon">🏥</div>
                <h4>פורטל בתי חולים</h4>
                <p>ניהול מחלקות ותקנים, הגדרת דרישות סף ומשקלי התאמה, הרצת השיבוץ וניתוח איכות הפתרון.</p>
                <ul>
                    <li>תקנים, דרישות ומשקלים</li>
                    <li>הרצת Gale–Shapley ו-Benchmark</li>
                    <li>תוצאות, KPI והיסטוריית שיבוצים</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("🏥 כניסה כנציג בית חולים", type="primary", use_container_width=True):
            st.session_state.role = "hospital"
            st.rerun()

    st.markdown(
        '<p class="mm-footer">MedMatch Pro · Operations Research 2 · Many-to-One Deferred Acceptance</p>',
        unsafe_allow_html=True,
    )


def render_intern_portal() -> None:
    render_top_header(
        "פורטל מתמחים",
        "המתמחה מזין נתונים מקצועיים בלבד. אין דירוג אישי של בתי חולים.",
    )
    render_flash()

    with card("intern_submit"):
        section_title("📝", "הגשת מועמדות", "מלאו את הפרופיל המקצועי. השדות מסומנים לפי יחידות המידה שלהם.")
        with st.form("intern_form"):
            c1, c2 = st.columns(2)
            with c1:
                intern_id = st.text_input("InternID (מזהה ייחודי)")
                full_name = st.text_input("שם מלא")
                specialty = select_or_manual_single("תחום התמחות", KNOWN_SPECIALTIES, "specialty")
                gpa = st.number_input("GPA (טווח 0-100)", min_value=0.0, max_value=100.0, value=85.0)
                experience = st.number_input("שנות ניסיון (בשנים)", min_value=0.0, value=1.0, step=0.5)
            with c2:
                certifications = select_or_manual_multi("הסמכות", KNOWN_CERTIFICATIONS, "certifications")
                skills = select_or_manual_multi("מיומנויות", KNOWN_SKILLS, "skills")
                region = select_or_manual_single("אזור מגורים", KNOWN_REGIONS, "region")
                interview = st.number_input("ציון ראיון (טווח 0-100)", min_value=0.0, max_value=100.0, value=80.0)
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
                errors.append("InternID כבר קיים")
            if errors:
                for err in errors:
                    st.error(err)
            else:
                if st.session_state.get("db_connected"):
                    save_intern(intern)
                st.session_state.interns.append(intern)
                st.session_state.matching_bundle = None
                st.success("המועמדות נשמרה בהצלחה")

    with card("intern_list"):
        section_title("📋", "המועמדויות שהוזנו במערכת", f"{len(st.session_state.interns)} מועמדים רשומים")
        if st.session_state.interns:
            interns_table = pd.DataFrame([
                {
                    "InternID": i.intern_id,
                    "Name": i.full_name,
                    "Specialty": i.specialty,
                    "GPA (0-100)": i.gpa,
                    "Experience (years)": i.experience_years,
                    "Certifications": ", ".join(i.certifications),
                    "Skills": ", ".join(i.skills),
                    "Region": i.region,
                }
                for i in st.session_state.interns
            ])
            render_table(interns_table)
        else:
            empty_state("🩺", "עדיין לא הוגשו מועמדויות", "הגישו מועמדות בטופס שלמעלה כדי שתופיע כאן.")

    render_intern_manager("ip")


def render_score_breakdown(bundle, intern_map: dict[str, Intern], dept_map: dict[str, Department]) -> None:
    """Explainability section: break down a matched intern's compatibility score."""
    with card("score_breakdown"):
        section_title(
            "🔍", "הסברתיות לציון ההתאמה (Score Breakdown)",
            "בחרו מתמחה משובץ כדי לראות את פירוט 5 רכיבי ציון ההתאמה, "
            "המשקל של כל רכיב במחלקה, והתרומה שלו לציון הסופי.",
        )

        matched_ids = list(bundle.result.matches.keys())
        if not matched_ids:
            empty_state("🔍", "אין שיבוצים להסברה", "הריצו שיבוץ שבו לפחות מתמחה אחד שובץ.")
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
            rows.append({
                "רכיב": COMPONENT_LABELS.get(key, key),
                "ציון רכיב (0-100)": comp_score,
                "משקל במחלקה (%)": round(weight * 100, 1),
                "תרומה לציון הסופי": round(comp_score * weight, 2),
            })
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


def render_hospital_portal() -> None:
    render_top_header(
        "פורטל ניהול בתי חולים",
        "ניהול תקנים ודרישות, הרצת שיבוץ Gale–Shapley וניתוח איכות הפתרון.",
    )
    render_flash()

    with card("data_actions"):
        section_title("🗄️", "ניהול נתונים", "טעינת תרחיש דוגמה, סנכרון ממסד הנתונים או איפוס מלא.")
        sample_col1, sample_col2, sample_col3 = st.columns(3)  # data actions toolbar
        with sample_col1:
            if st.secrets.get("sandbox_data", False) and not st.secrets.get("production", False) and st.button("🧪 טען נתוני דוגמה (50 מועמדים, 6 בתי חולים)", use_container_width=True):
                load_sample_data()
                st.success("נטענו ונשמרו 50 מועמדים ו-12 מחלקות ב-6 בתי חולים.")
                st.rerun()
        with sample_col2:
            if st.button("🔄 רענן נתונים ממסד הנתונים", use_container_width=True):
                sync_from_db()
                st.rerun()
        with sample_col3:
            if st.secrets.get("sandbox_data", False) and not st.secrets.get("production", False) and st.button("🗑️ נקה את כל הנתונים", use_container_width=True):
                clear_all_data()
                st.rerun()

    tabs = st.tabs([
        "🏥 בתי חולים ותקנים",
        "👥 רשימת מועמדים",
        "🚀 הרצת שיבוץ ו-Benchmark",
        "📊 תוצאות",
        "✅ בדיקות ואיכות פתרון",
        "🕓 היסטוריית שיבוצים",
    ])

    with tabs[0]:
        with card("hospitals_table"):
            section_title("🏥", "טבלת בתי חולים", "סיכום מחלקות ותקנים לכל בית חולים.")
            if st.session_state.get("db_connected"):
                hospitals_df = fetch_hospitals()
                if not hospitals_df.empty:
                    hospitals_df = hospitals_df.rename(columns={
                        "hospital_id": "HospitalID",
                        "hospital_name": "בית חולים",
                        "region": "אזור",
                        "departments_count": "מספר מחלקות",
                        "total_capacity": "סה״כ תקנים",
                    })
                render_table(hospitals_df)
            elif st.session_state.departments:
                hosp_rows = []
                for d in st.session_state.departments:
                    hosp_rows.append({
                        "HospitalID": d.hospital_id,
                        "בית חולים": d.hospital_name,
                        "אזור": d.region,
                        "תקנים": d.capacity,
                    })
                hosp_df = (
                    pd.DataFrame(hosp_rows)
                    .groupby(["HospitalID", "בית חולים", "אזור"], as_index=False)
                    .agg(מספר_מחלקות=("תקנים", "count"), סהכ_תקנים=("תקנים", "sum"))
                    .rename(columns={"מספר_מחלקות": "מספר מחלקות", "סהכ_תקנים": "סה״כ תקנים"})
                )
                render_table(hosp_df)
            else:
                empty_state("🏥", "אין בתי חולים רשומים עדיין", "הוסיפו מחלקה בטופס למטה או טענו נתוני דוגמה.")

        with card("department_add"):
            section_title("➕", "הוספת מחלקה / תקן", "הגדירו דרישות סף, קיבולת ומשקלי התאמה למחלקה חדשה.")
            with st.form("department_form"):
                c1, c2 = st.columns(2)
                with c1:
                    hospital_id = st.text_input("HospitalID (מזהה ייחודי)")
                    hospital_name = select_or_manual_single("שם בית החולים", KNOWN_HOSPITALS, "hospital_name")
                    department_id = st.text_input("DepartmentID (מזהה ייחודי)")
                    department_name = st.text_input("שם המחלקה")
                    specialty = select_or_manual_single("תחום התמחות נדרש", KNOWN_SPECIALTIES, "req_specialty")
                    capacity = st.number_input("מספר תקנים (יחידות)", min_value=0, value=1, step=1)
                with c2:
                    minimum_gpa = st.number_input("GPA מינימלי (טווח 0-100)", min_value=0.0, max_value=100.0, value=80.0)
                    minimum_experience = st.number_input("ניסיון מינימלי (בשנים)", min_value=0.0, value=0.0, step=0.5)
                    required_certs = select_or_manual_multi("הסמכות חובה", KNOWN_CERTIFICATIONS, "req_certs")
                    required_skills = select_or_manual_multi("מיומנויות חובה", KNOWN_SKILLS, "req_skills")
                    region = select_or_manual_single("אזור", KNOWN_REGIONS, "dept_region")

                st.markdown("**משקלי התאמה (אחוזים, סה״כ חייב להסתכם ל-100%)**")
                w1, w2, w3, w4, w5 = st.columns(5)
                with w1: gpa_w = st.number_input("GPA (%)", min_value=0, max_value=100, value=20)
                with w2: exp_w = st.number_input("Experience (%)", min_value=0, max_value=100, value=20)
                with w3: cert_w = st.number_input("Certifications (%)", min_value=0, max_value=100, value=20)
                with w4: skill_w = st.number_input("Skills (%)", min_value=0, max_value=100, value=20)
                with w5: interview_w = st.number_input("Interview (%)", min_value=0, max_value=100, value=20)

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
                if any(d.department_id == dept.department_id for d in st.session_state.departments):
                    errors.append("DepartmentID כבר קיים")
                if errors:
                    for err in errors:
                        st.error(err)
                else:
                    if st.session_state.get("db_connected"):
                        save_department(dept)
                    st.session_state.departments.append(dept)
                    st.session_state.matching_bundle = None
                    st.success("התקן נשמר בהצלחה")

        with card("departments_list"):
            section_title("📋", "רשימת תקנים ומחלקות", f"{len(st.session_state.departments)} מחלקות רשומות")
            if st.session_state.departments:
                departments_table = pd.DataFrame([
                    {
                        "DepartmentID": d.department_id,
                        "Hospital": d.hospital_name,
                        "Department": d.department_name,
                        "Specialty": d.required_specialty,
                        "Capacity (units)": d.capacity,
                        "Min GPA (0-100)": d.minimum_gpa,
                        "Min Experience (years)": d.minimum_experience,
                        "Required Certifications": ", ".join(d.required_certifications),
                        "Required Skills": ", ".join(d.required_skills),
                    }
                    for d in st.session_state.departments
                ])
                render_table(departments_table)
            else:
                empty_state("📭", "אין תקנים רשומים עדיין", "תקנים שתוסיפו יופיעו כאן.")

        render_department_manager()

    with tabs[1]:
        with card("candidates_list"):
            section_title("👥", "רשימת מתמחים שהגישו מועמדות", f"{len(st.session_state.interns)} מועמדים רשומים")
            if st.session_state.interns:
                candidates_table = pd.DataFrame([
                    {
                        "InternID": i.intern_id,
                        "Name": i.full_name,
                        "Specialty": i.specialty,
                        "GPA (0-100)": i.gpa,
                        "Experience (years)": i.experience_years,
                        "Certifications": ", ".join(i.certifications),
                        "Skills": ", ".join(i.skills),
                    }
                    for i in st.session_state.interns
                ])
                render_table(candidates_table)
            else:
                empty_state("🩺", "אין מועמדים במערכת", "מועמדים יופיעו כאן לאחר הגשה בפורטל המתמחים או טעינת נתוני דוגמה.")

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

    with tabs[2]:
        with card("run_matching"):
            section_title("🚀", "הרצת Gale–Shapley", "הפעלת מנוע השיבוץ על הנתונים הטעונים כעת במערכת.")
            st.markdown(
                f'<div class="mm-kv"><span>מועמדים <b>{len(st.session_state.interns)}</b></span>'
                f'<span>מחלקות <b>{len(st.session_state.departments)}</b></span>'
                f'<span>תקנים <b>{sum(max(0, d.capacity) for d in st.session_state.departments)}</b></span></div>',
                unsafe_allow_html=True,
            )
            if st.button("🚀 בצע שיבוץ", type="primary"):
                if not st.session_state.interns:
                    st.error("אין מתמחים במערכת")
                elif not st.session_state.departments:
                    st.error("אין תקנים במערכת")
                else:
                    bundle = run_matching(
                        st.session_state.interns,
                        st.session_state.departments,
                    )
                    st.session_state.matching_bundle = bundle
                    st.session_state.runtime_history.append({
                        "Number of Candidates": len(st.session_state.interns),
                        "Runtime (seconds)": bundle.metrics["runtime_seconds"],
                    })
                    if st.session_state.get("db_connected"):
                        run_id = save_matching_run(bundle)
                        st.success(f"השיבוץ הסתיים ונשמר בהיסטוריה (הרצה #{run_id}).")
                    else:
                        st.success("השיבוץ הסתיים")

        with card("benchmark"):
            section_title(
                "⏱️", "Benchmark מלא — זמן ריצה כתלות בגודל הקלט",
                "הבדיקה מריצה את מנוע השיבוץ על 10, 50, 100, 250, 500 ו-1000 מועמדים, "
                "5 פעמים לכל גודל. נתוני ה-Benchmark סינתטיים וקבועים לצורך השוואה הוגנת, "
                "והם אינם משנים את נתוני המועמדים והתקנים שכבר טעונים במערכת.",
            )

            if st.button("📊 הרץ Benchmark מלא"):
                with st.spinner("מריץ 30 בדיקות Benchmark..."):
                    st.session_state.benchmark_results = run_full_benchmark()
                st.success("ה-Benchmark הסתיים בהצלחה.")

            benchmark_df = st.session_state.benchmark_results
            if benchmark_df is not None and not benchmark_df.empty:
                render_table(benchmark_df.round(8))

                section_title("📈", "זמן ריצה ממוצע כתלות במספר המועמדים")
                fig_bench = px.line(
                    benchmark_df,
                    x="Number of Candidates",
                    y="Average Runtime (seconds)",
                    markers=True,
                    color_discrete_sequence=[DARK_BLUE],
                )
                fig_bench.update_traces(
                    line=dict(width=3, shape="spline"),
                    marker=dict(size=9, color=SKY_BLUE, line=dict(width=2, color="#FFFFFF")),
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
                empty_state("⏱️", "עדיין לא הורץ Benchmark", "לחצו על 'הרץ Benchmark מלא' כדי למדוד זמני ריצה.")

        if len(st.session_state.runtime_history) >= 2:
            with card("runtime_history"):
                section_title("🕓", "הרצות רגילות שבוצעו בסשן הנוכחי")
                history_df = pd.DataFrame(st.session_state.runtime_history).sort_values("Number of Candidates")
                fig_hist = px.line(
                    history_df,
                    x="Number of Candidates",
                    y="Runtime (seconds)",
                    markers=True,
                    color_discrete_sequence=[PRIMARY_BLUE],
                )
                fig_hist.update_traces(
                    line=dict(width=3),
                    marker=dict(size=9, color=PRIMARY_BLUE, line=dict(width=2, color="#FFFFFF")),
                    hovertemplate="<b>%{x} מועמדים</b><br>זמן ריצה: %{y:.6f} שניות<extra></extra>",
                )
                fig_hist.update_xaxes(title="מספר מועמדים")
                fig_hist.update_yaxes(title="זמן ריצה (שניות)")
                st.plotly_chart(style_plotly(fig_hist), use_container_width=True)

    with tabs[3]:
        bundle = st.session_state.matching_bundle
        if not bundle:
            empty_state("📊", "אין תוצאות להצגה", "הריצו שיבוץ בלשונית 'הרצת שיבוץ ו-Benchmark'. תוצאות מתאפסות אוטומטית אחרי כל שינוי בנתונים.")
        else:
            metrics = bundle.metrics
            section_title("📌", "מדדי ביצוע מרכזיים (KPI)")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Matched (interns)", int(metrics["matched_candidates"]))
            c2.metric("Match Rate (%)", f'{metrics["match_rate"]:.1f}%')
            c3.metric("Fill Rate (%)", f'{metrics["fill_rate"]:.1f}%')
            c4.metric("Blocking Pairs (count)", int(metrics["blocking_pairs"]))

            c5, c6, c7 = st.columns(3)
            c5.metric("Avg Compatibility (0-100)", f'{metrics["average_compatibility"]:.1f}')
            c6.metric("Proposals (count)", int(metrics["proposals"]))
            c7.metric("Runtime (seconds)", f'{metrics["runtime_seconds"]:.6f}s')

            st.markdown(
                '<div class="mm-badges">'
                + badge_html(
                    f'כיסוי תקנים (Fill Rate): {metrics["fill_rate"]:.1f}%',
                    ok=metrics["fill_rate"] >= 99.99,
                )
                + badge_html(
                    "Stable Matching: YES — לא נמצאו Blocking Pairs"
                    if not bundle.blocking_pairs
                    else f"Stable Matching: NO — נמצאו {len(bundle.blocking_pairs)} Blocking Pairs",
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
                rows.append({
                    "InternID": intern_id,
                    "InternName": i.full_name,
                    "Hospital": d.hospital_name,
                    "Department": d.department_name,
                    "CompatibilityScore (0-100)": bundle.scores[(intern_id, dept_id)],
                    "DepartmentRank": bundle.department_rankings[dept_id][intern_id],
                    "Status": "Matched",
                })
            matches_df = pd.DataFrame(rows)
            with card("final_matching"):
                section_title("🧾", "שיבוץ סופי", f"{len(matches_df)} שיבוצים")
                if not matches_df.empty:
                    render_table(matches_df)
                    st.download_button(
                        "⬇️ הורד שיבוץ סופי (CSV)",
                        data=matches_df.to_csv(index=False).encode("utf-8-sig"),
                        file_name="matching_results.csv",
                        mime="text/csv",
                    )
                else:
                    empty_state("📭", "אין שיבוצים להצגה", "ייתכן שאף מועמד לא עמד בתנאי הסף של המחלקות.")

            render_score_breakdown(bundle, intern_map, dept_map)

            chart_col1, chart_col2 = st.columns(2)
            with chart_col1:
                with card("score_distribution"):
                    section_title("📶", "התפלגות ציוני התאמה")
                    if not matches_df.empty:
                        bins = list(range(0, 101, 10))
                        labels = [f"{b}-{b + 10}" for b in bins[:-1]]
                        score_bins = pd.cut(
                            matches_df["CompatibilityScore (0-100)"], bins=bins, labels=labels, include_lowest=True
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
                    section_title("🏥", "אחוז איוש לפי בית חולים (Fill Rate)")
                    if st.session_state.departments:
                        fill_rows = []
                        for d in st.session_state.departments:
                            assigned = len(bundle.result.department_assignments.get(d.department_id, []))
                            pct = 0.0 if d.capacity == 0 else round(100.0 * assigned / d.capacity, 1)
                            fill_rows.append({"בית חולים": d.hospital_name, "אחוז איוש (%)": pct})
                        fill_df = pd.DataFrame(fill_rows).groupby("בית חולים", as_index=False).mean()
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
                                DARK_BLUE if v >= 99.99 else (PRIMARY_BLUE if v >= 75 else LIGHT_BLUE)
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
                            reason = "כל התקנים המתאימים אוישו על ידי מועמדים המדורגים גבוה יותר"
                        unmatched_rows.append({"InternID": intern_id, "Reason": reason})
                    if unmatched_rows:
                        unmatched_df = pd.DataFrame(unmatched_rows)
                        render_table(unmatched_df)
                        st.download_button(
                            "⬇️ הורד לא שובצו (CSV)",
                            data=unmatched_df.to_csv(index=False).encode("utf-8-sig"),
                            file_name="unmatched_candidates.csv",
                            mime="text/csv",
                            key="download_unmatched",
                        )
                        section_title("📊", "סיבות לאי-שיבוץ")
                        reason_counts = (
                            unmatched_df["Reason"]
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
                        st.plotly_chart(style_plotly(fig_reason, height=240), use_container_width=True)
                    else:
                        st.success("כל המתמחים שובצו.")

            with table_col2:
                with card("unfilled"):
                    section_title("🪑", "תקנים שלא אוישו")
                    unfilled_rows = []
                    for dept_id, remaining in bundle.result.unfilled_positions.items():
                        if remaining > 0:
                            d = dept_map[dept_id]
                            unfilled_rows.append({
                                "Hospital": d.hospital_name,
                                "Department": d.department_name,
                                "Capacity (units)": d.capacity,
                                "Assigned (units)": d.capacity - remaining,
                                "Remaining (units)": remaining,
                            })
                    if unfilled_rows:
                        unfilled_df = pd.DataFrame(unfilled_rows)
                        render_table(unfilled_df)
                        st.download_button(
                            "⬇️ הורד תקנים לא מאוישים (CSV)",
                            data=unfilled_df.to_csv(index=False).encode("utf-8-sig"),
                            file_name="unfilled_positions.csv",
                            mime="text/csv",
                            key="download_unfilled",
                        )
                        section_title("📊", "תקנים פנויים לפי מחלקה")
                        unfilled_df["תווית"] = unfilled_df["Hospital"] + " — " + unfilled_df["Department"]
                        fig_unfilled = px.bar(
                            unfilled_df,
                            x="תווית",
                            y="Remaining (units)",
                            text="Remaining (units)",
                            color_discrete_sequence=[SKY_BLUE],
                        )
                        fig_unfilled.update_traces(
                            textposition="outside",
                            hovertemplate="<b>%{x}</b><br>תקנים פנויים: %{y}<extra></extra>",
                        )
                        fig_unfilled.update_xaxes(title="")
                        fig_unfilled.update_yaxes(title="תקנים פנויים")
                        st.plotly_chart(style_plotly(fig_unfilled, height=280), use_container_width=True)
                    else:
                        st.success("כל התקנים אוישו.")

    with tabs[4]:
        bundle = st.session_state.matching_bundle
        if bundle is None:
            empty_state("✅", "אין עדיין תוצאה לבדיקה", "כדי לבצע בדיקות איכות יש להריץ שיבוץ תחילה.")
        else:
            with card("quality_checks"):
                section_title(
                    "✅", "בדיקות מערכת ואיכות פתרון",
                    "המסך מבצע בדיקות אוטומטיות על תוצאת השיבוץ האחרון, "
                    "כדי לוודא שהפתרון תקין, יציב ועומד בתנאי הסף ובקיבולות שהוגדרו.",
                )
                quality_df = build_solution_quality_table(bundle)
                render_table(quality_df)

                all_pass = bool((quality_df["תוצאה"] == "PASS").all())
                if all_pass:
                    st.success("✅ כל בדיקות האיכות עברו בהצלחה.")
                else:
                    st.error("❌ לפחות בדיקת איכות אחת נכשלה. יש לבדוק את תוצאות השיבוץ.")

            with card("quality_metrics"):
                section_title("📐", "מדדי איכות נוספים")
                quality_metrics = pd.DataFrame([
                    {
                        "מדד": "Match Rate (%)",
                        "ערך": round(float(bundle.metrics["match_rate"]), 2),
                    },
                    {
                        "מדד": "Fill Rate (%)",
                        "ערך": round(float(bundle.metrics["fill_rate"]), 2),
                    },
                    {
                        "מדד": "Average Compatibility (0-100)",
                        "ערך": round(float(bundle.metrics["average_compatibility"]), 2),
                    },
                    {
                        "מדד": "Blocking Pairs",
                        "ערך": int(bundle.metrics["blocking_pairs"]),
                    },
                ])
                render_table(quality_metrics)

    with tabs[5]:
        with card("history"):
            section_title("🕓", "היסטוריית שיבוצים (TiDB)", "כל הרצת שיבוץ נשמרת במסד הנתונים יחד עם המדדים שלה.")
            if not st.session_state.get("db_connected"):
                empty_state(
                    "🔌", "מסד הנתונים TiDB אינו מחובר כרגע",
                    "הגדירו את .streamlit/secrets.toml כדי לשמור ולצפות בהיסטוריית שיבוצים.",
                )
            else:
                runs_df = fetch_matching_runs()
                if runs_df.empty:
                    empty_state("🕓", "עדיין לא נשמרו הרצות שיבוץ", "הריצו שיבוץ בלשונית 'הרצת שיבוץ ו-Benchmark'.")
                else:
                    display_runs = runs_df.rename(columns={
                        "run_id": "מזהה הרצה",
                        "run_timestamp": "תאריך ושעה",
                        "total_candidates": "מועמדים",
                        "matched_candidates": "שובצו",
                        "match_rate": "Match Rate (%)",
                        "fill_rate": "Fill Rate (%)",
                        "avg_compatibility": "התאמה ממוצעת",
                        "blocking_pairs": "Blocking Pairs",
                        "runtime_seconds": "זמן ריצה (שניות)",
                    })
                    render_table(display_runs)

                    section_title("🔎", "פירוט שיבוצים להרצה נבחרת")
                    selected_run_id = st.selectbox(
                        "בחר מזהה הרצה לצפייה בשיבוצים",
                        options=runs_df["run_id"].tolist(),
                        key="history_run_select",
                    )
                    assignments_df = fetch_run_assignments(int(selected_run_id))
                    render_table(assignments_df)


def main() -> None:
    from services.portal import route
    inject_rtl_style()
    st.markdown(logo_html(66), unsafe_allow_html=True)
    if route() != "staff":
        return
    init_state()
    if st.session_state.role is None:
        render_home()
    elif st.session_state.role == "intern":
        render_intern_portal()
    else:
        render_hospital_portal()


if __name__ == "__main__":
    main()
