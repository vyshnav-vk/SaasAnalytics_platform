"""
app/pages/overview.py
Executive overview — KPI cards + trend charts.
"""
import streamlit as st
import pandas as pd

from app.services.analytics_service import (
    get_kpi_summary, get_revenue_trend, get_customer_growth,
    get_plan_distribution, get_acquisition_channels,
)
from app.components.charts import line_chart, donut_chart, bar_chart, area_chart
from app.components.metric_cards import metric_card


def _fmt_currency(val: float) -> str:
    if val >= 1_000_000:
        return f"${val/1_000_000:.1f}M"
    if val >= 1_000:
        return f"${val/1_000:.1f}K"
    return f"${val:.0f}"


def show():
    st.title("📊 Executive Overview")
    st.caption("Real-time business metrics and trends")

    # ── Date range filter ─────────────────────────────────────────────────
    col_f1, col_f2, _ = st.columns([1, 1, 3])
    with col_f1:
        months = st.selectbox("Period", [3, 6, 12, 24], index=2, format_func=lambda x: f"Last {x} months")
    with col_f2:
        refresh = st.button("🔄 Refresh")

    if refresh:
        st.cache_data.clear()

    # ── KPI Cards ─────────────────────────────────────────────────────────
    try:
        kpi = get_kpi_summary()
        st.markdown("### Key Metrics")
        c1, c2, c3, c4, c5 = st.columns(5)
        with c1:
            metric_card("Monthly MRR", _fmt_currency(kpi["total_mrr"]),
                        delta="↑ from last month", delta_positive=True, icon="💰")
        with c2:
            metric_card("Annual ARR", _fmt_currency(kpi["arr"]),
                        icon="📈")
        with c3:
            metric_card("Active Customers", f"{int(kpi['active_customers']):,}",
                        delta="Growing", delta_positive=True, icon="👥")
        with c4:
            metric_card("Churn Rate", f"{kpi['churn_rate']}%",
                        delta_positive=kpi["churn_rate"] < 5, icon="📉",
                        help_text="< 5% healthy")
        with c5:
            metric_card("Avg LTV", _fmt_currency(kpi["avg_ltv"]),
                        icon="⭐")
    except Exception as e:
        st.error(f"DB error: {e}. Run seed script first.")
        st.info("Run: `python database/seeds/seed_demo_data.py`")
        return

    st.markdown("---")

    # ── Revenue + Growth row ──────────────────────────────────────────────
    st.markdown("### Revenue & Growth Trends")
    col_r, col_g = st.columns(2)

    with col_r:
        try:
            rev_df = get_revenue_trend(months)
            if not rev_df.empty:
                fig = line_chart(rev_df, "month", ["mrr", "new_mrr", "churned_mrr"],
                                 title="MRR Breakdown ($)")
                st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.warning(f"Revenue chart: {e}")

    with col_g:
        try:
            growth_df = get_customer_growth(months)
            if not growth_df.empty:
                fig = bar_chart(growth_df, "month", "new_customers",
                                title="New Customers / Month", color="#10b981")
                st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.warning(f"Growth chart: {e}")

    # ── Plan + Channel row ────────────────────────────────────────────────
    st.markdown("### Customer Segmentation")
    col_p, col_c = st.columns(2)

    with col_p:
        try:
            plan_df = get_plan_distribution()
            if not plan_df.empty:
                fig = donut_chart(plan_df["plan"].tolist(), plan_df["count"].tolist(),
                                  title="Plan Distribution")
                st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.warning(f"Plan chart: {e}")

    with col_c:
        try:
            ch_df = get_acquisition_channels()
            if not ch_df.empty:
                fig = bar_chart(ch_df, "channel", "customers",
                                title="Acquisition Channels", color="#6366f1")
                st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.warning(f"Channel chart: {e}")
