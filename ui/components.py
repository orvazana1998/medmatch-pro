from __future__ import annotations

import base64
import html
from pathlib import Path

import pandas as pd
import streamlit as st

from config import BORDER_COLOR, CHART_PALETTE, LOGO_PATH, SLATE_MUTED, STATUS_BADGES


def style_plotly(fig, height: int = 340):
    """Apply consistent MedMatch visual styling to Plotly figures."""
    fig.update_layout(
        font=dict(family="Rubik, sans-serif", size=13, color="#334155"),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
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
        automargin=True,
        showgrid=False,
        linecolor=BORDER_COLOR,
        tickfont=dict(color=SLATE_MUTED, size=12),
        title_font=dict(color="#475569", size=13),
        zeroline=False,
    )
    fig.update_yaxes(
        automargin=True,
        gridcolor="#e2edf5",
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
        empty_state("◌", "עדיין אין נתונים", "הנתונים יופיעו כאן לאחר הפעולה הראשונה.")
        return
    display_df = df.rename(
        columns={
            "InternID": "מזהה מועמד",
            "InternName": "שם מועמד",
            "HospitalID": "מזהה מוסד",
            "DepartmentID": "מזהה מחלקה",
            "DepartmentRank": "דירוג במחלקה",
            "Hospital": "מוסד",
            "Department": "מחלקה",
            "GPA": "ממוצע ציונים",
            "Experience": "ניסיון",
            "Interview": "ראיון",
            "Certifications": "הסמכות",
            "Skills": "מיומנויות",
            "Specialty": "התמחות",
            "Name": "שם",
            "Region": "אזור",
            "Status": "סטטוס",
            "Reason": "סיבה",
            "CompatibilityScore": "ציון התאמה",
            "Matched": "שובץ",
            "PASS": "עבר",
            "FAIL": "נכשל",
            "Runs": "הרצות",
            "Assigned (units)": "שובצו",
            "Average Compatibility (0-100)": "התאמה ממוצעת",
            "Average Matched": "ממוצע משובצים",
            "Average Proposals": "ממוצע הצעות",
            "Average Runtime (seconds)": "זמן ממוצע בשניות",
            "Avg Compatibility (0-100)": "התאמה ממוצעת",
            "Blocking Pairs (count)": "זוגות חוסמים",
            "Blocking Pairs": "זוגות חוסמים",
            "Capacity (units)": "קיבולת",
            "Fill Rate (%)": "תפוסה",
            "Match Rate (%)": "שיעור שיבוץ",
            "Matched (interns)": "משובצים",
            "Max Runtime (seconds)": "זמן מרבי בשניות",
            "Min Experience (years)": "ניסיון מינימלי בשנים",
            "Min GPA (0-100)": "ממוצע מינימלי",
            "Min Runtime (seconds)": "זמן מזערי בשניות",
            "Number of Candidates": "מספר מועמדים",
            "Proposals (count)": "הצעות",
            "Remaining (units)": "תקנים פנויים",
            "Required Certifications": "הסמכות חובה",
            "Required Skills": "מיומנויות חובה",
            "Runtime (seconds)": "זמן בשניות",
            "Stable Matching": "שיבוץ יציב",
            "Experience (years)": "שנות ניסיון",
        }
    ).copy()
    labels = [html.escape(str(key), quote=True) for key in display_df.columns]
    head = "".join(f'<th scope="col">{name}</th>' for name in labels)
    body = []
    for row in display_df.itertuples(index=False, name=None):
        cells = "".join(
            f'<td data-label="{key}"><bdi>{_format_cell(value if pd.notna(value) else "—")}</bdi></td>'
            for key, value in zip(labels, row)
        )
        body.append("<tr>" + cells + "</tr>")
    st.markdown(
        f'<div class="medmatch-table-wrap" tabindex="0" role="region" aria-label="טבלת נתונים"><table class="medmatch-table"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>',
        unsafe_allow_html=True,
    )


def render_badge(text: str, ok: bool) -> None:
    """Render a small colored pill badge — green when `ok`, red otherwise."""
    css_class = "ok" if ok else "warn"
    st.markdown(
        f'<span class="badge {css_class}">{html.escape(text)}</span>',
        unsafe_allow_html=True,
    )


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


def section_title(icon: str, text: str, caption: str | None = None) -> None:
    """Section title with a soft icon tile and an optional caption."""
    caption_html = (
        f'<p class="mm-section-cap">{html.escape(caption)}</p>' if caption else ""
    )
    st.markdown(
        f'<div class="mm-section"><span class="mm-section-icon">{icon}</span>'
        f"<div><h4>{html.escape(text)}</h4>{caption_html}</div></div>",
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


def select_or_manual_single(label: str, options: list[str], key: str) -> str:
    """Render a select box + manual text input pair and return a single value."""
    choice = st.selectbox(
        f"{label} — בחירה מרשימה", [""] + options, key=f"{key}_choice"
    )
    manual = st.text_input(f"{label} — או הזנה ידנית", key=f"{key}_manual")
    return manual.strip() if manual.strip() else choice


def select_or_manual_multi(label: str, options: list[str], key: str) -> list[str]:
    return st.multiselect(
        label,
        options,
        accept_new_options=True,
        key=key + "_choice",
        placeholder="בחירה או הוספה ידנית",
    )


def _set_flash(message: str, kind: str = "success") -> None:
    st.session_state["mm_flash"] = (kind, message)


def render_flash() -> None:
    """Show (once) the result message of the last edit/delete action."""
    flash = st.session_state.pop("mm_flash", None)
    if flash:
        kind, message = flash
        (st.success if kind == "success" else st.error)(message)
