"""
app/pages/predictions.py
AI churn predictions — at-risk customers table + model metrics.
"""
import streamlit as st
import pandas as pd

from app.services.analytics_service import get_churn_risk_customers, get_churn_risk_summary
from app.services.ml_service import train_model, get_feature_importance
from app.components.charts import horizontal_bar, donut_chart, gauge_chart
from app.components.metric_cards import metric_card, risk_badge


def show():
    st.title("🤖 AI Churn Predictions")
    st.caption("Machine learning powered churn risk scores and at-risk customer identification")

    # ── Retrain section ───────────────────────────────────────────────────
    with st.expander("🔧 Model Management", expanded=False):
        st.markdown("**Retrain the churn prediction model** with latest data.")
        col_btn, col_info = st.columns([1, 3])
        with col_btn:
            if st.button("🚀 Train Model", type="primary"):
                with st.spinner("Training Gradient Boosting model..."):
                    try:
                        metrics = train_model()
                        st.success("Model trained + predictions updated!")
                        m1, m2, m3, m4 = st.columns(4)
                        with m1: metric_card("AUC-ROC", str(metrics["auc"]), icon="🎯")
                        with m2: metric_card("Accuracy", f"{metrics['accuracy']*100:.1f}%", icon="✅")
                        with m3: metric_card("Precision", f"{metrics['precision']*100:.1f}%", icon="🔍")
                        with m4: metric_card("Recall", f"{metrics['recall']*100:.1f}%", icon="📡")
                    except Exception as e:
                        st.error(f"Training failed: {e}")
        with col_info:
            st.info(
                "Model: Gradient Boosting Classifier\n"
                "Features: tenure, MRR, LTV, usage events, plan, channel, country\n"
                "Output: churn probability (0–1) + risk tier"
            )

    # ── Feature importance ────────────────────────────────────────────────
    st.markdown("### Feature Importance")
    try:
        fi_df = get_feature_importance()
        fig = horizontal_bar(fi_df, "Importance", "Feature",
                             title="Churn Predictor Importance", height=280)
        st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.error(str(e))

    # ── Risk overview ─────────────────────────────────────────────────────
    st.markdown("### Risk Tier Overview")
    try:
        risk_df = get_churn_risk_summary()
        if not risk_df.empty:
            col_d, col_g = st.columns(2)
            with col_d:
                fig = donut_chart(risk_df["risk_level"].tolist(), risk_df["count"].tolist(),
                                  title="Customers by Risk Tier")
                st.plotly_chart(fig, use_container_width=True)
            with col_g:
                critical_row = risk_df[risk_df["risk_level"] == "critical"]
                total_active = risk_df["count"].sum()
                critical_count = int(critical_row["count"].iloc[0]) if not critical_row.empty else 0
                pct = round((critical_count / max(total_active, 1)) * 100, 1)
                fig = gauge_chart(pct, "Critical Risk %", max_val=30, height=250)
                st.plotly_chart(fig, use_container_width=True)
    except Exception as e:
        st.error(str(e))

    # ── At-risk table ─────────────────────────────────────────────────────
    st.markdown("### High-Risk Customers")
    risk_level = st.selectbox("Min Risk Level", ["All", "medium", "high", "critical"])

    try:
        risk_customers = get_churn_risk_customers(limit=100)
        if not risk_customers.empty:
            if risk_level != "All":
                level_order = {"low": 0, "medium": 1, "high": 2, "critical": 3}
                min_level = level_order[risk_level]
                risk_customers = risk_customers[
                    risk_customers["risk_level"].map(level_order).fillna(0) >= min_level
                ]

            # Format probability as %
            risk_customers = risk_customers.copy()
            risk_customers["churn_prob_%"] = (risk_customers["churn_probability"] * 100).round(1)
            risk_customers["mrr_at_risk"] = risk_customers["mrr"].round(2)

            display_cols = ["name", "email", "company", "plan", "mrr_at_risk", "churn_prob_%", "risk_level", "country"]
            df_show = risk_customers[display_cols].copy()

            def color_row(val):
                colors = {
                    "low": "color: #10b981",
                    "medium": "color: #f59e0b",
                    "high": "color: #ef4444",
                    "critical": "color: #dc2626; font-weight: bold",
                }
                return colors.get(str(val).lower(), "")

            styled = df_show.style.applymap(color_row, subset=["risk_level"])
            st.dataframe(styled, use_container_width=True, hide_index=True, height=420)

            total_mrr_at_risk = risk_customers[
                risk_customers["risk_level"].isin(["high", "critical"])
            ]["mrr"].sum()
            st.warning(f"⚠️ MRR at risk (high + critical): **${total_mrr_at_risk:,.0f}/mo**")

            csv = df_show.to_csv(index=False)
            st.download_button("⬇️ Export At-Risk List", csv,
                               file_name="at_risk_customers.csv", mime="text/csv")
        else:
            st.info("No predictions found. Run model training first.")
    except Exception as e:
        st.error(f"Predictions table: {e}")
