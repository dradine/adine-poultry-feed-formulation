from fastapi.testclient import TestClient

from adineh import main
from adineh.auth import TenantPrincipal


def _principal():
    return TenantPrincipal(user_id="user-1", tenant_id="tenant-1", role="owner")


def test_iran_research_bank_api_requires_tenant_context_and_returns_summary(monkeypatch):
    main.app.dependency_overrides[main.require_tenant_context] = _principal
    try:
        response = TestClient(main.app).get("/v1/research/iran-ingredient-bank/summary")
    finally:
        main.app.dependency_overrides.pop(main.require_tenant_context, None)
    assert response.status_code == 200
    assert response.json()["variants"] == 41
    assert response.json()["observations"] == 449
    assert response.json()["production_eligible"] is False


def test_iran_research_bank_api_filters_observations(monkeypatch):
    main.app.dependency_overrides[main.require_tenant_context] = _principal
    try:
        response = TestClient(main.app).get(
            "/v1/research/iran-ingredient-bank/observations",
            params={"ingredient_id": "MAIZE_GRAIN", "limit": 500},
        )
    finally:
        main.app.dependency_overrides.pop(main.require_tenant_context, None)
    assert response.status_code == 200
    assert response.json()["items"]
    assert all(row["ingredient_id"] == "MAIZE_GRAIN" for row in response.json()["items"])
