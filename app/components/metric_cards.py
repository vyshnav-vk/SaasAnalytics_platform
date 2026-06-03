"""
app/components/metric_cards.py
Styled metric card renderer.
"""
import streamlit as st


def metric_card(
    label: str,
    value: str,
    delta: str = None,
    delta_positive: bool = True,
    icon: str = "📊",
    help_text: str = None,
):
    """Render a styled metric card."""
    delta_color = "#10b981" if delta_positive else "#ef4444"
    delta_arrow = "↑" if delta_positive else "↓"
    delta_html = (
        f'<div style="font-size:0.8rem; color:{delta_color}; margin-top:2px;">'
        f'{delta_arrow} {delta}</div>'
        if delta else ""
    )
    help_html = (
        f'<div style="font-size:0.7rem; opacity:0.5; margin-top:4px;">{help_text.replace("<", "&lt;").replace(">", "&gt;")}</div>'
        if help_text else ""
    )

    st.markdown(
        f"""
        <div style="
            border: 1px solid rgba(99,102,241,0.15);
            border-radius: 12px;
            padding: 16px 20px;
            background: rgba(99,102,241,0.04);
            backdrop-filter: blur(4px);
            height: 100%;
        ">
            <div style="font-size:1.4rem; margin-bottom:6px;">{icon}</div>
            <div style="font-size:0.75rem; opacity:0.6; text-transform:uppercase; letter-spacing:0.08em;">
                {label}
            </div>
            <div style="font-size:1.6rem; font-weight:700; margin-top:4px; line-height:1.2;">
                {value}
            </div>
            {delta_html}
            {help_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def risk_badge(level: str) -> str:
    colors = {
        "low": "#10b981",
        "medium": "#f59e0b",
        "high": "#ef4444",
        "critical": "#7c2d12",
    }
    c = colors.get(level, "#6b7280")
    return (
        f'<span style="background:{c}22; color:{c}; border:1px solid {c}44; '
        f'padding:2px 8px; border-radius:99px; font-size:0.7rem; font-weight:600;">'
        f'{level.upper()}</span>'
    )
