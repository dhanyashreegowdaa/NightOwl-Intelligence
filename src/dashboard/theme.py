"""Midnight-themed design system, reusable UI components, and Plotly chart styling."""

from __future__ import annotations

import html
from typing import Any

import plotly.graph_objects as go
import streamlit as st


# Palette — NightOwl Midnight Analytics System
BG_NAVY = "#0B1120"
SIDEBAR_NAVY = "#0F172A"
CARD_SLATE = "#162033"
BORDER_SLATE = "#2A3852"
TEXT_PRIMARY = "#F1F5F9"
TEXT_SECONDARY = "#CBD5E1"
TEXT_MUTED = "#94A3B8"

ACCENT_NIGHT = "#A855F7"   # Purple — Night metrics
ACCENT_DAY = "#38BDF8"     # Blue — Day metrics
ACCENT_POS = "#22C55E"     # Green — Positive contribution
ACCENT_NEG = "#EF4444"     # Red — Negative contribution
ACCENT_WARN = "#F59E0B"    # Amber — Caution / uncertainty

PLOTLY_COLORWAY = [ACCENT_NIGHT, ACCENT_DAY, ACCENT_POS, ACCENT_WARN, ACCENT_NEG, "#818CF8"]


def inject_theme_css() -> None:
    """Apply clean midnight-themed styling with accessible contrast."""
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {BG_NAVY};
            color: {TEXT_PRIMARY};
        }}
        section[data-testid="stSidebar"] {{
            background-color: {SIDEBAR_NAVY};
            border-right: 1px solid {BORDER_SLATE};
        }}
        .block-container {{
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 1400px;
        }}
        .no-hero {{
            background: {CARD_SLATE};
            border: 1px solid {BORDER_SLATE};
            border-left: 4px solid {ACCENT_NIGHT};
            border-radius: 10px;
            padding: 1.15rem 1.4rem;
            margin-bottom: 1.1rem;
        }}
        .no-hero-title {{
            font-size: 1.65rem;
            font-weight: 700;
            color: {TEXT_PRIMARY};
            margin: 0 0 0.25rem 0;
            letter-spacing: -0.02em;
        }}
        .no-hero-sub {{
            font-size: 0.95rem;
            color: {TEXT_SECONDARY};
            margin: 0;
        }}
        .no-scope-bar {{
            font-size: 0.80rem;
            color: {TEXT_MUTED};
            margin-top: 0.45rem;
        }}
        .no-kpi {{
            background: {CARD_SLATE};
            border: 1px solid {BORDER_SLATE};
            border-top: 3px solid {BORDER_SLATE};
            border-radius: 10px;
            padding: 0.9rem 1rem;
            height: 100%;
            min-height: 112px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }}
        .no-kpi-purple {{ border-top-color: {ACCENT_NIGHT}; }}
        .no-kpi-blue {{ border-top-color: {ACCENT_DAY}; }}
        .no-kpi-green {{ border-top-color: {ACCENT_POS}; }}
        .no-kpi-red {{ border-top-color: {ACCENT_NEG}; }}
        .no-kpi-amber {{ border-top-color: {ACCENT_WARN}; }}
        .no-kpi-label {{
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: {TEXT_MUTED};
            font-weight: 600;
            margin-bottom: 0.35rem;
        }}
        .no-kpi-value {{
            font-size: 1.45rem;
            font-weight: 700;
            color: {TEXT_PRIMARY};
            line-height: 1.2;
            font-variant-numeric: tabular-nums;
        }}
        .no-kpi-sub {{
            font-size: 0.78rem;
            color: {TEXT_SECONDARY};
            margin-top: 0.35rem;
        }}
        .no-callout {{
            background: {CARD_SLATE};
            border: 1px solid {BORDER_SLATE};
            border-left: 4px solid {ACCENT_DAY};
            border-radius: 8px;
            padding: 0.85rem 1.05rem;
            margin: 0.6rem 0 0.9rem 0;
            font-size: 0.90rem;
            color: {TEXT_SECONDARY};
            line-height: 1.45;
        }}
        .no-callout-amber {{ border-left-color: {ACCENT_WARN}; }}
        .no-callout-green {{ border-left-color: {ACCENT_POS}; }}
        .no-callout-red {{ border-left-color: {ACCENT_NEG}; }}
        .no-callout-purple {{ border-left-color: {ACCENT_NIGHT}; }}
        .no-section {{
            font-size: 1.08rem;
            font-weight: 600;
            color: {TEXT_PRIMARY};
            margin: 1.1rem 0 0.5rem 0;
            padding-bottom: 0.25rem;
            border-bottom: 1px solid {BORDER_SLATE};
        }}
        .no-pill {{
            display: inline-block;
            padding: 0.14rem 0.55rem;
            border-radius: 999px;
            font-size: 0.74rem;
            font-weight: 600;
            border: 1px solid {BORDER_SLATE};
            color: {TEXT_PRIMARY};
            margin-right: 0.35rem;
        }}
        .no-pill-purple {{ border-color: {ACCENT_NIGHT}; color: #E9D5FF; }}
        .no-pill-blue {{ border-color: {ACCENT_DAY}; color: #BAE6FD; }}
        .no-pill-green {{ border-color: {ACCENT_POS}; color: #BBF7D0; }}
        .no-pill-red {{ border-color: {ACCENT_NEG}; color: #FECACA; }}
        .no-pill-amber {{ border-color: {ACCENT_WARN}; color: #FDE68A; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str, scope_text: str = "") -> None:
    """Render consistent NightOwl Intelligence header banner."""
    scope_html = (
        f'<div class="no-scope-bar">{html.escape(scope_text)}</div>' if scope_text else ""
    )
    st.markdown(
        f"""
        <div class="no-hero">
            <div class="no-hero-title">{html.escape(title)}</div>
            <div class="no-hero-sub">{html.escape(subtitle)}</div>
            {scope_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    subtext: str = "",
    tone: str = "purple",
) -> None:
    """Render a crisp slate KPI card with accessible border indicator."""
    tone_cls = f"no-kpi-{tone}" if tone in {"purple", "blue", "green", "red", "amber"} else "no-kpi-purple"
    st.markdown(
        f"""
        <div class="no-kpi {tone_cls}">
            <div class="no-kpi-label">{html.escape(label)}</div>
            <div class="no-kpi-value">{html.escape(value)}</div>
            <div class="no-kpi-sub">{html.escape(subtext)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_callout(text: str, tone: str = "blue", title: str | None = None) -> None:
    """Render an analytical insight or warning callout box."""
    tone_cls = f"no-callout-{tone}" if tone in {"amber", "green", "red", "purple"} else ""
    title_html = f"<strong>{html.escape(title)}:</strong> " if title else ""
    st.markdown(
        f'<div class="no-callout {tone_cls}">{title_html}{html.escape(text)}</div>',
        unsafe_allow_html=True,
    )


def render_section(title: str) -> None:
    """Render a subtle section heading."""
    st.markdown(f'<div class="no-section">{html.escape(title)}</div>', unsafe_allow_html=True)


def apply_plotly_theme(fig: go.Figure, title: str | None = None, height: int = 360) -> go.Figure:
    """Apply consistent dark navy / slate Plotly chart styling."""
    layout_kwargs: dict[str, Any] = {
        "height": height,
        "paper_bgcolor": CARD_SLATE,
        "plot_bgcolor": CARD_SLATE,
        "font": {"color": TEXT_PRIMARY, "family": "Inter, Segoe UI, sans-serif", "size": 12},
        "colorway": PLOTLY_COLORWAY,
        "margin": {"l": 48, "r": 24, "t": 46 if title else 24, "b": 46},
        "legend": {
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1.0,
            "font": {"color": TEXT_SECONDARY, "size": 11},
        },
        "xaxis": {
            "gridcolor": "#233047",
            "linecolor": BORDER_SLATE,
            "tickfont": {"color": TEXT_SECONDARY},
            "title_font": {"color": TEXT_SECONDARY},
            "zerolinecolor": BORDER_SLATE,
        },
        "yaxis": {
            "gridcolor": "#233047",
            "linecolor": BORDER_SLATE,
            "tickfont": {"color": TEXT_SECONDARY},
            "title_font": {"color": TEXT_SECONDARY},
            "zerolinecolor": "#475569",
        },
        "hoverlabel": {
            "bgcolor": "#0F172A",
            "bordercolor": BORDER_SLATE,
            "font": {"color": TEXT_PRIMARY},
        },
    }
    if title:
        layout_kwargs["title"] = {
            "text": title,
            "x": 0.02,
            "font": {"size": 14, "color": TEXT_PRIMARY},
        }
    fig.update_layout(**layout_kwargs)
    return fig
