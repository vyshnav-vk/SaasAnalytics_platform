"""
app/pages/churn.py
Churn analytics — rate trend, cohort retention, risk breakdown.
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from app.services.analytics_service import (
    get_monthly_churn_rate, get_cohort_retention, get_churn_risk_summary,
)
from app.components.charts import line_chart, bar_chart, gauge_chart
from app.components.metric_cards import metric_card


def _cohort_heatmap(df: pd.DataFrame) -> go.Figure:
    """Render cohort retention as heatmap."""
    if df.empty:
        return go.Figure()

    months_labels = df["cohort_month"].astype(str).str[:7].tolist()
    z_vals, text_vals = [], []
    for _, row in df.iterrows():
        size = row["cohort_size"] or 1
        m1 = round((row["retained_m1"] / size) * 100, 1)
        m3 = round((row["retained_m3"] / size) * 100, 1)
        m6 = round((row["retained_m6"] / size) * 100, 1)
        z_vals.append([100, m1, m3, m6])
        text_vals.append([f"100%", f"{m1}%", f"{m3}%", f"{m6}%"])

    from app.components.charts import _theme
    t = _theme()

    fig = go.Figure(go.Heatmap(
        z=z_vals,
        x=["Month 0", "Month 1", "Month 3", "Month 6"],
        y=months_labels,
        text=text_vals,
        texttemplate="%{text}",
        colorscale="RdYlGn",
        zmin=0, zmax=100,
        showscale=True,
    ))
    fig.update_layout(
        title="Cohort Retention Heatmap (%)",
        height=420,
        paper_bgcolor=t["paper"],
        plot_bgcolor=t["bg"],
        font=dict(color=t["text"]),
        margin=dict(l=10, r=10, t=40, b=10),
    )
    return fig


def show():
    st.title("📉 Churn Analysis")
    st.caption("Retention metrics, churn trends, and cohort analysis")

    col_f, _ = st.columns([1, 4])
    with col_f:
        months = st.selectbox("Period", [3, 6, 12, 24], index=2,
                              format_func=lambda x: f"{x}M")

    # ── Churn rate trend ──────────────────────────────────────────────────
    st.markdown("### Monthly Churn Rate")
    try:
        churn_df = get_monthly_churn_rate(months)
        if not churn_df.empty:
            avg_churn = churn_df["churn_rate"].mean()
            c1, c2, c3 = st.columns([1, 1, 2])
            with c1:
                metric_card("Avg Monthly Churn", f"{avg_churn:.2f}%",
                            delta_positive=avg_churn < 5, icon="📉")
            with c2:
                latest = churn_df.iloc[-1]["churn_rate"]
                metric_card("Latest Month", f"{latest:.2f}%",
                            delta_positive=latest < 5, icon="📅")
            with c3:
                fig = gauge_chart(avg_churn, "Churn Rate %", max_val=20, height=180)
                st.plotly_chart(fig, use_container_width=True)

            fig = line_chart(churn_df, "month", ["churn_rate"],
                             title="Churn Rate Over Time (%)", height=300)
            st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.error(f"Churn trend: {e}")

    # ── Risk summary ──────────────────────────────────────────────────────
    st.markdown("### Churn Risk Distribution")
    try:
        risk_df = get_churn_risk_summary()
        if not risk_df.empty:
            cols = st.columns(len(risk_df))
            risk_colors = {"low": "🟢", "medium": "🟡", "high": "🔴", "critical": "⚫"}
            for i, (_, row) in enumerate(risk_df.iterrows()):
                with cols[i]:
                    metric_card(
                        row["risk_level"].upper(),
                        str(int(row["count"])),
                        f"Avg {row['avg_prob_pct']}% prob",
                        delta_positive=row["risk_level"] in ["low", "medium"],
                        icon=risk_colors.get(row["risk_level"], "⚪"),
                    )
    except Exception as e:
        st.error(str(e))

    # ── Cohort heatmap ────────────────────────────────────────────────────
    st.markdown("### Cohort Retention")
    try:
        cohort_df = get_cohort_retention()
        if not cohort_df.empty:
            fig = _cohort_heatmap(cohort_df)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Not enough cohort data yet.")
    except Exception as e:
        st.error(f"Cohort: {e}")
