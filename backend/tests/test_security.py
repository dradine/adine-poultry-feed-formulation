from __future__ import annotations

import asyncio
import time
from uuid import uuid4

import jwt
import pytest
from fastapi import HTTPException

from adineh import security


def _token(secret: str, user_id: str) -> str:
    issuer = "https://example.supabase.co/auth/v1"
    return jwt.encode(
        {
            "sub": user_id,
            "aud": "authenticated",
            "iss": issuer,
            "role": "authenticated",
            "exp": int(time.time()) + 120,
        },
        secret,
        algorithm="HS256",
    )


def test_supabase_hs256_token_is_verified(monkeypatch):
    user_id = str(uuid4())
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "test-only-signing-secret-with-32-bytes-minimum")
    claims = security.verify_supabase_access_token(_token("test-only-signing-secret-with-32-bytes-minimum", user_id))
    assert claims["sub"] == user_id
    assert claims["role"] == "authenticated"


def test_supabase_token_rejects_bad_signature(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", "correct-test-signing-secret-with-32-bytes")
    token = _token("wrong-test-signing-secret-with-32-bytes", str(uuid4()))
    with pytest.raises(HTTPException) as exc:
        security.verify_supabase_access_token(token)
    assert exc.value.status_code == 401


def test_production_requires_bearer_token_and_tenant(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    with pytest.raises(HTTPException) as missing_token:
        asyncio.run(security.require_tenant_context(None, str(uuid4()), None))
    assert missing_token.value.status_code == 401

    token = "Bearer not-a-token"
    with pytest.raises(HTTPException) as missing_tenant:
        asyncio.run(security.require_tenant_context(token, None, None))
    assert missing_tenant.value.status_code == 400


def test_production_tenant_membership_is_checked_with_user_token(monkeypatch):
    user_id = str(uuid4())
    tenant_id = str(uuid4())
    secret = "test-only-signing-secret-with-32-bytes-minimum"
    token = _token(secret, user_id)
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test")

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return [{"role": "nutritionist"}]

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def get(self, url, *, params, headers):
            assert url == "https://example.supabase.co/rest/v1/tenant_memberships"
            assert params["tenant_id"] == f"eq.{tenant_id}"
            assert params["user_id"] == f"eq.{user_id}"
            assert headers["Authorization"] == f"Bearer {token}"
            assert headers["apikey"] == "sb_publishable_test"
            return FakeResponse()

    monkeypatch.setattr(security.httpx, "AsyncClient", lambda **_kwargs: FakeClient())
    principal = asyncio.run(
        security.require_tenant_context(
            authorization=f"Bearer {token}",
            x_tenant_id=tenant_id,
            x_api_key=None,
        )
    )
    assert principal.user_id == user_id
    assert principal.tenant_id == tenant_id
    assert principal.role == "nutritionist"
    assert principal.auth_mode == "supabase_jwt"


def test_production_rejects_non_member(monkeypatch):
    user_id = str(uuid4())
    tenant_id = str(uuid4())
    secret = "test-only-signing-secret-with-32-bytes-minimum"
    token = _token(secret, user_id)
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test")

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return []

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def get(self, *_args, **_kwargs):
            return FakeResponse()

    monkeypatch.setattr(security.httpx, "AsyncClient", lambda **_kwargs: FakeClient())
    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            security.require_tenant_context(
                authorization=f"Bearer {token}",
                x_tenant_id=tenant_id,
                x_api_key=None,
            )
        )
    assert exc.value.status_code == 403


def test_development_api_key_never_falls_back_to_a_public_default(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("API_KEY", raising=False)
    with pytest.raises(HTTPException) as exc:
        security.require_api_key("dev-only-change-me")
    assert exc.value.status_code == 503
