"""
app/pages/customers.py
Customer explorer — filterable table + segmentation charts.
"""
import streamlit as st
import pandas as pd

from app.services.analytics_service import (
    get_customers_table, get_plan_distribution,
    get_acquisition_channels, get_geographic_distribution,
)
from app.components.charts import bar_chart, donut_chart, horizontal_bar
from app.components.metric_cards import risk_badge


def show():
    st.title("👥 Customer Analytics")
    st.caption("Explore, filter, and analyze your customer base")

    # ── Filters ───────────────────────────────────────────────────────────
    f1, f2, f3 = st.columns(3)
    with f1:
        status_filter = st.selectbox("Status", ["All", "active", "churned", "paused"])
    with f2:
        plan_filter = st.selectbox("Plan", ["All", "free", "starter", "pro", "enterprise"])
    with f3:
        limit = st.slider("Max rows", 25, 500, 100, step=25)

    status = None if status_filter == "All" else status_filter
    plan = None if plan_filter == "All" else plan_filter

    # ── Segmentation ──────────────────────────────────────────────────────
    st.markdown("### Segmentation")
    seg1, seg2 = st.columns(2)
    with seg1:
        try:
            plan_df = get_plan_distribution()
            if not plan_df.empty:
                fig = donut_chart(plan_df["plan"].tolist(), plan_df["count"].tolist(),
                                  title="Customers by Plan")
                st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(str(e))

    with seg2:
        try:
            ch_df = get_acquisition_channels()
            if not ch_df.empty:
                fig = bar_chart(ch_df, "channel", "avg_ltv",
                                title="Average LTV by Channel ($)", color="#8b5cf6")
                st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(str(e))

    # ── Customer Table ────────────────────────────────────────────────────
    st.markdown("### Customer Directory")
    try:
        df = get_customers_table(status=status, plan=plan, limit=limit)
        if df.empty:
            st.info("No customers match filters.")
        else:
            # Style churn risk
            def color_risk(val):
                colors = {
                    "low":      "color: #10b981",
                    "medium":   "color: #f59e0b",
                    "high":     "color: #ef4444",
                    "critical": "color: #7c2d12; font-weight:bold",
                }
                return colors.get(str(val).lower(), "")

            styled = df.style.applymap(color_risk, subset=["churn_risk"])

            st.dataframe(styled, use_container_width=True, hide_index=True, height=450)
            st.caption(f"Showing {len(df)} customers")

            # Export
            csv = df.to_csv(index=False)
            st.download_button(
                "⬇️ Export CSV", csv,
                file_name="customers.csv", mime="text/csv",
            )
    except Exception as e:
        st.error(f"Customer table error: {e}")
