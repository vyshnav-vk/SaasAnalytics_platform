"""
database/models.py
SQLAlchemy ORM models
"""
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey,
    Integer, String, Text, Enum as SAEnum, UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from database.connection import Base

# ─────────────────────────────────────────────────────────────────────────────
# Users
# ─────────────────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255))
    password_hash = Column(String(255))            # NULL for OAuth users
    google_id = Column(String(255), unique=True)   # NULL for normal users
    avatar_url = Column(String(500))
    role = Column(SAEnum("admin", "analyst", "viewer", name="user_role"), default="viewer")
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    token_hash = Column(String(255), unique=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="sessions")


# ─────────────────────────────────────────────────────────────────────────────
# Customers / Subscriptions
# ─────────────────────────────────────────────────────────────────────────────

class Customer(Base):
    __tablename__ = "customers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    company = Column(String(255))
    country = Column(String(100))
    plan = Column(SAEnum("free", "starter", "pro", "enterprise", name="plan_type"), default="free")
    status = Column(SAEnum("active", "churned", "paused", name="customer_status"), default="active")
    mrr = Column(Float, default=0.0)               # monthly recurring revenue
    ltv = Column(Float, default=0.0)               # lifetime value
    acquisition_channel = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    churned_at = Column(DateTime(timezone=True))

    subscriptions = relationship("Subscription", back_populates="customer")
    events = Column(Integer, default=0)            # total product events


class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    plan = Column(SAEnum("free", "starter", "pro", "enterprise", name="sub_plan_type"), nullable=False)
    status = Column(SAEnum("active", "cancelled", "paused", "trial", name="sub_status"), default="active")
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="USD")
    billing_cycle = Column(SAEnum("monthly", "annual", name="billing_cycle"), default="monthly")
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    ended_at = Column(DateTime(timezone=True))
    trial_ends_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    customer = relationship("Customer", back_populates="subscriptions")


# ─────────────────────────────────────────────────────────────────────────────
# Revenue / MRR snapshots
# ─────────────────────────────────────────────────────────────────────────────

class RevenueSnapshot(Base):
    __tablename__ = "revenue_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    snapshot_date = Column(DateTime(timezone=True), nullable=False, index=True)
    mrr = Column(Float, default=0.0)
    arr = Column(Float, default=0.0)
    new_mrr = Column(Float, default=0.0)
    churned_mrr = Column(Float, default=0.0)
    expansion_mrr = Column(Float, default=0.0)
    contraction_mrr = Column(Float, default=0.0)
    total_customers = Column(Integer, default=0)
    active_customers = Column(Integer, default=0)
    new_customers = Column(Integer, default=0)
    churned_customers = Column(Integer, default=0)


# ─────────────────────────────────────────────────────────────────────────────
# Product events / Usage
# ─────────────────────────────────────────────────────────────────────────────

class ProductEvent(Base):
    __tablename__ = "product_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True)
    event_type = Column(String(100), nullable=False, index=True)
    event_date = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    properties = Column(Text)    # JSON string


# ─────────────────────────────────────────────────────────────────────────────
# Churn predictions
# ─────────────────────────────────────────────────────────────────────────────

class ChurnPrediction(Base):
    __tablename__ = "churn_predictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True)
    churn_probability = Column(Float, nullable=False)
    risk_level = Column(SAEnum("low", "medium", "high", "critical", name="risk_level"), nullable=False)
    predicted_at = Column(DateTime(timezone=True), server_default=func.now())
    model_version = Column(String(50), default="v1")
    features_snapshot = Column(Text)  # JSON of features used
