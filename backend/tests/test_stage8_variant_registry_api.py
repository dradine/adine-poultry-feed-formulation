from fastapi.testclient import TestClient

from adineh import main
from adineh.main import app
from adineh.security import TenantPrincipal, require_tenant_context


TENANT = "00000000-0000-0000-0000-000000000001"
OWNER = "00000000-0000-0000-0000-000000000010"
REVIEWER = "00000000-0000-0000-0000-000000000011"
VARIANT = "00000000-0000-0000-0000-000000000080"
LOT = "00000000-0000-0000-0000-000000000081"
OPERATION = "00000000-0000-0000-0000-000000000090"


def principal(role="owner"):
    return TenantPrincipal(
        user_id=OWNER,
        tenant_id=TENANT,
        role=role,
        auth_mode="supabase_jwt",
    )


def provenance():
    return {
        "source_id": "COA-2026-001",
        "source_version": "1",
        "source_hash": "a" * 64,
        "locator": "COA/page-1",
        "evidence_class": "COA",
        "license_status": "unknown",
    }


def install_principal(monkeypatch, role="owner"):
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: principal(role))


def test_variant_create_route_uses_authenticated_tenant_actor_and_hashed_provenance(monkeypatch):
    install_principal(monkeypatch)
    seen = {}

    async def fake_create(**kwargs):
        seen.update(kwargs)
        return {"variant": {"variant_id": VARIANT, "approval_status": "draft"}, "idempotent_replay": False}

    monkeypatch.setattr(main, "create_ingredient_variant", fake_create)
    try:
        with TestClient(app) as client:
            response = client.post("/v1/inventory/variants", json={
                "operation_id": OPERATION,
                "ingredient_id": "MAIZE_GRAIN",
                "variant_code": "MAIZE_STD",
                "variant_name": "Standard maize",
                "specification": {"moisture_max_pct": 13.5},
                "source_provenance": provenance(),
            })
        assert response.status_code == 200, response.text
        assert seen["tenant_id"] == TENANT
        assert seen["actor_user_id"] == OWNER
        assert seen["operation_id"] == OPERATION
        assert seen["source_provenance"]["source_hash"] == "a" * 64
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)


def test_variant_create_rejects_inventory_role_without_authoring_permission(monkeypatch):
    install_principal(monkeypatch, "farm_manager")
    async def forbidden(**_kwargs):
        raise AssertionError("unauthorized role must not call the database")

    monkeypatch.setattr(main, "create_ingredient_variant", forbidden)
    try:
        with TestClient(app) as client:
            response = client.post("/v1/inventory/variants", json={
                "operation_id": OPERATION,
                "ingredient_id": "MAIZE_GRAIN",
                "variant_code": "MAIZE_STD",
                "variant_name": "Standard maize",
                "specification": {},
                "source_provenance": provenance(),
            })
        assert response.status_code == 403
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)


def test_reviewer_assignment_is_owner_only_and_tenant_scoped(monkeypatch):
    install_principal(monkeypatch, "owner")
    seen = {}

    async def fake_assign(**kwargs):
        seen.update(kwargs)
        return {"variant": {"variant_id": VARIANT, "reviewer_assigned_to": REVIEWER}}

    monkeypatch.setattr(main, "assign_ingredient_variant_reviewer", fake_assign)
    try:
        with TestClient(app) as client:
            response = client.post("/v1/inventory/variants/assign-reviewer", json={
                "variant_id": VARIANT,
                "reviewer_user_id": REVIEWER,
                "operation_id": OPERATION,
                "assignment_note": "Assign independent nutritionist for evidence review.",
            })
        assert response.status_code == 200, response.text
        assert seen["tenant_id"] == TENANT
        assert seen["actor_user_id"] == OWNER
        assert seen["reviewer_user_id"] == REVIEWER
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)


def test_reviewer_assignment_denies_non_owner(monkeypatch):
    install_principal(monkeypatch, "nutritionist")
    async def forbidden(**_kwargs):
        raise AssertionError("non-owner must not assign reviewers")

    monkeypatch.setattr(main, "assign_ingredient_variant_reviewer", forbidden)
    try:
        with TestClient(app) as client:
            response = client.post("/v1/inventory/variants/assign-reviewer", json={
                "variant_id": VARIANT,
                "reviewer_user_id": REVIEWER,
                "operation_id": OPERATION,
                "assignment_note": "Assign independent nutritionist for evidence review.",
            })
        assert response.status_code == 403
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)


def test_variant_review_uses_current_actor_not_client_supplied_actor(monkeypatch):
    install_principal(monkeypatch, "nutritionist")
    seen = {}

    async def fake_review(**kwargs):
        seen.update(kwargs)
        return {"variant": {"variant_id": VARIANT, "approval_status": "approved"}}

    monkeypatch.setattr(main, "review_ingredient_variant", fake_review)
    try:
        with TestClient(app) as client:
            response = client.post("/v1/inventory/variants/review", json={
                "variant_id": VARIANT,
                "operation_id": OPERATION,
                "decision": "approve",
                "review_note": "Independent review of evidence and specification.",
            })
        assert response.status_code == 200, response.text
        assert seen["tenant_id"] == TENANT
        assert seen["actor_user_id"] == OWNER
        assert seen["variant_id"] == VARIANT
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)


def test_variant_list_is_scoped_to_authenticated_tenant(monkeypatch):
    install_principal(monkeypatch, "farm_manager")
    seen = {}

    async def fake_list(**kwargs):
        seen.update(kwargs)
        return [{"variant_id": VARIANT, "approval_status": "draft"}]

    monkeypatch.setattr(main, "fetch_ingredient_variants", fake_list)
    try:
        with TestClient(app) as client:
            response = client.get("/v1/inventory/variants?ingredient_id=MAIZE_GRAIN")
        assert response.status_code == 200, response.text
        assert seen == {"tenant_id": TENANT, "ingredient_id": "MAIZE_GRAIN"}
    finally:
        app.dependency_overrides.pop(require_tenant_context, None)
