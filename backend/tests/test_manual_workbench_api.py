from __future__ import annotations

import asyncio
from uuid import UUID, uuid4

from adineh import engine, main
from adineh.schemas import RationAnalysisRequest
from adineh.security import TenantPrincipal
from test_manual_ration_scenarios import _scenario


def _principal():
    return TenantPrincipal(
        user_id="00000000-0000-4000-8000-000000000001",
        tenant_id="00000000-0000-4000-8000-000000000002",
        role="nutritionist",
        auth_mode="supabase_jwt",
    )


def test_analysis_api_route_is_solver_free_and_persists_as_analysis(monkeypatch):
    formulation = _scenario("starter")
    manual_candidate = engine.formulate(formulation)
    request = RationAnalysisRequest(
        strain_profile_id=formulation.strain_profile_id,
        profile_version=formulation.profile_version,
        profile_provenance=formulation.profile_provenance,
        phase_code=formulation.phase_code,
        age_day=formulation.age_day,
        sex_basis=formulation.sex_basis,
        requirement_policy="synthetic",
        inclusions=manual_candidate["inclusions"],
        ingredients=formulation.ingredients,
        requirements=formulation.requirements,
    )
    persisted = {}

    async def registry(engine_id, version):
        assert engine_id == "ration_analysis"
        return {"approval_status": "test_passed", "code_commit": "a" * 40, "test_report_hash": "b" * 64}

    async def requirements(_request, _tenant):
        return {"status": "READY"}

    async def persist(_payload, result, _principal, *, engine_id, result_class):
        persisted.update(engine_id=engine_id, result_class=result_class)
        return result

    def forbidden_optimizer(*_args, **_kwargs):
        raise AssertionError("The analysis API must not call the LP formulation engine")

    monkeypatch.setattr(main, "_ensure_engine_version_registered", registry)
    monkeypatch.setattr(main, "resolve_request_requirements", requirements)
    monkeypatch.setattr(main, "_persist_response", persist)
    monkeypatch.setattr(main, "formulate", forbidden_optimizer)

    result = asyncio.run(main.analyze_ration(request, _principal()))

    assert result["status"] == "ANALYSIS_ONLY_NO_FORMULA_CHANGE"
    assert persisted == {"engine_id": "ration_analysis", "result_class": "analysis"}
    assert request.inclusions == manual_candidate["inclusions"]


def test_reoptimization_api_requires_and_records_verified_manual_parent(monkeypatch):
    formulation = _scenario("starter")
    manual_candidate = engine.formulate(formulation)
    draft_id = str(uuid4())
    lot_ids = {ingredient.ingredient_id: str(uuid4()) for ingredient in formulation.ingredients}
    ingredients = [
        ingredient.model_copy(update={"lot_id": lot_ids[ingredient.ingredient_id]})
        for ingredient in formulation.ingredients
    ]
    request = formulation.model_copy(update={
        "ingredients": ingredients,
        "source_manual_draft_id": UUID(draft_id),
    })
    parent = {
        "tenant_id": _principal().tenant_id,
        "draft_id": draft_id,
        "deleted_at": None,
        "strain_profile_id": formulation.strain_profile_id,
        "age_day": formulation.age_day,
        "sex_basis": formulation.sex_basis,
        "phase_code": formulation.phase_code,
        "target_market_weight_g": formulation.target_market_weight_g,
        "payload": {
            "formula_revision": 1,
            "market_class": formulation.market_class,
            "live_weight_g": formulation.live_weight_g,
            "early_developing": formulation.early_developing,
            "proxy_acknowledged": False,
            "manual_inclusions": manual_candidate["inclusions"],
            "manual_lot_ids": lot_ids,
        },
    }
    calls = {}

    async def fetch_parent(*, tenant_id, draft_id):
        assert tenant_id == _principal().tenant_id
        assert draft_id == str(request.source_manual_draft_id)
        return parent

    async def registry(engine_id, version):
        assert engine_id == "ration_lp"
        return {"approval_status": "test_passed", "code_commit": "a" * 40, "test_report_hash": "b" * 64}

    async def requirements(_request, _tenant):
        return {"status": "READY"}

    def candidate(_request):
        calls["candidate"] = True
        return {"status": "CANDIDATE_NOT_APPROVED", "result_class": "candidate_only"}

    async def persist(_payload, result, _principal, *, engine_id, result_class):
        calls["persist"] = (engine_id, result_class)
        return result

    monkeypatch.setattr(main, "fetch_manual_ration_draft", fetch_parent)
    monkeypatch.setattr(main, "_ensure_engine_version_registered", registry)
    monkeypatch.setattr(main, "resolve_request_requirements", requirements)
    monkeypatch.setattr(main, "formulate", candidate)
    monkeypatch.setattr(main, "_persist_response", persist)

    result = asyncio.run(main.formulate_ration(request, _principal()))

    assert calls["candidate"] is True
    assert calls["persist"] == ("ration_lp", "candidate_only")
    assert result["reoptimization_parent"]["draft_id"] == draft_id
    assert result["reoptimization_parent"]["formula_revision"] == 1
    assert parent["payload"]["manual_inclusions"] == manual_candidate["inclusions"]
