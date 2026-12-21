from pathlib import Path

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
CHART_PALETTE = ["#164e90", "#067f89", "#2578bd", "#20a8ac", "#7ab9e9"]

LOGO_PATH = Path(__file__).parent / "assets" / "logo.png"

# Cell values that are rendered as colored status pills inside tables.
STATUS_BADGES = {
    "עבר": "pass",
    "נכשל": "fail",
    "שובץ": "info",
}

COMPONENT_LABELS = {
    "gpa": "ממוצע ציונים",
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
