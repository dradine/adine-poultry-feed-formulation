from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

import adineh.main as main_module
from adineh.security import TenantPrincipal, require_tenant_context


def test_coa_path_is_content_addressed_and_tenant_scoped(monkeypatch):
    tenant_id = str(uuid4())
    lot_id = str(uuid4())
    digest = "a" * 64
    principal = TenantPrincipal(
        user_id=str(uuid4()), tenant_id=tenant_id,
        role="nutritionist", auth_mode="supabase_jwt",
    )
    captured = {}

    async def fake_attach(tenant, lot, object_path, sha256, file_name, mime_type):
        captured.update({
            "tenant": tenant, "lot": lot, "object_path": object_path,
            "sha256": sha256, "file_name": file_name, "mime_type": mime_type,
        })
        return {
            "coa_document_ref": object_path,
            "coa_sha256": sha256,
            "coa_review_status": "pending",
        }

    monkeypatch.setattr(main_module, "attach_coa_metadata", fake_attach)
    main_module.app.dependency_overrides[require_tenant_context] = lambda: principal
    client = TestClient(main_module.app)
    try:
        payload = {
            "object_path": f"{tenant_id}/{lot_id}/{digest}_COA_report.pdf",
            "sha256": digest,
            "file_name": "COA report.pdf",
            "mime_type": "application/pdf",
        }
        response = client.post(f"/v1/ingredients/lots/{lot_id}/coa", json=payload)
        assert response.status_code == 200
        assert captured["tenant"] == tenant_id
        assert captured["lot"] == lot_id
        assert captured["object_path"] == payload["object_path"]
    finally:
        main_module.app.dependency_overrides.pop(require_tenant_context, None)


def test_coa_path_rejects_wrong_hash_or_cross_tenant_reference(monkeypatch):
    tenant_id = str(uuid4())
    lot_id = str(uuid4())
    principal = TenantPrincipal(
        user_id=str(uuid4()), tenant_id=tenant_id,
        role="nutritionist", auth_mode="supabase_jwt",
    )
    async def unexpected_attach(*_args, **_kwargs):
        raise AssertionError("Invalid COA path must be rejected before database access")

    monkeypatch.setattr(main_module, "attach_coa_metadata", unexpected_attach)
    main_module.app.dependency_overrides[require_tenant_context] = lambda: principal
    client = TestClient(main_module.app)
    try:
        payload = {
            "object_path": f"{uuid4()}/{lot_id}/{'b' * 64}_COA.pdf",
            "sha256": "a" * 64,
            "file_name": "COA.pdf",
            "mime_type": "application/pdf",
        }
        response = client.post(f"/v1/ingredients/lots/{lot_id}/coa", json=payload)
        assert response.status_code == 422
    finally:
        main_module.app.dependency_overrides.pop(require_tenant_context, None)
