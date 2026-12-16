import asyncio

from adineh import database
from adineh.schemas import (
    IngredientVariantCreateRequest,
    IngredientVariantReviewRequest,
    IngredientLotVariantBindRequest,
)


TENANT = "11111111-1111-4111-8111-111111111111"
ACTOR = "22222222-2222-4222-8222-222222222222"
OPERATION = "33333333-3333-4333-8333-333333333333"
VARIANT = "44444444-4444-4444-8444-444444444444"
LOT = "55555555-5555-4555-8555-555555555555"
HASH = "a" * 64


def provenance(evidence_class="laboratory"):
    return {
        "source_id": "lab-report-2026-01",
        "source_version": "1",
        "source_hash": HASH,
        "locator": "COA/page-1",
        "evidence_class": evidence_class,
        "license_status": "unknown",
    }


def test_variant_create_schema_requires_hashed_source_provenance():
    payload = {
        "operation_id": OPERATION,
        "ingredient_id": "MAIZE_GRAIN",
        "variant_code": "MAIZE_STD",
        "variant_name": "Standard maize",
        "specification": {"moisture_max_pct": 13.5},
        "source_provenance": provenance(),
    }
    assert IngredientVariantCreateRequest.model_validate(payload).ingredient_id == "MAIZE_GRAIN"
    payload["source_provenance"]["source_hash"] = "not-a-hash"
    try:
        IngredientVariantCreateRequest.model_validate(payload)
    except Exception:
        pass
    else:
        raise AssertionError("Invalid source hash must be rejected")


def test_variant_review_schema_rejects_unrecognized_decisions():
    payload = {
        "variant_id": VARIANT,
        "operation_id": OPERATION,
        "decision": "approve",
        "review_note": "Reviewed against the attached laboratory report.",
    }
    assert IngredientVariantReviewRequest.model_validate(payload).decision == "approve"
    payload["decision"] = "edit"
    try:
        IngredientVariantReviewRequest.model_validate(payload)
    except Exception:
        pass
    else:
        raise AssertionError("Unknown review decisions must be rejected")


def test_create_variant_uses_authoritative_tenant_rpc(monkeypatch):
    calls = []

    async def fake_rpc(name, payload):
        calls.append((name, payload))
        return {"variant": {"variant_id": VARIANT}, "idempotent_replay": False}

    monkeypatch.setattr(database, "_rpc", fake_rpc)
    result = asyncio.run(database.create_ingredient_variant(
        tenant_id=TENANT, actor_user_id=ACTOR, operation_id=OPERATION,
        ingredient_id="MAIZE_GRAIN", variant_code="MAIZE_STD",
        variant_name="Standard maize", specification={"moisture_max_pct": 13.5},
        source_provenance=provenance(),
    ))
    assert result["variant"]["variant_id"] == VARIANT
    assert calls[0][0] == "adineh_create_ingredient_variant"
    assert calls[0][1]["p_tenant_id"] == TENANT
    assert calls[0][1]["p_source_provenance"]["source_hash"] == HASH


def test_variant_review_uses_separate_actor_and_rpc_decision(monkeypatch):
    calls = []

    async def fake_rpc(name, payload):
        calls.append((name, payload))
        return {"variant": {"variant_id": VARIANT, "approval_status": "approved"}}

    monkeypatch.setattr(database, "_rpc", fake_rpc)
    result = asyncio.run(database.review_ingredient_variant(
        tenant_id=TENANT, actor_user_id=ACTOR, variant_id=VARIANT,
        operation_id=OPERATION, decision="approve",
        review_note="Independent review of evidence and specification.",
    ))
    assert result["variant"]["approval_status"] == "approved"
    assert calls[0][0] == "adineh_review_ingredient_variant"
    assert calls[0][1]["p_actor_user_id"] == ACTOR


def test_lot_binding_requires_evidence_and_calls_scoped_rpc(monkeypatch):
    calls = []

    async def fake_rpc(name, payload):
        calls.append((name, payload))
        return {"lot_id": LOT, "variant_id": VARIANT, "idempotent_replay": False}

    monkeypatch.setattr(database, "_rpc", fake_rpc)
    result = asyncio.run(database.bind_ingredient_lot_variant(
        tenant_id=TENANT, actor_user_id=ACTOR, lot_id=LOT,
        variant_id=VARIANT, operation_id=OPERATION,
        binding_provenance=provenance("COA"),
    ))
    assert result["lot_id"] == LOT
    assert calls[0][0] == "adineh_bind_ingredient_lot_variant"
    assert calls[0][1]["p_binding_provenance"]["source_hash"] == HASH


def test_variant_migration_enforces_independent_review_and_no_guessed_lot_backfill():
    from pathlib import Path

    migration = Path(__file__).parents[2] / "supabase" / "migrations" / "20261216210000_stage8_variant_registry_workflow.sql"
    sql = migration.read_text(encoding="utf-8").lower()
    assert "v_variant.created_by=p_actor_user_id" in sql
    assert "variant author cannot review" in sql
    assert "v_lot.status<>'verified'" in sql
    assert "v_lot.coa_review_status<>'approved'" in sql
    assert "variant_binding_provenance" in sql
    assert "grant execute" in sql and "to service_role" in sql
    assert "update public.ingredient_lots set variant_id" in sql
    assert "update public.ingredient_lots set variant_id=ingredient_id" not in sql
    assert "variant evidence bindings are immutable" in sql
    assert "v_event.payload->'binding_provenance'=p_binding_provenance" in sql
