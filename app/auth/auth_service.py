"""
app/auth/auth_service.py
Handles: password hash, JWT, Google OAuth flow
"""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import urlencode

import bcrypt
import jwt
import httpx

from config.settings import settings
from database.connection import get_db
from database.models import User, UserSession


# ─────────────────────────────────────────────────────────────────────────────
# Password helpers
# ─────────────────────────────────────────────────────────────────────────────

def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


# ─────────────────────────────────────────────────────────────────────────────
# JWT
# ─────────────────────────────────────────────────────────────────────────────

def create_jwt(user_id: str, email: str, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=settings.JWT_EXPIRE_HOURS),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_jwt(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


# ─────────────────────────────────────────────────────────────────────────────
# Normal login / register
# ─────────────────────────────────────────────────────────────────────────────

def register_user(email: str, password: str, full_name: str, role: str = "analyst") -> tuple[bool, str]:
    """Returns (success, message)."""
    with get_db() as db:
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            return False, "Email already registered."
        user = User(
            email=email,
            full_name=full_name,
            password_hash=hash_password(password),
            role=role,
        )
        db.add(user)
        db.commit()
        return True, "Registration successful."


def login_user(email: str, password: str) -> tuple[bool, Optional[str], Optional[dict]]:
    """Returns (success, jwt_token, user_info)."""
    with get_db() as db:
        user = db.query(User).filter(User.email == email, User.is_active == True).first()
        if not user or not user.password_hash:
            return False, None, None
        if not verify_password(password, user.password_hash):
            return False, None, None

        user.last_login = datetime.now(timezone.utc)
        db.commit()

        token = create_jwt(str(user.id), user.email, user.role)
        info = {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "avatar_url": user.avatar_url,
        }
        return True, token, info


# ─────────────────────────────────────────────────────────────────────────────
# Google OAuth
# ─────────────────────────────────────────────────────────────────────────────

def get_google_auth_url(state: str = "") -> str:
    """Build Google OAuth consent URL."""
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": settings.GOOGLE_SCOPE,
        "access_type": "offline",
        "state": state or secrets.token_urlsafe(16),
        "prompt": "select_account",
    }
    return f"{settings.GOOGLE_AUTH_URL}?{urlencode(params)}"


def exchange_google_code(code: str) -> Optional[dict]:
    """Exchange auth code → user info dict."""
    try:
        # Exchange code for tokens
        token_resp = httpx.post(
            settings.GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
            timeout=10,
        )
        token_resp.raise_for_status()
        tokens = token_resp.json()

        # Fetch user info
        user_resp = httpx.get(
            settings.GOOGLE_USERINFO_URL,
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
            timeout=10,
        )
        user_resp.raise_for_status()
        return user_resp.json()
    except Exception:
        return None


def login_or_register_google(google_user: dict) -> tuple[bool, Optional[str], Optional[dict]]:
    """Upsert Google user → return (success, jwt, user_info)."""
    with get_db() as db:
        user = db.query(User).filter(User.google_id == google_user["sub"]).first()
        if not user:
            # Check by email
            user = db.query(User).filter(User.email == google_user["email"]).first()
            if user:
                user.google_id = google_user["sub"]
                user.avatar_url = google_user.get("picture")
            else:
                user = User(
                    email=google_user["email"],
                    full_name=google_user.get("name", ""),
                    google_id=google_user["sub"],
                    avatar_url=google_user.get("picture"),
                    role="analyst",
                )
                db.add(user)

        user.last_login = datetime.now(timezone.utc)
        db.commit()
        db.refresh(user)

        token = create_jwt(str(user.id), user.email, user.role)
        info = {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "avatar_url": user.avatar_url,
        }
        return True, token, info
