"""
app/auth/login_page.py
Fixed:
  1. Google OAuth state stored in session_state (not regenerated every rerun)
  2. st.query_params["code"] is a string in Streamlit ≥1.30, handle both str and list
  3. Callback handled AFTER session init, before rendering, with early-return guard
  4. Auth URL only built when button is about to be rendered (avoids stale state)
"""
import streamlit as st

from app.auth.auth_service import (
    login_user, register_user,
    get_google_auth_url, exchange_google_code, login_or_register_google,
)
from config.settings import settings


def _init_session():
    defaults = {
        "authenticated": False,
        "token": None,
        "user": None,
        "oauth_state": None,
        "oauth_error": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _get_code_from_params() -> str | None:
    """
    st.query_params["code"] is a str in Streamlit ≥1.30.
    Older builds return a list. Handle both.
    """
    params = st.query_params
    code = params.get("code")
    if code is None:
        return None
    if isinstance(code, list):
        return code[0] if code else None
    return str(code)


def _handle_google_callback():
    """
    Process OAuth callback if ?code= is present in URL.
    Must run after _init_session(), before any UI rendering.
    """
    if st.session_state.get("authenticated"):
        return  # already logged in, nothing to do

    code = _get_code_from_params()
    if not code:
        return  # not a callback request

    with st.spinner("Signing in with Google…"):
        google_user = exchange_google_code(code)

    # Clear ?code= from URL regardless of outcome
    st.query_params.clear()

    if not google_user:
        st.session_state["oauth_error"] = (
            "Google authentication failed — could not fetch user info. "
            "Check GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET in .env."
        )
        return

    ok, token, user_info = login_or_register_google(google_user)
    if ok:
        st.session_state.authenticated = True
        st.session_state.token = token
        st.session_state.user = user_info
        st.session_state.oauth_state = None
        st.rerun()
    else:
        st.session_state["oauth_error"] = "Google login failed — please try again."


def _google_button():
    """
    Render the Google sign-in button.
    State is generated once and stored in session_state so it survives reruns.
    """
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        st.info(
            "💡 Add **GOOGLE_CLIENT_ID** and **GOOGLE_CLIENT_SECRET** to `.env` "
            "to enable Google Sign-In."
        )
        return

    # Generate state once per login session, not on every rerun
    if not st.session_state.get("oauth_state"):
        import secrets
        st.session_state["oauth_state"] = secrets.token_urlsafe(16)

    google_url = get_google_auth_url(state=st.session_state["oauth_state"])

    st.markdown(
        f"""
        <a href="{google_url}" target="_self" style="text-decoration:none;">
            <div style="
                display:flex; align-items:center; justify-content:center; gap:10px;
                border:1px solid #dadce0; border-radius:8px; padding:10px 16px;
                cursor:pointer; margin-bottom:1rem; font-weight:500;
                background:transparent;
            ">
                <svg width='20' height='20' viewBox='0 0 24 24'>
                    <path fill='#4285F4' d='M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z'/>
                    <path fill='#34A853' d='M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z'/>
                    <path fill='#FBBC05' d='M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z'/>
                    <path fill='#EA4335' d='M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z'/>
                </svg>
                Continue with Google
            </div>
        </a>
        """,
        unsafe_allow_html=True,
    )


def show_login_page() -> bool:
    _init_session()
    _handle_google_callback()  # process ?code= before any rendering

    if st.session_state.authenticated:
        return True

    col1, col2, col3 = st.columns([1, 1.6, 1])
    with col2:
        st.markdown(
            """
            <div style='text-align:center; padding:2rem 0 1rem 0;'>
                <h1 style='font-size:2rem; font-weight:700; margin-bottom:0.2rem;'>
                    📊 SaaS Analytics
                </h1>
                <p style='opacity:0.6; margin-top:0;'>Business Intelligence Platform</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Show OAuth error if any
        if st.session_state.get("oauth_error"):
            st.error(st.session_state["oauth_error"])
            st.session_state["oauth_error"] = None

        _google_button()

        st.markdown(
            "<div style='text-align:center;opacity:0.4;margin:8px 0;'>— or —</div>",
            unsafe_allow_html=True,
        )

        tab_login, tab_register = st.tabs(["Sign In", "Create Account"])

        with tab_login:
            with st.form("login_form"):
                email    = st.text_input("Email", placeholder="you@company.com")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button(
                    "Sign In", use_container_width=True, type="primary"
                )

            if submitted:
                if not email or not password:
                    st.error("Fill in email and password.")
                else:
                    ok, token, user_info = login_user(email, password)
                    if ok:
                        st.session_state.authenticated = True
                        st.session_state.token = token
                        st.session_state.user = user_info
                        st.rerun()
                    else:
                        st.error("Invalid credentials.")

            st.caption("Demo → admin@demo.com / admin123")

        with tab_register:
            with st.form("register_form"):
                reg_name  = st.text_input("Full Name")
                reg_email = st.text_input("Email", placeholder="you@company.com", key="reg_email")
                reg_pass  = st.text_input("Password", type="password", key="reg_pass")
                reg_pass2 = st.text_input("Confirm Password", type="password")
                reg_submit = st.form_submit_button(
                    "Create Account", use_container_width=True, type="primary"
                )

            if reg_submit:
                if not all([reg_name, reg_email, reg_pass]):
                    st.error("All fields required.")
                elif reg_pass != reg_pass2:
                    st.error("Passwords don't match.")
                elif len(reg_pass) < 8:
                    st.error("Password min 8 chars.")
                else:
                    ok, msg = register_user(reg_email, reg_pass, reg_name)
                    if ok:
                        st.success(f"{msg} Sign in now.")
                    else:
                        st.error(msg)

    return st.session_state.authenticated
