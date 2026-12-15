from __future__ import annotations

import asyncio
from typing import Any

import pytest
from fastapi import HTTPException

from adineh import database
import adineh.main as main_module


class FakeResponse:
    def __init__(self, status_code: int, payload: Any):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


class FakeAsyncClient:
    def __init__(self, response: FakeResponse, capture: dict[str, Any]):
        self.response = response
        self.capture = capture

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def get(self, url, *, params, headers):
        self.capture.update({"url": url, "params": params, "headers": headers})
        return self.response


def test_fetch_engine_version_uses_exact_engine_and_semantic_version(monkeypatch):
    capture: dict[str, Any] = {}
    payload = [{
        "engine_id": "ration_lp_v163_preview",
        "semantic_version": "1.6.3+adapter.1",
        "approval_status": "test_passed",
        "code_commit": "a" * 40,
        "test_report_hash": "b" * 64,
    }]
    monkeypatch.setattr(database, "_admin_config", lambda: ("https://project.supabase.co", "service-key"))
    monkeypatch.setattr(
        database.httpx,
        "AsyncClient",
        lambda timeout: FakeAsyncClient(FakeResponse(200, payload), capture),
    )

    result = asyncio.run(database.fetch_engine_version("ration_lp_v163_preview", "1.6.3+adapter.1"))

    assert result == payload[0]
    assert capture["url"] == "https://project.supabase.co/rest/v1/engine_versions"
    assert capture["params"]["engine_id"] == "eq.ration_lp_v163_preview"
    assert capture["params"]["semantic_version"] == "eq.1.6.3+adapter.1"


def test_fetch_engine_version_returns_none_when_registry_row_is_absent(monkeypatch):
    monkeypatch.setattr(database, "_admin_config", lambda: ("https://project.supabase.co", "service-key"))
    monkeypatch.setattr(
        database.httpx,
        "AsyncClient",
        lambda timeout: FakeAsyncClient(FakeResponse(200, []), {}),
    )
    assert asyncio.run(database.fetch_engine_version("ration_lp", "0.10.3")) is None


def test_engine_version_preflight_fails_closed_when_unregistered(monkeypatch):
    async def missing(engine_id: str, semantic_version: str):
        return None

    monkeypatch.setattr(main_module, "fetch_engine_version", missing)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(main_module._ensure_engine_version_registered("ration_lp_v163_preview", "1.6.3+adapter.1"))
    assert exc.value.status_code == 503
    assert exc.value.detail["code"] == "ENGINE_VERSION_NOT_REGISTERED"


def test_engine_version_preflight_rejects_blocked_or_incomplete_evidence(monkeypatch):
    async def blocked(engine_id: str, semantic_version: str):
        return {
            "approval_status": "blocked",
            "code_commit": "a" * 40,
            "test_report_hash": "b" * 64,
        }

    monkeypatch.setattr(main_module, "fetch_engine_version", blocked)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(main_module._ensure_engine_version_registered("ration_lp", "0.10.3"))
    assert exc.value.status_code == 503
    assert exc.value.detail["code"] == "ENGINE_VERSION_NOT_RUNNABLE"

    async def missing_hash(engine_id: str, semantic_version: str):
        return {
            "approval_status": "test_passed",
            "code_commit": "a" * 40,
            "test_report_hash": None,
        }

    monkeypatch.setattr(main_module, "fetch_engine_version", missing_hash)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(main_module._ensure_engine_version_registered("ration_lp", "0.10.3"))
    assert exc.value.status_code == 503
    assert exc.value.detail["code"] == "ENGINE_VERSION_EVIDENCE_INCOMPLETE"
