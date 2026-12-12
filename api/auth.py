"""
api/auth.py — Supabase JWT Authorization & Auth Helpers
=======================================================
Verifies Supabase Bearer JWTs against the configured Supabase Auth service,
caches valid tokens briefly to minimize latency, and provides FastAPI
dependencies for authenticated users and admin role enforcement.
"""

import hashlib
import os
import re
import time
from typing import Any, Dict, Optional, Tuple

import requests
from fastapi import Depends, Header, HTTPException, status

_CONFIG_JS_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "web", "config.js")
_TOKEN_CACHE: Dict[str, Tuple[float, Dict[str, Any]]] = {}
_TOKEN_CACHE_TTL_SECONDS = 60.0


def _load_supabase_settings() -> Tuple[str, str]:
    """Load SUPABASE_URL and SUPABASE_KEY from env, falling back to web/config.js."""
    url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    key = os.getenv("SUPABASE_KEY", "").strip()

    if (not url or not key) and os.path.exists(_CONFIG_JS_PATH):
        try:
            with open(_CONFIG_JS_PATH, "r", encoding="utf-8") as f:
                content = f.read()
            if not url:
                m_url = re.search(r"SUPABASE_URL\s*:\s*['\"]([^'\"]+)['\"]", content)
                if m_url:
                    url = m_url.group(1).strip().rstrip("/")
            if not key:
                m_key = re.search(r"SUPABASE_KEY\s*:\s*['\"]([^'\"]+)['\"]", content)
                if m_key:
                    key = m_key.group(1).strip()
        except Exception:
            pass

    return url, key


def get_admin_emails() -> list[str]:
    """Return lowercase list of admin emails from env or default."""
    raw = os.getenv("ADMIN_EMAILS", "admin@example.com")
    return [e.strip().lower() for e in raw.split(",") if e.strip()]


def is_admin_user(user: Optional[Dict[str, Any]]) -> bool:
    """Return True if the verified user's email is in ADMIN_EMAILS."""
    if not user:
        return False
    email = (user.get("email") or "").strip().lower()
    return bool(email and email in get_admin_emails())


def _cache_key(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def invalidate_token_cache(token: str) -> None:
    """Remove a token from the in-memory verification cache (e.g. on logout)."""
    _TOKEN_CACHE.pop(_cache_key(token), None)


def verify_supabase_token(token: str) -> Dict[str, Any]:
    """
    Verify a Supabase access JWT by querying Supabase Auth (/auth/v1/user).
    Returns the verified user dict on success, or raises HTTPException(401/503).
    """
    if not token or not token.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    key_hash = _cache_key(token)
    now = time.time()
    cached = _TOKEN_CACHE.get(key_hash)
    if cached and (now - cached[0]) < _TOKEN_CACHE_TTL_SECONDS:
        return cached[1]

    supabase_url, supabase_key = _load_supabase_settings()
    if not supabase_url or not supabase_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is not configured.",
        )

    try:
        resp = requests.get(
            f"{supabase_url}/auth/v1/user",
            headers={
                "Authorization": f"Bearer {token}",
                "apikey": supabase_key,
            },
            timeout=8,
        )
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Authentication verification failed: {exc}",
        )

    if resp.status_code == 200:
        user_data = resp.json()
        _TOKEN_CACHE[key_hash] = (now, user_data)
        return user_data

    if resp.status_code in (401, 403):
        _TOKEN_CACHE.pop(key_hash, None)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def extract_bearer_token(authorization: Optional[str]) -> str:
    """Extract the JWT from an 'Authorization: Bearer <token>' header."""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Authorization header format. Expected 'Bearer <token>'.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return parts[1].strip()


async def get_current_user(authorization: Optional[str] = Header(None)) -> Dict[str, Any]:
    """FastAPI dependency that enforces a valid Supabase Bearer JWT."""
    token = extract_bearer_token(authorization)
    return verify_supabase_token(token)


async def require_admin(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """FastAPI dependency that enforces an authenticated admin user."""
    if not is_admin_user(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required.",
        )
    return user


def supabase_login(email: str, password: str) -> Dict[str, Any]:
    """Authenticate email/password via Supabase Auth REST API."""
    supabase_url, supabase_key = _load_supabase_settings()
    if not supabase_url or not supabase_key:
        raise HTTPException(status_code=503, detail="Authentication service is not configured.")

    resp = requests.post(
        f"{supabase_url}/auth/v1/token?grant_type=password",
        headers={"apikey": supabase_key, "Content-Type": "application/json"},
        json={"email": email, "password": password},
        timeout=10,
    )
    data = resp.json() if resp.content else {}
    if resp.status_code != 200:
        msg = data.get("error_description") or data.get("msg") or "Invalid login credentials."
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=msg)
    return data


def supabase_signup(email: str, password: str) -> Dict[str, Any]:
    """Register a new user via Supabase Auth REST API."""
    supabase_url, supabase_key = _load_supabase_settings()
    if not supabase_url or not supabase_key:
        raise HTTPException(status_code=503, detail="Authentication service is not configured.")

    resp = requests.post(
        f"{supabase_url}/auth/v1/signup",
        headers={"apikey": supabase_key, "Content-Type": "application/json"},
        json={"email": email, "password": password},
        timeout=10,
    )
    data = resp.json() if resp.content else {}
    if resp.status_code not in (200, 201):
        msg = data.get("error_description") or data.get("msg") or "Signup failed."
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)
    return data


def supabase_logout(token: str) -> None:
    """Revoke a user's session via Supabase Auth REST API and clear local cache."""
    invalidate_token_cache(token)
    supabase_url, supabase_key = _load_supabase_settings()
    if not supabase_url or not supabase_key:
        return
    try:
        requests.post(
            f"{supabase_url}/auth/v1/logout",
            headers={"Authorization": f"Bearer {token}", "apikey": supabase_key},
            timeout=8,
        )
    except requests.RequestException:
        pass
