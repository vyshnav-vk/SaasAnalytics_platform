"""
app/pages/settings.py
App settings — DB health, user management, config overview.
"""
import streamlit as st
from database.connection import test_connection
from config.settings import settings


def show():
    st.title("⚙️ Settings")
    st.caption("System configuration and administration")

    user = st.session_state.get("user", {})
    role = user.get("role", "viewer")

    # ── DB Health ─────────────────────────────────────────────────────────
    st.markdown("### Database")
    with st.spinner("Checking connection..."):
        db_ok = test_connection()

    if db_ok:
        st.success("✅ PostgreSQL connected")
    else:
        st.error("❌ Database unreachable — check .env settings")

    with st.expander("Connection Details"):
        st.code(f"""
Host:     {settings.DB_HOST}:{settings.DB_PORT}
Database: {settings.DB_NAME}
User:     {settings.DB_USER}
URL:      {settings.DATABASE_URL[:40]}...
        """)

    # ── Google OAuth status ───────────────────────────────────────────────
    st.markdown("### Google OAuth")
    if settings.GOOGLE_CLIENT_ID:
        st.success(f"✅ Configured (Client ID: ...{settings.GOOGLE_CLIENT_ID[-8:]})")
    else:
        st.warning("⚠️ Not configured — set GOOGLE_CLIENT_ID + GOOGLE_CLIENT_SECRET in .env")
        with st.expander("Setup Guide"):
            st.markdown("""
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create project → APIs & Services → Credentials
3. Create OAuth 2.0 Client ID (Web application)
4. Add `http://localhost:8501` to Authorized redirect URIs
5. Copy Client ID + Secret to `.env`
            """)

    # ── App Info ──────────────────────────────────────────────────────────
    st.markdown("### Application")
    st.info(f"""
**App:** {settings.APP_NAME}  
**Environment:** {settings.APP_ENV}  
**Debug:** {settings.DEBUG}  
    """)

    # ── Admin: user management hint ───────────────────────────────────────
    if role == "admin":
        st.markdown("### Administration")
        st.markdown("**Demo credentials:**")
        st.code("admin@demo.com / admin123\nanalyst@demo.com / analyst123")

        with st.expander("🌱 Re-seed Demo Data"):
            st.warning("This will REPLACE existing data with fresh demo data.")
            if st.button("Re-seed Database", type="primary"):
                try:
                    import subprocess, sys
                    result = subprocess.run(
                        [sys.executable, "database/seeds/seed_demo_data.py"],
                        capture_output=True, text=True, timeout=60,
                    )
                    if result.returncode == 0:
                        st.success("Seed complete!")
                    else:
                        st.error(f"Seed failed:\n{result.stderr}")
                except Exception as e:
                    st.error(f"Error: {e}")
    else:
        st.info("Admin access required for user management.")
