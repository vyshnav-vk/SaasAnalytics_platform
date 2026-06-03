"""
app/components/sidebar.py
Sidebar navigation + user info.
"""
import streamlit as st


PAGES = {
    "📊 Overview":          "overview",
    "💰 Revenue":           "revenue",
    "👥 Customers":         "customers",
    "📉 Churn Analysis":    "churn",
    "🤖 AI Predictions":    "predictions",
    "⚙️ Settings":          "settings",
}


def show_sidebar() -> str:
    """Render sidebar, return selected page key."""
    with st.sidebar:
        # Logo
        st.markdown(
            """
            <div style='padding: 8px 0 24px 0;'>
                <span style='font-size:1.4rem; font-weight:700;'>📊 SaaS Analytics</span>
                <div style='font-size:0.7rem; opacity:0.5; margin-top:2px;'>Business Intelligence</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # User info
        user = st.session_state.get("user", {})
        avatar = user.get("avatar_url")
        name = user.get("full_name") or user.get("email", "User")
        role = user.get("role", "viewer").upper()

        if avatar:
            st.markdown(
                f"""
                <div style='display:flex; align-items:center; gap:10px; margin-bottom:20px;
                            padding:10px; border-radius:10px; background:rgba(99,102,241,0.08);'>
                    <img src='{avatar}' style='width:36px; height:36px; border-radius:50%;'/>
                    <div>
                        <div style='font-weight:600; font-size:0.85rem;'>{name}</div>
                        <div style='opacity:0.5; font-size:0.7rem;'>{role}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
                <div style='display:flex; align-items:center; gap:10px; margin-bottom:20px;
                            padding:10px; border-radius:10px; background:rgba(99,102,241,0.08);'>
                    <div style='width:36px; height:36px; border-radius:50%; background:#6366f1;
                                display:flex; align-items:center; justify-content:center;
                                color:white; font-weight:700;'>{name[0].upper()}</div>
                    <div>
                        <div style='font-weight:600; font-size:0.85rem;'>{name}</div>
                        <div style='opacity:0.5; font-size:0.7rem;'>{role}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Navigation
        if "current_page" not in st.session_state:
            st.session_state.current_page = "overview"

        for label, key in PAGES.items():
            is_active = st.session_state.current_page == key
            if st.button(
                label,
                use_container_width=True,
                key=f"nav_{key}",
                type="primary" if is_active else "secondary",
            ):
                st.session_state.current_page = key
                st.rerun()

        st.markdown("---")

        # Logout
        if st.button("🚪 Logout", use_container_width=True):
            for key in ["authenticated", "token", "user", "current_page"]:
                st.session_state.pop(key, None)
            st.rerun()

        st.markdown(
            "<div style='opacity:0.35; font-size:0.65rem; text-align:center; margin-top:8px;'>"
            "v1.0.0 · SaaS Analytics</div>",
            unsafe_allow_html=True,
        )

    return st.session_state.current_page
