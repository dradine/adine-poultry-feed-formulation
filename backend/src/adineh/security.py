from __future__ import annotations

import hmac
import os
from fastapi import Header, HTTPException, status


def require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")):
    """Internal API-key guard for staging. Replace/augment with Supabase JWT verification before public launch."""
    expected = os.getenv("API_KEY")
    app_env = os.getenv("APP_ENV", "development")
    if not expected:
        if app_env == "development":
            expected = "dev-only-change-me"
        else:
            raise HTTPException(status_code=503, detail="API authentication is not configured")
    if not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
    if app_env == "production" and expected == "dev-only-change-me":
        raise HTTPException(status_code=503, detail="Development API key is forbidden in production")
