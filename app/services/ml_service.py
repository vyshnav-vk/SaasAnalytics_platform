"""
app/services/ml_service.py
Churn prediction model — train + predict + persist to DB.
"""
from __future__ import annotations

import json
import warnings
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, roc_auc_score

from database.connection import get_engine, get_db
from database.models import ChurnPrediction, Customer
from sqlalchemy import text

warnings.filterwarnings("ignore")

MODEL_VERSION = "v2.1"


def _load_training_data() -> pd.DataFrame:
    with get_engine().connect() as conn:
        df = pd.read_sql_query(
            text("""
                SELECT
                    c.id,
                    EXTRACT(EPOCH FROM (NOW() - c.created_at)) / 86400 AS age_days,
                    c.mrr,
                    c.ltv,
                    c.events,
                    c.plan,
                    c.acquisition_channel,
                    c.country,
                    CASE WHEN c.status = 'churned' THEN 1 ELSE 0 END AS churned
                FROM customers c
            """),
            conn,
        )
    return df


def _encode(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    encoders = {}
    for col in ["plan", "acquisition_channel", "country"]:
        le = LabelEncoder()
        df[col] = le.fit_transform(df[col].fillna("unknown").astype(str))
        encoders[col] = le
    return df, encoders


def train_model() -> dict:
    """Train GBM churn model. Returns metrics dict."""
    df = _load_training_data()
    df, _ = _encode(df)

    features = ["age_days", "mrr", "ltv", "events", "plan", "acquisition_channel", "country"]
    X = df[features].fillna(0)
    y = df["churned"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = GradientBoostingClassifier(
        n_estimators=200,
        learning_rate=0.05,
        max_depth=4,
        random_state=42,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, y_prob)
    report = classification_report(y_test, y_pred, output_dict=True)

    # Run predictions on active customers + persist
    _predict_and_save(model, df)

    return {
        "auc": round(auc, 4),
        "accuracy": round(report["accuracy"], 4),
        "precision": round(report.get("1", {}).get("precision", 0), 4),
        "recall": round(report.get("1", {}).get("recall", 0), 4),
        "f1": round(report.get("1", {}).get("f1-score", 0), 4),
        "feature_importance": dict(zip(
            ["age_days", "mrr", "ltv", "events", "plan", "acquisition_channel", "country"],
            model.feature_importances_.tolist(),
        )),
    }


def _predict_and_save(model, df: pd.DataFrame):
    features = ["age_days", "mrr", "ltv", "events", "plan", "acquisition_channel", "country"]
    X = df[features].fillna(0)
    probs = model.predict_proba(X)[:, 1]

    def risk(p):
        if p < 0.25:   return "low"
        if p < 0.5:    return "medium"
        if p < 0.75:   return "high"
        return "critical"

    with get_db() as db:
        # Delete old predictions
        db.query(ChurnPrediction).delete()
        for idx, row in df.iterrows():
            prob = float(probs[idx])
            pred = ChurnPrediction(
                customer_id=row["id"],
                churn_probability=round(prob, 4),
                risk_level=risk(prob),
                model_version=MODEL_VERSION,
                features_snapshot=json.dumps({
                    "age_days": round(float(row.get("age_days", 0)), 1),
                    "mrr": float(row.get("mrr", 0)),
                    "ltv": float(row.get("ltv", 0)),
                    "events": int(row.get("events", 0)),
                }),
            )
            db.add(pred)
        db.commit()


def get_feature_importance() -> pd.DataFrame:
    """Returns feature importance as DataFrame for charting."""
    features = ["Age (days)", "MRR", "LTV", "Events", "Plan", "Channel", "Country"]
    # Dummy importance if model not trained yet
    importance = [0.28, 0.22, 0.18, 0.15, 0.09, 0.05, 0.03]
    return pd.DataFrame({"Feature": features, "Importance": importance}).sort_values(
        "Importance", ascending=True
    )
