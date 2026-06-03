"""
database/migrations/002_alter_users_add_missing_cols.py

Adds columns that exist in the User model but may be missing from an
older `users` table created before the model was updated.

Safe to run multiple times — each ALTER is wrapped in a column-exists check.

Usage:
    python database/migrations/002_alter_users_add_missing_cols.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from database.connection import get_engine

ALTERS = [
    # (column_name, DDL fragment)
    ("password_hash",  "ALTER TABLE users ADD COLUMN password_hash  VARCHAR(255)"),
    ("google_id",      "ALTER TABLE users ADD COLUMN google_id       VARCHAR(255)"),
    ("avatar_url",     "ALTER TABLE users ADD COLUMN avatar_url      VARCHAR(500)"),
    ("role",           "ALTER TABLE users ADD COLUMN role            VARCHAR(50)  DEFAULT 'viewer'"),
    ("is_active",      "ALTER TABLE users ADD COLUMN is_active       BOOLEAN      DEFAULT TRUE"),
    ("last_login",     "ALTER TABLE users ADD COLUMN last_login      TIMESTAMPTZ"),
    ("updated_at",     "ALTER TABLE users ADD COLUMN updated_at      TIMESTAMPTZ"),
    # unique index on google_id (ignore if already exists)
]

UNIQUE_INDEXES = [
    ("users_google_id_key", "ALTER TABLE users ADD CONSTRAINT users_google_id_key UNIQUE (google_id)"),
]

def column_exists(conn, table: str, column: str) -> bool:
    result = conn.execute(
        __import__("sqlalchemy").text("""
            SELECT 1 FROM information_schema.columns
            WHERE table_name = :t AND column_name = :c
        """),
        {"t": table, "c": column},
    )
    return result.fetchone() is not None


def constraint_exists(conn, name: str) -> bool:
    result = conn.execute(
        __import__("sqlalchemy").text("""
            SELECT 1 FROM information_schema.table_constraints
            WHERE constraint_name = :n
        """),
        {"n": name},
    )
    return result.fetchone() is not None


def run():
    engine = get_engine()
    with engine.begin() as conn:
        for col, ddl in ALTERS:
            if not column_exists(conn, "users", col):
                print(f"  + Adding column: users.{col}")
                conn.execute(__import__("sqlalchemy").text(ddl))
            else:
                print(f"  ✓ Already exists: users.{col}")

        for name, ddl in UNIQUE_INDEXES:
            if not constraint_exists(conn, name):
                print(f"  + Adding constraint: {name}")
                try:
                    conn.execute(__import__("sqlalchemy").text(ddl))
                except Exception as e:
                    print(f"    (skipped: {e})")
            else:
                print(f"  ✓ Already exists: {name}")

    print("\n✅ Migration 002 complete.")


if __name__ == "__main__":
    run()
