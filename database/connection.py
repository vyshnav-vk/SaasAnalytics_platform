"""
database/connection.py
Fixed for Neon.tech:
- SSL required via connect_args (works even without ?sslmode= in URL)
- Singleton engine via st.cache_resource
- Raw psycopg2 helper also uses SSL
"""
from contextlib import contextmanager
from typing import Generator

import psycopg2
import psycopg2.extras
import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session, declarative_base

from config.settings import settings

Base = declarative_base()


@st.cache_resource
def _get_engine():
    """Singleton — created once per process, shared across all reruns."""
    # Neon requires SSL. Inject sslmode into URL if missing.
    db_url = settings.DATABASE_URL
    if "sslmode" not in db_url:
        sep = "&" if "?" in db_url else "?"
        db_url = f"{db_url}{sep}sslmode=require"

    return create_engine(
        db_url,
        pool_pre_ping=True,
        pool_size=3,        # Neon free tier: max 10 connections
        max_overflow=2,     # total max = 5, safe for free tier
        pool_recycle=300,   # recycle before Neon drops idle connections (~5 min)
        pool_timeout=30,
        pool_reset_on_return="rollback",
        echo=False,
        connect_args={
            "connect_timeout": 10,
            "sslmode": "require",   # Neon requires SSL
            "keepalives": 1,
            "keepalives_idle": 30,
            "keepalives_interval": 5,
            "keepalives_count": 3,
        },
    )


def get_engine():
    return _get_engine()


def _get_session_factory():
    return sessionmaker(autocommit=False, autoflush=False, bind=get_engine())


def SessionLocal():
    return _get_session_factory()()


@contextmanager
def get_db() -> Generator[Session, None, None]:
    """Yield SQLAlchemy session; commit on success, rollback on error."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# ── Raw psycopg2 (for complex analytics queries) ──────────────────────────────

def get_raw_connection():
    """Return psycopg2 connection with RealDictCursor. SSL required for Neon."""
    return psycopg2.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        dbname=settings.DB_NAME,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        cursor_factory=psycopg2.extras.RealDictCursor,
        connect_timeout=10,
        sslmode="require",  # Neon requires SSL
    )


@contextmanager
def raw_cursor():
    """Yield (conn, cursor); auto-commit or rollback."""
    conn = get_raw_connection()
    cur = conn.cursor()
    try:
        yield conn, cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def test_connection() -> bool:
    """Quick health-check."""
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
