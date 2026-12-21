"""Shared visual vocabulary for dashboards. Escape all values before rendering."""

import base64
from html import escape

import streamlit as st

ICONS = {
    "users": "M3 20v-2a5 5 0 0 1 5-5h3a5 5 0 0 1 5 5v2M9.5 3a3.5 3.5 0 1 1 0 7 3.5 3.5 0 1 1 0-7M17 4a3 3 0 0 1 0 6m1 4q4 1 4 6",
    "building": "M3 21h18M5 21V4h14v17m-9 0v-5h4v5M9 9h6m-3-3v6",
    "bag": "M3 7h18v13H3zM9 7V4h6v3M3 12q9 3 18 0M12 12v4",
    "pulse": "M2 12h5l3-8 4 16 3-8h5",
    "save": "M6 3h12v18l-6-4-6 4z",
    "check": "M21 12a9 9 0 1 1-4-7M8 11l4 4 9-11",
    "clock": "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 7v5l4 2",
    "calendar": "M3 5h18v16H3zM7 3v4m10-4v4M3 10h18M7 15h2m3 0h2",
    "chart": "M4 20V9m5 11V4m5 16v-7m5 7V7",
    "star": "M12 2l3 7 7 3-7 3-3 7-3-7-7-3 7-3Z",
    "shield": "M12 2l8 3v6q0 7-8 11-8-4-8-11V5zM8 12l3 3 5-6",
}


def icon(key):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{ICONS[key]}" stroke="#11568d" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>'
    return (
        '<img alt="" width="22" height="22" src="data:image/svg+xml;base64,'
        + base64.b64encode(svg.encode()).decode()
        + '">'
    )


def tiles(items):
    cards = []
    for label, value, symbol in items:
        cards.append(
            f'<div class="mm-tile"><span>{escape(label)}</span><bdi>{escape(str(value))}</bdi><i>{icon(symbol)}</i></div>'
        )
    st.html(
        f'<div class="mm-tiles cols-{len(cards)}">{"".join(cards)}</div>',
    )


def banner(title, subtitle, percent=None):
    ring = ""
    if percent is not None:
        ring = f'<div class="mm-completion"><div class="mm-ring" style="--pct:{int(percent)}%"><bdi>{int(percent)}%</bdi></div><small>שלמות הפרופיל</small></div>'
    st.html(
        f'<section class="mm-banner"><div><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>{ring}</section>',
    )
