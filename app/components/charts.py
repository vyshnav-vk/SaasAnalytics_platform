"""
app/components/charts.py
Plotly chart factory — all charts auto-adapt to light/dark theme.
"""
from __future__ import annotations

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import streamlit as st


def _theme() -> dict:
    """Detect Streamlit theme via config."""
    try:
        theme = st.get_option("theme.base") or "light"
    except Exception:
        theme = "light"

    if theme == "dark":
        return {
            "bg": "rgba(0,0,0,0)",
            "paper": "rgba(0,0,0,0)",
            "grid": "#2a2a3e",
            "text": "#e0e0e0",
            "sub_text": "#9090a0",
        }
    return {
        "bg": "rgba(0,0,0,0)",
        "paper": "rgba(0,0,0,0)",
        "grid": "#e8eaf6",
        "text": "#1a1a2e",
        "sub_text": "#555577",
    }


def _base_layout(title: str = "", height: int = 350) -> dict:
    t = _theme()
    return dict(
        title=dict(text=title, font=dict(color=t["text"], size=14)),
        height=height,
        paper_bgcolor=t["paper"],
        plot_bgcolor=t["bg"],
        font=dict(color=t["text"], family="Inter, sans-serif", size=11),
        margin=dict(l=10, r=10, t=40 if title else 10, b=30),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=t["text"])),
        xaxis=dict(gridcolor=t["grid"], zerolinecolor=t["grid"]),
        yaxis=dict(gridcolor=t["grid"], zerolinecolor=t["grid"]),
    )


COLORS = ["#6366f1", "#10b981", "#f59e0b", "#ef4444", "#3b82f6", "#8b5cf6", "#14b8a6"]


# ─────────────────────────────────────────────────────────────────────────────

def line_chart(df: pd.DataFrame, x: str, y: list[str], title: str = "", height: int = 350) -> go.Figure:
    fig = go.Figure()
    for i, col in enumerate(y):
        fig.add_trace(go.Scatter(
            x=df[x], y=df[col], name=col.replace("_", " ").title(),
            mode="lines+markers",
            line=dict(color=COLORS[i % len(COLORS)], width=2.5),
            marker=dict(size=5),
        ))
    fig.update_layout(**_base_layout(title, height))
    return fig


def area_chart(df: pd.DataFrame, x: str, y: str, title: str = "", color: str = "#6366f1", height: int = 300) -> go.Figure:
    fig = go.Figure(go.Scatter(
        x=df[x], y=df[y], fill="tozeroy",
        line=dict(color=color, width=2),
        fillcolor=color.replace(")", ", 0.15)").replace("rgb(", "rgba(") if "rgb" in color else color + "26",
    ))
    fig.update_layout(**_base_layout(title, height))
    return fig


def bar_chart(df: pd.DataFrame, x: str, y: str, title: str = "", color: str = "#6366f1", height: int = 300) -> go.Figure:
    fig = go.Figure(go.Bar(
        x=df[x], y=df[y],
        marker_color=color,
        marker_line_width=0,
    ))
    fig.update_layout(**_base_layout(title, height))
    return fig


def grouped_bar(df: pd.DataFrame, x: str, y_cols: list[str], title: str = "", height: int = 350) -> go.Figure:
    fig = go.Figure()
    for i, col in enumerate(y_cols):
        fig.add_trace(go.Bar(
            name=col.replace("_", " ").title(),
            x=df[x], y=df[col],
            marker_color=COLORS[i % len(COLORS)],
        ))
    fig.update_layout(**_base_layout(title, height), barmode="group")
    return fig


def waterfall_chart(labels: list, values: list, title: str = "", height: int = 350) -> go.Figure:
    t = _theme()
    measure = ["relative"] * len(values)
    fig = go.Figure(go.Waterfall(
        name="MRR", orientation="v",
        measure=measure,
        x=labels, y=values,
        connector=dict(line=dict(color=t["grid"])),
        increasing=dict(marker_color="#10b981"),
        decreasing=dict(marker_color="#ef4444"),
        totals=dict(marker_color="#6366f1"),
    ))
    fig.update_layout(**_base_layout(title, height))
    return fig


def donut_chart(labels: list, values: list, title: str = "", height: int = 300) -> go.Figure:
    fig = go.Figure(go.Pie(
        labels=labels, values=values,
        hole=0.55,
        marker=dict(colors=COLORS),
        textfont=dict(color=_theme()["text"]),
    ))
    fig.update_layout(**_base_layout(title, height))
    return fig


def horizontal_bar(df: pd.DataFrame, x: str, y: str, title: str = "", height: int = 300) -> go.Figure:
    fig = go.Figure(go.Bar(
        x=df[x], y=df[y],
        orientation="h",
        marker=dict(color=COLORS[:len(df)]),
        marker_line_width=0,
    ))
    fig.update_layout(**_base_layout(title, height))
    fig.update_yaxes(autorange="reversed")
    return fig


def scatter_plot(df: pd.DataFrame, x: str, y: str, color: str = None, size: str = None,
                 title: str = "", height: int = 400) -> go.Figure:
    t = _theme()
    kwargs = dict(x=df[x], y=df[y], mode="markers")
    if color and color in df.columns:
        kwargs["marker"] = dict(
            color=pd.factorize(df[color])[0],
            colorscale="Viridis",
            size=df[size] / df[size].max() * 20 if size and size in df.columns else 8,
            showscale=True,
        )
    fig = go.Figure(go.Scatter(**kwargs))
    fig.update_layout(**_base_layout(title, height))
    return fig


def gauge_chart(value: float, title: str = "", max_val: float = 100, height: int = 250) -> go.Figure:
    color = "#10b981" if value < 33 else "#f59e0b" if value < 66 else "#ef4444"
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title=dict(text=title, font=dict(color=_theme()["text"])),
        gauge=dict(
            axis=dict(range=[0, max_val], tickcolor=_theme()["text"]),
            bar=dict(color=color),
            bgcolor="rgba(0,0,0,0)",
            bordercolor=_theme()["grid"],
        ),
        number=dict(font=dict(color=_theme()["text"])),
    ))
    fig.update_layout(**_base_layout("", height))
    return fig
