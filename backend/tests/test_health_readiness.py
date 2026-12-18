import pytest
from fastapi.testclient import TestClient

from adineh import main


def test_readiness_reports_supabase_dependency_ok(monkeypatch):
    async def fake_check_database_connection():
        return None

    monkeypatch.setattr(main, "check_database_connection", fake_check_database_connection)
    response = TestClient(main.app).get("/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["dependencies"] == {"supabase": "ok"}


def test_readiness_returns_unavailable_when_supabase_is_unreachable(monkeypatch):
    async def fake_check_database_connection():
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Supabase readiness check failed.")

    monkeypatch.setattr(main, "check_database_connection", fake_check_database_connection)
    response = TestClient(main.app).get("/ready")

    assert response.status_code == 503
    assert response.json()["detail"] == "Supabase readiness check failed."


def test_liveness_does_not_depend_on_supabase(monkeypatch):
    async def fail_database_connection():
        raise AssertionError("liveness must not call Supabase")

    monkeypatch.setattr(main, "check_database_connection", fail_database_connection)
    response = TestClient(main.app).get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
