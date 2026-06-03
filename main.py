"""
main.py — SaaS Analytics Platform
Entry: streamlit run main.py
"""
import os
import sys
import importlib.util

sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st

st.set_page_config(
    page_title="SaaS Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={"Get Help": None, "Report a bug": None,
                "About": "SaaS Business Analytics & Prediction Platform v1.0"},
)

_css_path = os.path.join(os.path.dirname(__file__), "assets", "style.css")
if os.path.exists(_css_path):
    with open(_css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ── DB schema auto-migration (runs once per process) ─────────────────────────
def _load_and_run(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod  = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.run()

@st.cache_resource
def _run_migrations():
    base = os.path.dirname(__file__)
    # 001 — CREATE all tables + enums (idempotent, safe to re-run)
    try:
        _load_and_run(
            "migration_001",
            os.path.join(base, "database", "migrations", "001_initial_schema.py"),
        )
    except Exception as e:
        print(f"[migration 001 warning] {e}")

    # 002 — ALTER users table for missing columns
    try:
        _load_and_run(
            "migration_002",
            os.path.join(base, "database", "migrations", "002_alter_users_add_missing_cols.py"),
        )
    except Exception as e:
        print(f"[migration 002 warning] {e}")

    # Auto-seed demo data if DB is empty
    try:
        from database.seeds.seed_demo_data import run as seed_run
        seed_run()
    except Exception as e:
        print(f"[seed warning] {e}")

_run_migrations()

# ── Auth guard ────────────────────────────────────────────────────────────────
from app.auth.login_page import show_login_page

authenticated = show_login_page()
if not authenticated:
    st.stop()

# ── Sidebar + routing ─────────────────────────────────────────────────────────
from app.components.sidebar import show_sidebar
from app.pages import overview, revenue, customers, churn, predictions, settings

page = show_sidebar()

ROUTES = {
    "overview":    overview.show,
    "revenue":     revenue.show,
    "customers":   customers.show,
    "churn":       churn.show,
    "predictions": predictions.show,
    "settings":    settings.show,
}

ROUTES.get(page, overview.show)()
