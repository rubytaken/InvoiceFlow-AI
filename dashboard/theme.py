from __future__ import annotations

from html import escape
import re

import streamlit as st


PALETTE = {
    "primary": "#2563EB",
    "success": "#0F9D76",
    "warning": "#F59E0B",
    "danger": "#DC2626",
    "violet": "#7C3AED",
    "cyan": "#0891B2",
    "ink": "#172033",
    "muted": "#5B6B82",
    "surface": "#FFFFFF",
    "surface_alt": "#F3F6FA",
    "border": "#D8E0EB",
}

SEVERITY_COLORS = {
    "high": PALETTE["danger"],
    "medium": PALETTE["warning"],
    "low": PALETTE["cyan"],
}

_CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..48,400,0,0&display=swap');

:root {
    --if-primary: #2563EB;
    --if-success: #0F9D76;
    --if-warning: #F59E0B;
    --if-danger: #DC2626;
    --if-ink: #172033;
    --if-muted: #5B6B82;
    --if-border: #D8E0EB;
}

/* Inline Material Symbols icon rendered inside custom HTML. */
.if-icon {
    font-family: 'Material Symbols Rounded';
    font-weight: normal;
    font-style: normal;
    line-height: 1;
    display: inline-block;
    vertical-align: middle;
    -webkit-font-feature-settings: 'liga';
    -webkit-font-smoothing: antialiased;
    font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 24;
    user-select: none;
}

/* Tighten the default top padding so the hero sits higher. */
.block-container { padding-top: 2.4rem; padding-bottom: 4rem; }

/* Page hero banner */
.if-hero {
    background: linear-gradient(135deg, #2563EB 0%, #1E3A8A 55%, #4338CA 100%);
    color: #FFFFFF;
    border-radius: 18px;
    padding: 1.6rem 1.9rem;
    margin-bottom: 1.4rem;
    box-shadow: 0 12px 30px -16px rgba(37, 99, 235, 0.55);
}
.if-hero h1 {
    color: #FFFFFF !important;
    font-size: 1.65rem;
    margin: 0 0 0.25rem 0;
    font-weight: 700;
}
.if-hero p {
    color: rgba(255, 255, 255, 0.86);
    margin: 0;
    font-size: 0.97rem;
    max-width: 60ch;
}
.if-hero .if-hero-icon {
    font-size: 1.9rem;
    line-height: 1;
    margin-bottom: 0.4rem;
    display: inline-block;
}

/* KPI stat card */
.if-stat {
    background: var(--if-surface, #FFFFFF);
    border: 1px solid var(--if-border);
    border-radius: 14px;
    padding: 1.05rem 1.15rem;
    height: 100%;
    transition: transform 0.12s ease, box-shadow 0.12s ease;
}
.if-stat:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 24px -18px rgba(23, 32, 51, 0.45);
}
.if-stat .if-stat-label {
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--if-muted);
    font-weight: 600;
    margin-bottom: 0.35rem;
    display: flex;
    align-items: center;
    gap: 0.4rem;
}
.if-stat .if-stat-value {
    font-size: 1.55rem;
    font-weight: 700;
    color: var(--if-ink);
    line-height: 1.1;
}
.if-stat .if-stat-help {
    font-size: 0.8rem;
    color: var(--if-muted);
    margin-top: 0.3rem;
}
.if-stat.if-accent-primary { border-top: 3px solid var(--if-primary); }
.if-stat.if-accent-success { border-top: 3px solid var(--if-success); }
.if-stat.if-accent-warning { border-top: 3px solid var(--if-warning); }
.if-stat.if-accent-danger  { border-top: 3px solid var(--if-danger); }

/* Pill / chip */
.if-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    padding: 0.15rem 0.6rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    line-height: 1.5;
}

/* Section heading helper */
.if-section-title {
    font-size: 1.05rem;
    font-weight: 700;
    color: var(--if-ink);
    margin: 0.2rem 0 0.1rem 0;
}
.if-section-sub {
    color: var(--if-muted);
    font-size: 0.85rem;
    margin-bottom: 0.6rem;
}

/* Make Streamlit metric cards a little softer */
div[data-testid="stMetric"] {
    border-radius: 14px !important;
}
</style>
"""


def apply_global_styles() -> None:
    """Inject the shared CSS once per page render."""
    st.markdown(_CUSTOM_CSS, unsafe_allow_html=True)


def material_icon_html(icon: str) -> str:
    """Convert Streamlit Material syntax into safe HTML for custom components."""
    match = re.fullmatch(r":material/([a-z0-9_]+):", icon)
    if not match:
        return ""
    return (
        '<span class="if-icon" aria-hidden="true">'
        f"{escape(match.group(1))}</span>"
    )


def page_hero(icon: str, title: str, subtitle: str) -> None:
    """Render a gradient hero banner at the top of a page."""
    icon_html = material_icon_html(icon)
    st.markdown(
        f"""
        <div class="if-hero">
            <div class="if-hero-icon">{icon_html}</div>
            <h1>{escape(title)}</h1>
            <p>{escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def stat_card(
    label: str,
    value: str,
    *,
    help_text: str | None = None,
    accent: str = "primary",
    icon: str = "",
) -> None:
    """Render a custom KPI stat card. Use inside a column."""
    accent = accent if accent in {"primary", "success", "warning", "danger"} else "primary"
    icon_html = material_icon_html(icon)
    help_html = (
        f'<div class="if-stat-help">{escape(help_text)}</div>' if help_text else ""
    )
    st.markdown(
        f"""
        <div class="if-stat if-accent-{accent}">
            <div class="if-stat-label">{icon_html}{escape(label)}</div>
            <div class="if-stat-value">{escape(value)}</div>
            {help_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def pill(text: str, color: str) -> str:
    """Return HTML for an inline coloured pill (caller renders with markdown)."""
    return (
        f'<span class="if-pill" style="background:{color}1A;color:{color};">{text}</span>'
    )


def section_title(title: str, subtitle: str | None = None) -> None:
    st.markdown(f'<div class="if-section-title">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="if-section-sub">{subtitle}</div>', unsafe_allow_html=True)
