from __future__ import annotations

import hmac
import os
from dataclasses import dataclass
from functools import lru_cache
from uuid import UUID

import httpx
import jwt
from fastapi import Header, HTTPException, status
from jwt import PyJWKClient
from jwt.exceptions import PyJWTError


@dataclass(frozen=True)
class TenantPrincipal:
    user_id: str | None
    tenant_id: str | None
    role: str
    auth_mode: str


def require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")):
    """Development-only API-key guard retained for local engine tests."""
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


@lru_cache(maxsize=4)
def _jwks_client(issuer: str) -> PyJWKClient:
    return PyJWKClient(f"{issuer}/.well-known/jwks.json", cache_jwk_set=True, lifespan=300)


def verify_supabase_access_token(token: str) -> dict:
    """Verify a Supabase access token; never trust decoded claims before signature verification."""
    supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")
    if not supabase_url:
        raise HTTPException(status_code=503, detail="SUPABASE_URL is not configured")

    issuer = f"{supabase_url}/auth/v1"
    try:
        header = jwt.get_unverified_header(token)
        algorithm = header.get("alg")
        if algorithm == "HS256":
            secret = os.getenv("SUPABASE_JWT_SECRET")
            if not secret:
                raise HTTPException(status_code=503, detail="SUPABASE_JWT_SECRET is required for HS256 tokens")
            signing_key = secret
        elif algorithm in {"ES256", "RS256"}:
            signing_key = _jwks_client(issuer).get_signing_key_from_jwt(token).key
        else:
            raise HTTPException(status_code=401, detail="Unsupported JWT signing algorithm")

        claims = jwt.decode(
            token,
            signing_key,
            algorithms=[algorithm],
            audience="authenticated",
            issuer=issuer,
            leeway=30,
            options={"require": ["exp", "sub", "iss", "aud"]},
        )
        UUID(str(claims["sub"]))
        if claims.get("role") != "authenticated":
            raise HTTPException(status_code=401, detail="Token is not an authenticated user session")
        return claims
    except HTTPException:
        raise
    except (PyJWTError, ValueError, KeyError) as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired Supabase access token") from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Unable to verify Supabase signing key") from exc


async def require_tenant_context(
    authorization: str | None = Header(default=None, alias="Authorization"),
    x_tenant_id: str | None = Header(default=None, alias="X-Tenant-ID"),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> TenantPrincipal:
    """Resolve a signed-in Supabase user and verify membership in the requested tenant.

    Local development keeps the explicit API-key path; every non-development environment
    requires a verified Supabase JWT and a membership row visible under that user's RLS.
    """
    app_env = os.getenv("APP_ENV", "development").lower()
    if app_env in {"development", "test"}:
        require_api_key(x_api_key)
        if x_tenant_id:
            try:
                UUID(x_tenant_id)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail="X-Tenant-ID must be a UUID") from exc
        return TenantPrincipal(
            user_id=None,
            tenant_id=x_tenant_id,
            role="developer",
            auth_mode="development_api_key",
        )

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer access token is required")
    if not x_tenant_id:
        raise HTTPException(status_code=400, detail="X-Tenant-ID is required")

    try:
        tenant_id = str(UUID(x_tenant_id))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="X-Tenant-ID must be a UUID") from exc

    claims = verify_supabase_access_token(authorization[7:].strip())
    user_id = str(UUID(str(claims["sub"])))
    supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")
    publishable_key = os.getenv("SUPABASE_PUBLISHABLE_KEY") or os.getenv("SUPABASE_ANON_KEY")
    if not publishable_key:
        raise HTTPException(status_code=503, detail="SUPABASE_PUBLISHABLE_KEY is not configured")

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(
                f"{supabase_url}/rest/v1/tenant_memberships",
                params={
                    "select": "role",
                    "tenant_id": f"eq.{tenant_id}",
                    "user_id": f"eq.{user_id}",
                    "is_active": "eq.true",
                    "limit": "1",
                },
                headers={
                    "apikey": publishable_key,
                    "Authorization": f"Bearer {authorization[7:].strip()}",
                },
            )
        if response.status_code != 200:
            raise HTTPException(status_code=503, detail="Tenant membership could not be verified")
        rows = response.json()
        if not isinstance(rows, list) or not rows:
            raise HTTPException(status_code=403, detail="User is not an active member of this workspace")
        role = str(rows[0].get("role", ""))
        if role not in {"owner", "nutritionist", "lab_technician", "farm_manager", "viewer"}:
            raise HTTPException(status_code=403, detail="Workspace role is invalid")
        return TenantPrincipal(user_id=user_id, tenant_id=tenant_id, role=role, auth_mode="supabase_jwt")
    except HTTPException:
        raise
    except (httpx.HTTPError, ValueError, TypeError) as exc:
        raise HTTPException(status_code=503, detail="Tenant membership service is unavailable") from exc
