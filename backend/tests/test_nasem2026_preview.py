from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import adineh.main as main_module
from adineh.main import app
from adineh.security import TenantPrincipal, require_tenant_context
from adineh.nasem2026_preview import (
    preview_table14_1,
    preview_table14_2,
    preview_table14_3,
    preview_table14_5,
)
from adineh.v1_1_vendor import extract_v1_1_bundle, verify_v1_1_engine


@pytest.fixture()
def v1_1_data_dir(tmp_path, monkeypatch):
    backend_root = Path(__file__).resolve().parents[1]
    archive = backend_root / "vendor" / "Adineh_Internal_Research_Engine_v1_1_Patched.zip"
    package_root = extract_v1_1_bundle(archive, tmp_path / "vendor")
    monkeypatch.syspath_prepend(str(package_root / "src"))
    verify_v1_1_engine(package_root)
    return package_root / "data" / "nasem2026"


def test_v1_1_vendor_bundle_hash_and_nasem_engine_self_check(v1_1_data_dir):
    record = preview_table14_1(1, "male", data_dir=v1_1_data_dir)
    assert record["status"] == "DRAFT_SOURCE_PREVIEW"
    assert record["preview_only"] is True
    assert record["operational_use_allowed"] is False
    assert record["approval_status"] == "draft"
    assert record["license_status"] == "unknown"
    assert record["source_record"]["source_id"] == "NASEM2026_TABLE14_1"
    assert record["source_record"]["age_day"] == 1
    assert record["source_record"]["sex"] == "male"


def test_nasem_table14_2_ratio_is_kept_as_ratio_not_converted(v1_1_data_dir):
    record = preview_table14_2("Methionine", data_dir=v1_1_data_dir)
    source = record["source_record"]
    assert source["source_id"] == "NASEM2026_TABLE14_2"
    assert source["unit"] == "ratio"
    assert source["basis"] == "SID AA / SID Lys"


def test_nasem_table14_3_blocks_female_inference(v1_1_data_dir):
    with pytest.raises(ValueError, match="male Ross/Cobb"):
        preview_table14_3("Methionine", 600, "female", data_dir=v1_1_data_dir)


def test_nasem_table14_5_returns_empirical_minimum_and_blocks_guidance(v1_1_data_dir):
    empirical = preview_table14_5("Vitamin D", 500, data_dir=v1_1_data_dir)
    assert empirical["source_record"]["confidence_class"] == "Empirical_Minimum"
    with pytest.raises(ValueError, match="Cell excluded by evidence policy"):
        preview_table14_5("Vitamin A", 4000, data_dir=v1_1_data_dir)


def test_nasem_research_preview_routes_require_verified_workspace():
    client = TestClient(app)
    response = client.get("/v1/research/nasem2026/table14-1?age_day=1&sex=male")
    assert response.status_code == 401


def test_nasem_research_preview_is_restricted_to_owner_and_nutritionist(monkeypatch):
    viewer = TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000001",
        tenant_id="00000000-0000-0000-0000-000000000002",
        role="viewer",
        auth_mode="supabase_jwt",
    )
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: viewer)
    client = TestClient(app)
    response = client.get("/v1/research/nasem2026/table14-1?age_day=1&sex=male")
    assert response.status_code == 403


def test_nasem_research_preview_allows_owner_but_stays_preview_only(monkeypatch):
    owner = TenantPrincipal(
        user_id="00000000-0000-0000-0000-000000000001",
        tenant_id="00000000-0000-0000-0000-000000000002",
        role="owner",
        auth_mode="supabase_jwt",
    )
    monkeypatch.setitem(app.dependency_overrides, require_tenant_context, lambda: owner)
    monkeypatch.setattr(main_module, "preview_table14_1", lambda age_day, sex: {
        "status": "DRAFT_SOURCE_PREVIEW",
        "preview_only": True,
        "operational_use_allowed": False,
    })
    client = TestClient(app)
    response = client.get("/v1/research/nasem2026/table14-1?age_day=1&sex=male")
    assert response.status_code == 200
    assert response.json()["preview_only"] is True
    assert response.json()["operational_use_allowed"] is False
