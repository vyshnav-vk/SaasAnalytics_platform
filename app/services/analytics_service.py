"""
app/services/analytics_service.py
All business analytics queries. Returns pandas DataFrames.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

import pandas as pd
from sqlalchemy import text

from database.connection import get_engine


def _exec(query: str, params: dict = None) -> pd.DataFrame:
    with get_engine().connect() as conn:
        return pd.read_sql_query(text(query), conn, params=params or {})


# ─────────────────────────────────────────────────────────────────────────────
# KPI Summary
# ─────────────────────────────────────────────────────────────────────────────

def get_kpi_summary() -> dict:
    df = _exec("""
        SELECT
            COUNT(*) FILTER (WHERE status = 'active')            AS active_customers,
            COUNT(*) FILTER (WHERE status = 'churned')           AS churned_customers,
            COUNT(*)                                              AS total_customers,
            COALESCE(SUM(mrr) FILTER (WHERE status='active'), 0) AS total_mrr,
            COALESCE(AVG(ltv) FILTER (WHERE status='active'), 0) AS avg_ltv
        FROM customers
    """)
    row = df.iloc[0].to_dict()

    total = row["total_customers"] or 1
    row["churn_rate"] = round((row["churned_customers"] / total) * 100, 2)
    row["arr"] = row["total_mrr"] * 12
    return row


def get_prev_period_kpi(days: int = 30) -> dict:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    df = _exec(
        """
        SELECT
            COUNT(*) FILTER (WHERE status='active' AND created_at < :cutoff)  AS active_customers,
            COALESCE(SUM(mrr) FILTER (WHERE status='active' AND created_at < :cutoff), 0) AS total_mrr
        FROM customers
        """,
        {"cutoff": cutoff},
    )
    return df.iloc[0].to_dict()


# ─────────────────────────────────────────────────────────────────────────────
# Revenue trends
# ─────────────────────────────────────────────────────────────────────────────

def get_revenue_trend(months: int = 12) -> pd.DataFrame:
    return _exec(
        """
        SELECT
            DATE_TRUNC('month', snapshot_date) AS month,
            ROUND(AVG(mrr)::numeric, 2)        AS mrr,
            ROUND(AVG(arr)::numeric, 2)        AS arr,
            ROUND(AVG(new_mrr)::numeric, 2)    AS new_mrr,
            ROUND(AVG(churned_mrr)::numeric, 2) AS churned_mrr,
            ROUND(AVG(expansion_mrr)::numeric, 2) AS expansion_mrr
        FROM revenue_snapshots
        WHERE snapshot_date >= NOW() - INTERVAL '1 month' * :months
        GROUP BY 1
        ORDER BY 1
        """,
        {"months": months},
    )


def get_mrr_breakdown() -> pd.DataFrame:
    """Latest MRR waterfall components."""
    return _exec("""
        SELECT new_mrr, churned_mrr, expansion_mrr, contraction_mrr
        FROM revenue_snapshots
        ORDER BY snapshot_date DESC
        LIMIT 1
    """)


# ─────────────────────────────────────────────────────────────────────────────
# Customer growth
# ─────────────────────────────────────────────────────────────────────────────

def get_customer_growth(months: int = 12) -> pd.DataFrame:
    return _exec(
        """
        SELECT
            DATE_TRUNC('month', created_at) AS month,
            COUNT(*)                        AS new_customers,
            COUNT(*) FILTER (WHERE status='churned') AS churned
        FROM customers
        WHERE created_at >= NOW() - INTERVAL '1 month' * :months
        GROUP BY 1
        ORDER BY 1
        """,
        {"months": months},
    )


def get_plan_distribution() -> pd.DataFrame:
    return _exec("""
        SELECT plan, COUNT(*) AS count, ROUND(SUM(mrr)::numeric, 2) AS mrr
        FROM customers
        WHERE status = 'active'
        GROUP BY plan
        ORDER BY mrr DESC
    """)


def get_acquisition_channels() -> pd.DataFrame:
    return _exec("""
        SELECT acquisition_channel AS channel,
               COUNT(*) AS customers,
               ROUND(AVG(ltv)::numeric, 2) AS avg_ltv
        FROM customers
        GROUP BY 1
        ORDER BY customers DESC
    """)


def get_geographic_distribution() -> pd.DataFrame:
    return _exec("""
        SELECT country,
               COUNT(*) AS customers,
               ROUND(SUM(mrr)::numeric, 2) AS mrr
        FROM customers
        WHERE status = 'active'
        GROUP BY country
        ORDER BY customers DESC
    """)


# ─────────────────────────────────────────────────────────────────────────────
# Retention & churn
# ─────────────────────────────────────────────────────────────────────────────

def get_monthly_churn_rate(months: int = 12) -> pd.DataFrame:
    return _exec(
        """
        SELECT
            DATE_TRUNC('month', snapshot_date) AS month,
            ROUND(
                (AVG(churned_customers)::numeric / NULLIF(AVG(active_customers), 0)) * 100,
                2
            ) AS churn_rate,
            AVG(active_customers)::int AS active_customers
        FROM revenue_snapshots
        WHERE snapshot_date >= NOW() - INTERVAL '1 month' * :months
        GROUP BY 1
        ORDER BY 1
        """,
        {"months": months},
    )


def get_cohort_retention() -> pd.DataFrame:
    """Monthly cohort retention matrix (simplified)."""
    return _exec("""
        WITH cohorts AS (
            SELECT
                DATE_TRUNC('month', created_at) AS cohort_month,
                id AS customer_id,
                created_at,
                churned_at
            FROM customers
        ),
        cohort_sizes AS (
            SELECT cohort_month, COUNT(*) AS cohort_size
            FROM cohorts
            GROUP BY cohort_month
        )
        SELECT
            c.cohort_month,
            cs.cohort_size,
            COUNT(*) FILTER (WHERE c.churned_at IS NULL OR
                c.churned_at > c.cohort_month + INTERVAL '1 month') AS retained_m1,
            COUNT(*) FILTER (WHERE c.churned_at IS NULL OR
                c.churned_at > c.cohort_month + INTERVAL '3 months') AS retained_m3,
            COUNT(*) FILTER (WHERE c.churned_at IS NULL OR
                c.churned_at > c.cohort_month + INTERVAL '6 months') AS retained_m6
        FROM cohorts c
        JOIN cohort_sizes cs ON c.cohort_month = cs.cohort_month
        GROUP BY c.cohort_month, cs.cohort_size
        ORDER BY c.cohort_month DESC
        LIMIT 12
    """)


# ─────────────────────────────────────────────────────────────────────────────
# Churn predictions
# ─────────────────────────────────────────────────────────────────────────────

def get_churn_risk_customers(limit: int = 50) -> pd.DataFrame:
    return _exec(
        """
        SELECT
            c.name, c.email, c.company, c.plan, c.mrr, c.country,
            cp.churn_probability, cp.risk_level, cp.predicted_at
        FROM churn_predictions cp
        JOIN customers c ON c.id = cp.customer_id
        WHERE c.status = 'active'
        ORDER BY cp.churn_probability DESC
        LIMIT :limit
        """,
        {"limit": limit},
    )


def get_churn_risk_summary() -> pd.DataFrame:
    return _exec("""
        SELECT
            risk_level,
            COUNT(*) AS count,
            ROUND(AVG(churn_probability)::numeric * 100, 1) AS avg_prob_pct
        FROM churn_predictions cp
        JOIN customers c ON c.id = cp.customer_id
        WHERE c.status = 'active'
        GROUP BY risk_level
        ORDER BY avg_prob_pct DESC
    """)


# ─────────────────────────────────────────────────────────────────────────────
# Customer table
# ─────────────────────────────────────────────────────────────────────────────

def get_customers_table(
    status: Optional[str] = None,
    plan: Optional[str] = None,
    limit: int = 100,
) -> pd.DataFrame:
    filters = []
    params: dict = {"limit": limit}
    if status:
        filters.append("c.status = :status")
        params["status"] = status
    if plan:
        filters.append("c.plan = :plan")
        params["plan"] = plan

    where = ("WHERE " + " AND ".join(filters)) if filters else ""

    return _exec(
        f"""
        SELECT
            c.name, c.email, c.company, c.country, c.plan, c.status,
            ROUND(c.mrr::numeric, 2) AS mrr,
            ROUND(c.ltv::numeric, 2) AS ltv,
            c.acquisition_channel, c.events,
            c.created_at::date AS joined,
            cp.risk_level AS churn_risk
        FROM customers c
        LEFT JOIN LATERAL (
            SELECT risk_level FROM churn_predictions
            WHERE customer_id = c.id
            ORDER BY predicted_at DESC LIMIT 1
        ) cp ON true
        {where}
        ORDER BY c.mrr DESC NULLS LAST
        LIMIT :limit
        """,
        params,
    )
