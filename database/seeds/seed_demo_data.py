"""
database/seeds/seed_demo_data.py
Generates realistic demo data for dev/demo environments.
Usage: python database/seeds/seed_demo_data.py

Neon-safe: skips seeding if data already exists.
"""
import sys, os, json, random
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import bcrypt
from database.connection import get_db, get_engine, Base
from database import models

random.seed(42)

PLANS = ["free", "starter", "pro", "enterprise"]
PLAN_MRR = {"free": 0, "starter": 29, "pro": 99, "enterprise": 499}
CHANNELS = ["organic", "paid_search", "referral", "social", "direct", "partner"]
COUNTRIES = ["US", "UK", "IN", "DE", "FR", "CA", "AU", "BR", "SG", "JP"]
EVENTS = ["login", "feature_used", "api_call", "export", "invite_sent", "dashboard_view"]


def random_date(start_days_ago: int, end_days_ago: int = 0) -> datetime:
    days = random.randint(end_days_ago, start_days_ago)
    return datetime.now(timezone.utc) - timedelta(days=days)


def run():
    # Use get_db() context manager — not SessionLocal() directly
    with get_db() as db:
        # Skip if already seeded
        if db.query(models.Customer).count() > 0:
            print("Data already exists — skipping seed.")
            return

        print("Seeding users...")
        admin = models.User(
            email="admin@demo.com",
            full_name="Admin User",
            password_hash=bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode(),
            role="admin",
            is_active=True,
        )
        db.add(admin)

        analyst = models.User(
            email="analyst@demo.com",
            full_name="Analyst User",
            password_hash=bcrypt.hashpw(b"analyst123", bcrypt.gensalt()).decode(),
            role="analyst",
            is_active=True,
        )
        db.add(analyst)
        db.flush()

        print("Seeding customers + subscriptions...")
        customers = []
        for i in range(300):
            plan = random.choices(PLANS, weights=[40, 30, 20, 10])[0]
            status = random.choices(["active", "churned", "paused"], weights=[75, 20, 5])[0]
            created = random_date(730, 7)
            churned_at = None
            if status == "churned":
                churned_at = created + timedelta(days=random.randint(30, 365))

            c = models.Customer(
                name=f"Customer {i+1}",
                email=f"customer{i+1}@example.com",
                company=f"Company {i+1}",
                country=random.choice(COUNTRIES),
                plan=plan,
                status=status,
                mrr=PLAN_MRR[plan] * random.uniform(0.9, 1.1),
                ltv=PLAN_MRR[plan] * random.randint(6, 36),
                acquisition_channel=random.choice(CHANNELS),
                created_at=created,
                churned_at=churned_at,
                events=random.randint(10, 5000),
            )
            db.add(c)
            customers.append(c)

        db.flush()

        print("Seeding subscriptions...")
        for c in customers:
            sub = models.Subscription(
                customer_id=c.id,
                plan=c.plan,
                status="active" if c.status == "active" else "cancelled",
                amount=PLAN_MRR[c.plan],
                billing_cycle=random.choice(["monthly", "annual"]),
                started_at=c.created_at,
                ended_at=c.churned_at,
            )
            db.add(sub)

        print("Seeding revenue snapshots (24 months)...")
        base_mrr = 15000
        for month_offset in range(24, 0, -1):
            snap_date = datetime.now(timezone.utc) - timedelta(days=month_offset * 30)
            growth = 1 + random.uniform(0.03, 0.08)
            base_mrr *= growth
            snap = models.RevenueSnapshot(
                snapshot_date=snap_date,
                mrr=round(base_mrr, 2),
                arr=round(base_mrr * 12, 2),
                new_mrr=round(base_mrr * random.uniform(0.08, 0.15), 2),
                churned_mrr=round(base_mrr * random.uniform(0.01, 0.05), 2),
                expansion_mrr=round(base_mrr * random.uniform(0.02, 0.06), 2),
                contraction_mrr=round(base_mrr * random.uniform(0.005, 0.02), 2),
                total_customers=int(200 + month_offset * 4 + random.randint(-5, 5)),
                active_customers=int(150 + month_offset * 3),
                new_customers=random.randint(8, 25),
                churned_customers=random.randint(1, 8),
            )
            db.add(snap)

        print("Seeding product events...")
        for c in random.sample(customers, min(100, len(customers))):
            for _ in range(random.randint(5, 50)):
                evt = models.ProductEvent(
                    customer_id=c.id,
                    event_type=random.choice(EVENTS),
                    event_date=random_date(90),
                    properties=json.dumps({"session_id": random.randint(1000, 9999)}),
                )
                db.add(evt)

        print("Seeding churn predictions...")
        for c in customers:
            if c.status == "active":
                prob = random.uniform(0.01, 0.95)
                if prob < 0.25:   risk = "low"
                elif prob < 0.5:  risk = "medium"
                elif prob < 0.75: risk = "high"
                else:             risk = "critical"
                pred = models.ChurnPrediction(
                    customer_id=c.id,
                    churn_probability=round(prob, 4),
                    risk_level=risk,
                )
                db.add(pred)

        db.commit()
        print("✓ Seed complete.")


if __name__ == "__main__":
    Base.metadata.create_all(bind=get_engine(), checkfirst=True)
    run()
