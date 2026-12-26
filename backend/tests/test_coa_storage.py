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

    async def fake_attach(tenant, actor, lot, object_path, sha256, file_name, mime_type):
        captured.update({
            "tenant": tenant, "actor": actor, "lot": lot, "object_path": object_path,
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
        assert captured["actor"] == principal.user_id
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


def test_coa_metadata_attach_verifies_storage_bytes_and_mime(monkeypatch):
    import asyncio
    import hashlib

    from fastapi import HTTPException
    import pytest
    import adineh.database as database

    tenant_id, lot_id = str(uuid4()), str(uuid4())
    content = b"%PDF-1.7\\nverified-pdf-bytes"
    digest = hashlib.sha256(content).hexdigest()
    monkeypatch.setattr(database, "_admin_config", lambda: ("https://db.example", "sb_secret_unit_test_key"))

    class Response:
        def __init__(self, *, status_code=200, body=None, headers=None, rows=None):
            self.status_code = status_code
            self.content = body or b""
            self.headers = headers or {}
            self._rows = rows or []

        def json(self):
            return self._rows

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def get(self, url, *, headers):
            assert f"/storage/v1/object/ingredient-coa/{tenant_id}/{lot_id}/" in url
            return Response(body=content, headers={"content-type": "application/pdf"})

    async def fake_rpc(function_name, payload):
        assert function_name == "adineh_attach_coa_metadata"
        assert payload["p_actor_user_id"] == actor_id
        return {"coa_document_ref": payload["p_object_path"], "coa_sha256": payload["p_sha256"], "coa_review_status": "pending"}

    actor_id = str(uuid4())
    monkeypatch.setattr(database, "_rpc", fake_rpc)
    monkeypatch.setattr(database.httpx, "AsyncClient", lambda **_kwargs: Client())
    result = asyncio.run(database.attach_coa_metadata(
        tenant_id, actor_id, lot_id, f"{tenant_id}/{lot_id}/{digest}_COA.pdf",
        digest, "COA.pdf", "application/pdf",
    ))
    assert result["coa_sha256"] == digest

    with pytest.raises(HTTPException) as mismatch:
        asyncio.run(database.attach_coa_metadata(
            tenant_id, actor_id, lot_id, f"{tenant_id}/{lot_id}/{'0' * 64}_COA.pdf",
            "0" * 64, "COA.pdf", "application/pdf",
        ))
    assert mismatch.value.status_code == 422


def test_coa_metadata_attach_rejects_declared_pdf_with_non_pdf_signature(monkeypatch):
    import asyncio
    import hashlib

    from fastapi import HTTPException
    import pytest
    import adineh.database as database

    tenant_id, lot_id, actor_id = str(uuid4()), str(uuid4()), str(uuid4())
    content = b"this is not a PDF document"
    digest = hashlib.sha256(content).hexdigest()
    monkeypatch.setattr(database, "_admin_config", lambda: ("https://db.example", "sb_secret_unit_test_key"))

    class Response:
        status_code = 200
        headers = {"content-type": "application/pdf"}
        def __init__(self):
            self.content = content

    class Client:
        async def __aenter__(self): return self
        async def __aexit__(self, *_args): return None
        async def get(self, *_args, **_kwargs): return Response()

    async def unexpected_rpc(*_args, **_kwargs):
        raise AssertionError("Invalid file signature must be rejected before database mutation")

    monkeypatch.setattr(database, "_rpc", unexpected_rpc)
    monkeypatch.setattr(database.httpx, "AsyncClient", lambda **_kwargs: Client())

    with pytest.raises(HTTPException) as exc:
        asyncio.run(database.attach_coa_metadata(
            tenant_id, actor_id, lot_id, f"{tenant_id}/{lot_id}/{digest}_COA.pdf",
            digest, "COA.pdf", "application/pdf",
        ))
    assert exc.value.status_code == 422
    assert "signature" in exc.value.detail.lower()
