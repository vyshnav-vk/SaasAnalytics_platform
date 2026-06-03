"""
database/migrations/001_initial_schema.py
Run once to create all tables + seed enum types.
Usage: python database/migrations/001_initial_schema.py

Neon-safe: checks for existing enum types before creating, so safe to re-run.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from sqlalchemy import text
from database.connection import get_engine, Base
from database import models  # noqa — registers all models


ENUM_TYPES = [
    ("user_role",       "admin, analyst, viewer"),
    ("plan_type",       "free, starter, pro, enterprise"),
    ("sub_plan_type",   "free, starter, pro, enterprise"),
    ("customer_status", "active, churned, paused"),
    ("sub_status",      "active, cancelled, paused, trial"),
    ("billing_cycle",   "monthly, annual"),
    ("risk_level",      "low, medium, high, critical"),
]


def _ensure_enums(conn):
    """Create enum types only if they don't already exist (Neon-safe)."""
    for type_name, values in ENUM_TYPES:
        exists = conn.execute(
            text("SELECT 1 FROM pg_type WHERE typname = :n"),
            {"n": type_name},
        ).fetchone()
        if not exists:
            labels = ", ".join(f"'{v.strip()}'" for v in values.split(","))
            conn.execute(text(f"CREATE TYPE {type_name} AS ENUM ({labels})"))
            print(f"  + Created enum: {type_name}")
        else:
            print(f"  ✓ Enum exists: {type_name}")


def run():
    engine = get_engine()
    print("Ensuring enum types...")
    with engine.begin() as conn:
        _ensure_enums(conn)

    print("Creating tables (if not exist)...")
    # checkfirst=True → safe to re-run on Neon
    Base.metadata.create_all(bind=engine, checkfirst=True)
    print("✓ Schema ready.")


if __name__ == "__main__":
    run()
