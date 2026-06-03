"""
app/pages/revenue.py
Deep revenue analytics — MRR waterfall, ARR trend, plan revenue.
"""
import streamlit as st
import pandas as pd

from app.services.analytics_service import (
    get_revenue_trend, get_mrr_breakdown, get_plan_distribution,
    get_geographic_distribution,
)
from app.components.charts import (
    line_chart, waterfall_chart, donut_chart, bar_chart, horizontal_bar
)
from app.components.metric_cards import metric_card


def show():
    st.title("💰 Revenue Analytics")
    st.caption("MRR, ARR, expansion, and churn revenue breakdown")

    col1, col2 = st.columns([1, 4])
    with col1:
        months = st.selectbox("Period", [3, 6, 12, 24], index=2,
                              format_func=lambda x: f"{x}M")

    # ── ARR trend ────────────────────────────────────────────────────────
    st.markdown("### ARR / MRR Trend")
    try:
        rev_df = get_revenue_trend(months)
        if not rev_df.empty:
            fig = line_chart(rev_df, "month", ["mrr", "arr"],
                             title="Revenue Over Time ($)", height=380)
            st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.error(f"Revenue trend error: {e}")

    # ── MRR Waterfall + Expansion row ────────────────────────────────────
    st.markdown("### MRR Movement (Latest Period)")
    col_w, col_e = st.columns(2)
    with col_w:
        try:
            bd_df = get_mrr_breakdown()
            if not bd_df.empty:
                row = bd_df.iloc[0]
                labels = ["New MRR", "Expansion", "Contraction", "Churn"]
                values = [
                    row["new_mrr"],
                    row["expansion_mrr"],
                    -abs(row["contraction_mrr"]),
                    -abs(row["churned_mrr"]),
                ]
                fig = waterfall_chart(labels, values, title="MRR Waterfall ($)")
                st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(f"Waterfall: {e}")

    with col_e:
        try:
            plan_df = get_plan_distribution()
            if not plan_df.empty:
                fig = donut_chart(plan_df["plan"].tolist(), plan_df["mrr"].tolist(),
                                  title="MRR by Plan")
                st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(f"Plan MRR: {e}")

    # ── Plan MRR table ────────────────────────────────────────────────────
    st.markdown("### Plan Revenue Summary")
    try:
        plan_df = get_plan_distribution()
        if not plan_df.empty:
            plan_df["mrr_share"] = (plan_df["mrr"] / plan_df["mrr"].sum() * 100).round(1)
            plan_df.columns = ["Plan", "Customers", "MRR ($)", "MRR Share (%)"]
            st.dataframe(plan_df, use_container_width=True, hide_index=True)
    except Exception as e:
        st.error(str(e))

    # ── Geography ─────────────────────────────────────────────────────────
    st.markdown("### Revenue by Country")
    try:
        geo_df = get_geographic_distribution()
        if not geo_df.empty:
            fig = horizontal_bar(geo_df.head(10), "mrr", "country",
                                 title="Top 10 Countries by MRR")
            st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.error(str(e))
