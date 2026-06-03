# 📊 SaaS Business Analytics & Prediction Platform

Streamlit-based business intelligence platform for SaaS companies. Tracks user growth, subscriptions, revenue, retention, and predicts churn using ML.

---

## Features

| Module | Description |
|---|---|
| **Auth** | Email/password + Google OAuth login, JWT sessions, role-based access |
| **Overview** | Executive KPI dashboard — MRR, ARR, active customers, churn rate |
| **Revenue** | MRR waterfall, ARR trend, expansion/contraction breakdown by plan |
| **Customers** | Filterable customer directory with LTV, MRR, acquisition channel |
| **Churn Analysis** | Monthly churn rate, cohort retention heatmap, risk breakdown |
| **AI Predictions** | GBM-based churn probability scores, at-risk customer identification |
| **Settings** | DB health, OAuth status, admin tools |

---

## Tech Stack

- **Frontend:** Streamlit + Plotly (adaptive light/dark theme)
- **Backend:** Python, SQLAlchemy ORM + raw psycopg2
- **Database:** PostgreSQL
- **ML:** scikit-learn Gradient Boosting Classifier
- **Auth:** bcrypt + PyJWT + Google OAuth 2.0

---

## Project Structure

```
saas-analytics/
├── main.py                         # Streamlit entrypoint
├── requirements.txt
├── setup.py                        # First-run setup script
├── .env.example                    # Config template
├── .streamlit/
│   └── config.toml                 # Streamlit theme + server config
├── assets/
│   └── style.css                   # Adaptive CSS overrides
├── config/
│   └── settings.py                 # Centralized config (loads .env)
├── database/
│   ├── connection.py               # SQLAlchemy engine + psycopg2 helpers
│   ├── models.py                   # ORM models: User, Customer, Subscription...
│   ├── migrations/
│   │   └── 001_initial_schema.py   # Schema creation
│   └── seeds/
│       └── seed_demo_data.py       # 300 customers + 24mo revenue data
├── app/
│   ├── auth/
│   │   ├── auth_service.py         # Password, JWT, Google OAuth logic
│   │   └── login_page.py           # Streamlit login/register UI
│   ├── services/
│   │   ├── analytics_service.py    # All SQL analytics queries → DataFrames
│   │   └── ml_service.py           # Churn ML model: train + predict
│   ├── components/
│   │   ├── charts.py               # Plotly chart factory (theme-aware)
│   │   ├── metric_cards.py         # Styled KPI cards
│   │   └── sidebar.py              # Navigation sidebar
│   └── pages/
│       ├── overview.py             # Executive dashboard
│       ├── revenue.py              # Revenue analytics
│       ├── customers.py            # Customer explorer
│       ├── churn.py                # Churn analysis
│       ├── predictions.py          # AI predictions
│       └── settings.py            # Settings & admin
```

---

## Quick Start

### 1. Prerequisites

- Python 3.10+
- PostgreSQL 14+

### 2. Setup

```bash
git clone <repo>
cd saas-analytics

# Create virtualenv
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Run setup wizard
python setup.py
```

The setup wizard will:
1. Copy `.env.example` → `.env`
2. Install all dependencies
3. Create PostgreSQL schema
4. Optionally seed 300 demo customers + 24 months of revenue data

### 3. Configure `.env`

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=saas_analytics
DB_USER=postgres
DB_PASSWORD=your_password

SECRET_KEY=your_secret_key_here

# Optional — for Google OAuth
GOOGLE_CLIENT_ID=your_client_id
GOOGLE_CLIENT_SECRET=your_client_secret
GOOGLE_REDIRECT_URI=http://localhost:8501
```

### 4. Run

```bash
streamlit run main.py
```

Open http://localhost:8501

---

## Demo Credentials

| Email | Password | Role |
|---|---|---|
| admin@demo.com | admin123 | Admin |
| analyst@demo.com | analyst123 | Analyst |

---

## Google OAuth Setup

1. Open [Google Cloud Console](https://console.cloud.google.com/)
2. Create project → APIs & Services → Credentials
3. Create **OAuth 2.0 Client ID** (Web application)
4. Add `http://localhost:8501` to Authorized redirect URIs
5. Copy Client ID + Secret to `.env`

---

## Dark/Light Theme

Theme auto-detects from device settings via Streamlit's `prefers-color-scheme`. To force a theme, edit `.streamlit/config.toml`:

```toml
[theme]
base = "dark"   # or "light"
```

All Plotly charts and metric cards use CSS variables and adapt automatically.

---

## Running ML Predictions

1. Log in as admin
2. Navigate to **AI Predictions**
3. Click **Train Model** — trains GBM classifier on existing customer data
4. Predictions are saved to `churn_predictions` table and shown in the table below

---

## Manual DB Commands

```bash
# Create schema only
python database/migrations/001_initial_schema.py

# Seed demo data
python database/seeds/seed_demo_data.py
```
