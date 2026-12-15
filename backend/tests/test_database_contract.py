import asyncio
from pathlib import Path

import pytest
from fastapi import HTTPException

from adineh import database
from adineh.database import _validated_price_per_kg, fetch_v1_1_lot_matrix_snapshot, record_ingredient_lot_price, fetch_ingredient_lot_price_history

ROOT = Path(__file__).resolve().parents[1]
DATABASE = (ROOT / "src/adineh/database.py").read_text(encoding="utf-8")
SCHEMA = (ROOT / "src/adineh/schemas.py").read_text(encoding="utf-8")


def test_approved_lot_analysis_query_captures_reviewer_and_approval_timestamp():
    assert "reviewed_by,reviewed_at,superseded_at,created_at" in DATABASE
    assert '"review_status":"eq.approved"' in DATABASE
    assert '"superseded_at":"is.null"' in DATABASE


def test_lot_price_reader_uses_the_live_schema_column():
    assert '"price_source"' in DATABASE
    assert '"source_note"' not in DATABASE
    assert 'source_id=str(price.get("price_source") or "INGREDIENT_LOT_PRICE")' in DATABASE


def test_engine_requirement_profiles_are_loaded_only_from_approved_sources_for_execution():
    assert '"approval_status": "in.(approved,draft,reviewed,blocked,superseded)" if include_blocked else "in.(approved,draft,reviewed)" if include_draft else "eq.approved"' in DATABASE
    assert '"source_versions.approval_status": "in.(approved,draft,reviewed,blocked,superseded)" if include_blocked else "in.(approved,draft,reviewed)" if include_draft else "eq.approved"' in DATABASE
    assert '"strain_profile_versions.approval_status": "in.(approved,draft,reviewed,blocked,superseded)" if include_blocked else "in.(approved,draft,reviewed)" if include_draft else "eq.approved"' in DATABASE


def test_ingredient_matrix_requires_verified_lots_approved_analyses_and_valid_prices():
    assert '"status") != "verified"' in DATABASE
    assert '"review_status":"eq.approved"' in DATABASE
    assert '"superseded_at":"is.null"' in DATABASE
    assert '"valid_from"' in DATABASE and '"valid_until"' in DATABASE


def test_requirement_payload_carries_source_license_and_scope_approval():
    assert '"license_status": source.get("license_status", "unknown")' in DATABASE
    assert '"strain_profile_approval_status": strain.get("approval_status", "unknown")' in DATABASE
    assert 'class RequirementResolutionRequest' in SCHEMA


def test_owner_source_review_queue_can_load_draft_and_blocked_profile_metadata():
    assert "include_blocked: bool = False" in DATABASE
    assert '"source_selection_note": row.get("source_selection_note")' in DATABASE
    assert '"source_version_locator": version.get("locator")' in DATABASE
    assert '"source_document_publication_year": source.get("publication_year")' in DATABASE


def test_source_review_queue_is_owner_only_and_does_not_return_numeric_payload():
    main = (ROOT / "src/adineh/main.py").read_text(encoding="utf-8")
    assert '"/v1/requirements/profiles/review"' in main
    assert 'principal.role != "owner"' in main
    assert 'if key != "values"' in main


def test_price_selection_rejects_multiple_active_prices_and_inactive_catalog_items():
    assert '"code":"AMBIGUOUS_ACTIVE_PRICE"' in DATABASE
    assert '"is_active":"eq.true"' in DATABASE


def test_database_migration_prevents_overlapping_lot_price_windows():
    migration = (ROOT.parent / "supabase/migrations/20261204183607_price_overlap_guard.sql").read_text(encoding="utf-8")
    assert "ingredient_lot_prices_no_overlapping_validity" in migration
    assert "EXCLUDE USING GIST" in migration.upper()
    assert "tstzrange(valid_from" in migration


def test_engine_persistence_uses_the_package_semantic_version():
    main = (ROOT / "src/adineh/main.py").read_text(encoding="utf-8")
    package = (ROOT / "src/adineh/__init__.py").read_text(encoding="utf-8")
    assert '__version__ = "0.10.3"' in package
    assert "semantic_version=semantic_version or __version__" in main
    assert "semantic_version: str | None = None" in main
    assert 'semantic_version="0.10.1"' not in main


def test_ingredient_reference_library_exposes_digestibility_sd_and_source_license():
    assert 'sample_count,sd_pct,source_locator' in DATABASE
    assert 'source_documents(source_id,title,publication_year,canonical_url,license_status)' in DATABASE
    assert 'source_versions(version_label,sha256,locator,approval_status' in DATABASE


def test_quality_marker_reference_values_are_returned_with_provenance():
    assert 'ingredient_quality_marker_reference_values' in DATABASE
    assert 'quality_marker_reference_values' in DATABASE
    assert 'ingredient_quality_markers!inner' in DATABASE
    assert 'source_documents(source_id,title,publication_year,canonical_url,license_status)' in DATABASE


def test_price_per_kg_must_be_finite_and_strictly_positive():
    assert _validated_price_per_kg(1250.5, "lot-1") == 1250.5


@pytest.mark.parametrize("value", [0, -0.01, float("nan"), float("inf"), None, "not-a-price"])
def test_nonpositive_or_invalid_lot_price_is_blocked(value):
    with pytest.raises(HTTPException) as exc:
        _validated_price_per_kg(value, "lot-1")
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] in {"BLOCKED_INVALID_PRICE", "BLOCKED_NONPOSITIVE_PRICE"}


def test_v1_1_snapshot_query_is_tenant_scoped_and_approval_filtered():
    assert "/rest/v1/ingredient_lots" in DATABASE
    assert "/rest/v1/ingredient_analyses" in DATABASE
    assert "/rest/v1/ingredient_lot_prices" in DATABASE
    assert '"tenant_id": f"eq.{tenant_id}"' in DATABASE
    assert '"review_status": "eq.approved"' in DATABASE
    assert '"superseded_at": "is.null"' in DATABASE
    assert "reviewed_by,reviewed_at,superseded_at" in DATABASE


def test_v1_1_snapshot_requires_unique_current_positive_price():
    assert '"code": "BLOCKED_NO_VALID_PRICE"' in DATABASE
    assert '"code": "AMBIGUOUS_ACTIVE_PRICE"' in DATABASE
    assert '_validated_price_per_kg(price.get("price_per_kg_as_fed"), lot_id)' in DATABASE


def test_v1_1_lot_snapshot_reads_only_tenant_scoped_verified_source_rows(monkeypatch):
    calls = []

    class Response:
        def __init__(self, rows):
            self.rows = rows

        def raise_for_status(self):
            return None

        def json(self):
            return self.rows

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def get(self, url, *, headers, params):
            calls.append((url, params))
            if url.endswith("/ingredient_lots"):
                return Response([{
                    "lot_id": "lot-1", "tenant_id": "tenant-1", "ingredient_id": "MAIZE_GRAIN",
                    "status": "verified", "deleted_at": None, "coa_document_ref": "coa/private.pdf",
                    "coa_review_status": "approved",
                }])
            if url.endswith("/ingredient_analyses"):
                return Response([{
                    "analysis_id": "analysis-1", "tenant_id": "tenant-1", "lot_id": "lot-1",
                    "nutrient_id": "CRUDE_PROTEIN", "review_status": "approved",
                    "reviewed_by": "reviewer-1", "reviewed_at": "2026-11-03T10:00:00Z",
                    "superseded_at": None,
                }])
            if url.endswith("/ingredient_lot_prices"):
                return Response([{
                    "price_id": "price-1", "tenant_id": "tenant-1", "lot_id": "lot-1",
                    "price_per_kg_as_fed": 12500, "currency": "IRR",
                    "valid_from": "2020-01-01T00:00:00Z", "valid_until": None,
                    "price_source": "supplier_quote",
                }])
            raise AssertionError(url)

    monkeypatch.setattr(database, "_admin_config", lambda: ("https://db.example", "service-key"))
    monkeypatch.setattr(database.httpx, "AsyncClient", lambda **_kwargs: Client())
    result = asyncio.run(fetch_v1_1_lot_matrix_snapshot(tenant_id="tenant-1", lot_id="lot-1"))
    assert result["cost_per_kg"] == 12500
    assert result["cost_currency"] == "IRR"
    assert result["lot"]["tenant_id"] == "tenant-1"
    assert len(result["analyses"]) == 1
    assert len(calls) == 3
    for _url, params in calls:
        assert params["tenant_id"] == "eq.tenant-1"
        assert params["lot_id"] == "eq.lot-1"
    analysis_params = next(params for url, params in calls if url.endswith("/ingredient_analyses"))
    assert analysis_params["review_status"] == "eq.approved"
    assert analysis_params["superseded_at"] == "is.null"


def test_v1_1_lot_snapshot_rejects_missing_or_ambiguous_prices(monkeypatch):
    class Response:
        def __init__(self, rows):
            self.rows = rows

        def raise_for_status(self):
            return None

        def json(self):
            return self.rows

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def get(self, url, *, headers, params):
            if url.endswith("/ingredient_lots"):
                return Response([{"lot_id": "lot-1"}])
            if url.endswith("/ingredient_analyses"):
                return Response([])
            if url.endswith("/ingredient_lot_prices"):
                if self.ambiguous:
                    return Response([
                        {"price_id":"p1","price_per_kg_as_fed":100,"currency":"IRR","valid_from":"2020-01-01T00:00:00Z"},
                        {"price_id":"p2","price_per_kg_as_fed":200,"currency":"IRR","valid_from":"2020-01-01T00:00:00Z"},
                    ])
                return Response([])
            raise AssertionError(url)

        def __init__(self, ambiguous):
            self.ambiguous = ambiguous

    monkeypatch.setattr(database, "_admin_config", lambda: ("https://db.example", "service-key"))
    monkeypatch.setattr(database.httpx, "AsyncClient", lambda **_kwargs: Client(False))
    with pytest.raises(HTTPException) as missing:
        asyncio.run(fetch_v1_1_lot_matrix_snapshot(tenant_id="tenant-1", lot_id="lot-1"))
    assert missing.value.status_code == 422
    assert missing.value.detail["code"] == "BLOCKED_NO_VALID_PRICE"

    monkeypatch.setattr(database.httpx, "AsyncClient", lambda **_kwargs: Client(True))
    with pytest.raises(HTTPException) as ambiguous:
        asyncio.run(fetch_v1_1_lot_matrix_snapshot(tenant_id="tenant-1", lot_id="lot-1"))
    assert ambiguous.value.status_code == 409
    assert ambiguous.value.detail["code"] == "AMBIGUOUS_ACTIVE_PRICE"


def test_operational_lot_fetch_reuses_v1_1_assay_cohort_validator():
    assert "validate_approved_lot_assay_cohort(lot, rows, tenant_id=tenant_id)" in DATABASE
    assert "reviewed_by,reviewed_at,superseded_at,created_at" in DATABASE
    assert "BLOCKED_MISSING_COA" in DATABASE or "validate_approved_lot_assay_cohort" in DATABASE


def test_lot_price_recording_uses_atomic_rpc_and_tenant_actor_context(monkeypatch):
    calls = []

    async def fake_rpc(name, payload):
        calls.append((name, payload))
        return {
            "price_id": "price-1",
            "tenant_id": payload["p_tenant_id"],
            "lot_id": payload["p_lot_id"],
            "price_per_kg_as_fed": payload["p_price_per_kg_as_fed"],
            "currency": payload["p_currency"],
        }

    monkeypatch.setattr(database, "_rpc", fake_rpc)
    result = asyncio.run(record_ingredient_lot_price(
        tenant_id="11111111-1111-4111-8111-111111111111",
        actor_user_id="22222222-2222-4222-8222-222222222222",
        lot_id="33333333-3333-4333-8333-333333333333",
        operation_id="44444444-4444-4444-8444-444444444444",
        price_per_kg_as_fed=12500.5,
        currency="IRR",
    ))
    assert result["price_id"] == "price-1"
    assert calls[0][0] == "adineh_record_lot_price"
    assert calls[0][1]["p_actor_user_id"] == "22222222-2222-4222-8222-222222222222"
    assert calls[0][1]["p_price_per_kg_as_fed"] == 12500.5


@pytest.mark.parametrize("price,currency", [(0, "IRR"), (-1, "IRR"), (float("nan"), "IRR"), (100, "XXX")])
def test_lot_price_recording_rejects_invalid_values_before_rpc(monkeypatch, price, currency):
    async def unexpected_rpc(*_args, **_kwargs):
        raise AssertionError("Invalid price must not reach the database RPC")

    monkeypatch.setattr(database, "_rpc", unexpected_rpc)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(record_ingredient_lot_price(
            tenant_id="11111111-1111-4111-8111-111111111111",
            actor_user_id="22222222-2222-4222-8222-222222222222",
            lot_id="33333333-3333-4333-8333-333333333333",
            operation_id="44444444-4444-4444-8444-444444444444",
            price_per_kg_as_fed=price,
            currency=currency,
        ))
    assert exc.value.status_code == 422


def test_lot_price_history_is_tenant_and_lot_scoped(monkeypatch):
    calls = []

    class Response:
        status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return [{"price_id": "price-1", "price_per_kg_as_fed": 12500, "currency": "IRR"}]

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def get(self, url, *, params, headers):
            calls.append((url, params, headers))
            return Response()

    monkeypatch.setattr(database, "_admin_config", lambda: ("https://db.example", "service-key"))
    monkeypatch.setattr(database.httpx, "AsyncClient", lambda **_kwargs: Client())
    rows = asyncio.run(fetch_ingredient_lot_price_history(
        tenant_id="11111111-1111-4111-8111-111111111111",
        lot_id="33333333-3333-4333-8333-333333333333",
    ))
    assert rows[0]["price_id"] == "price-1"
    assert calls[0][1]["tenant_id"] == "eq.11111111-1111-4111-8111-111111111111"
    assert calls[0][1]["lot_id"] == "eq.33333333-3333-4333-8333-333333333333"
    assert calls[0][1]["order"] == "valid_from.desc,created_at.desc"


def test_atomic_price_migration_closes_old_window_and_restricts_rpc_execution():
    migration = (ROOT.parent / "supabase/migrations/20261206110000_atomic_lot_price_recording.sql").read_text(encoding="utf-8")
    assert "SECURITY INVOKER" in migration
    assert "membership.user_id = p_actor_user_id" in migration
    assert "membership.is_active = true" in migration
    assert "for share" in migration
    assert "membership.role IN ('owner', 'nutritionist', 'farm_manager')" in migration
    assert "SET valid_until = v_valid_from" in migration
    assert "operation_id = p_operation_id" in migration
    assert "GRANT EXECUTE" in migration and "TO service_role" in migration
    assert "FROM anon, authenticated" in migration


def test_assay_review_supersedes_whole_cohort_when_sample_date_or_lab_changes():
    migration = (ROOT.parent / "supabase/migrations/20261206120000_assay_cohort_supersession.sql").read_text(encoding="utf-8")
    assert "sample_date IS DISTINCT FROM v_target.sample_date" in migration
    assert "lab_name IS DISTINCT FROM v_target.lab_name" in migration
    assert "v_cohort_mismatch OR nutrient_id = v_target.nutrient_id" in migration
    assert "review_status = 'superseded'" in migration
    assert "superseded_at = now()" in migration
    assert "replacement_scope" in migration
    assert "superseded_count" in migration
    assert "SECURITY INVOKER" in migration
    assert "TO service_role" in migration


def test_price_provenance_hash_excludes_mutable_validity_window():
    assert '"price_id", "tenant_id", "lot_id", "price_per_kg_as_fed",' in DATABASE
    assert '"currency", "valid_from", "price_source", "created_at"' in DATABASE
    assert "source_hash=sha256_snapshot(price_snapshot)" in DATABASE
    assert "source_hash=sha256_snapshot(price)," not in DATABASE


def test_assay_provenance_hash_excludes_mutable_supersession_state():
    assert "def _immutable_assay_snapshot" in DATABASE
    assert '"reviewed_by", "reviewed_at", "created_at"' in DATABASE
    assert '"review_status"' not in DATABASE[DATABASE.index("def _immutable_assay_snapshot"):DATABASE.index("def _validated_price_per_kg")]
    assert "sha256_snapshot(_immutable_assay_snapshot(row))" in DATABASE
    assert "_immutable_assay_snapshot(row) for row in rows" in DATABASE


def test_atomic_price_rpc_rechecks_idempotency_after_serializing_on_lot():
    migration = (ROOT.parent / "supabase/migrations/20261206110000_atomic_lot_price_recording.sql").read_text(encoding="utf-8")
    initial_lookup = migration.index("SELECT * INTO v_existing")
    lot_lock = migration.index("FOR UPDATE")
    post_lock_lookup = migration.index("SELECT * INTO v_existing", lot_lock)
    insert = migration.index("INSERT INTO public.ingredient_lot_prices", post_lock_lookup)
    assert initial_lookup < lot_lock < post_lock_lookup < insert
    assert "p_price_per_kg_as_fed::text IN ('NaN', 'Infinity', '-Infinity')" in migration
    assert "p_currency IS NULL OR p_currency NOT IN" in migration


def test_assay_review_rejects_nonfinite_values_and_future_sample_dates():
    migration = (ROOT.parent / "supabase/migrations/20261206130000_serialize_assay_cohort_review.sql").read_text(encoding="utf-8")
    assert "v_target.value IS NULL" in migration
    assert "v_target.value::text IN ('NaN', 'Infinity', '-Infinity')" in migration
    assert "v_target.uncertainty::text IN ('NaN', 'Infinity', '-Infinity')" in migration
    assert "v_target.sample_date > current_date" in migration
    assert "NULLIF(btrim(v_target.unit), '') IS NULL" in migration
    assert "NULLIF(btrim(v_target.method), '') IS NULL" in migration


def test_finite_price_provenance_fields_are_required_before_operational_use():
    migration = (ROOT.parent / "supabase/migrations/20261206140000_reject_nonfinite_numeric_inputs.sql").read_text(encoding="utf-8")
    assert "ingredient_analyses_value_finite_check" in migration
    assert "ingredient_analyses_uncertainty_finite_check" in migration
    assert "ingredient_analyses_energy_digestibility_consistency_check" in migration
    assert "ingredient_lot_prices_price_finite_check" in migration
    assert migration.count("VALIDATE CONSTRAINT") == 4


def test_pending_supabase_hardening_migrations_are_parseable_postgresql():
    from pglast import parse_sql

    migration_dir = ROOT.parent / "supabase/migrations"
    paths = [
        migration_dir / "20261206110000_atomic_lot_price_recording.sql",
        migration_dir / "20261206120000_assay_cohort_supersession.sql",
        migration_dir / "20261206130000_serialize_assay_cohort_review.sql",
        migration_dir / "20261206140000_reject_nonfinite_numeric_inputs.sql",
        migration_dir / "20261215170000_harden_engine_candidate_tenant_lot_guards.sql",
    ]
    for path in paths:
        sql = path.read_text(encoding="utf-8")
        statements = parse_sql(sql)
        assert statements, f"{path.name} contains no parseable PostgreSQL statements"


def test_lot_price_table_rejects_direct_authenticated_writes():
    migration = (ROOT.parent / "supabase/migrations/20261210005728_backend_only_lot_price_writes.sql").read_text(encoding="utf-8")
    assert "REVOKE INSERT ON TABLE public.ingredient_lot_prices FROM anon, authenticated" in migration
    assert "DROP POLICY IF EXISTS ingredient_lot_prices_insert" in migration
    main = (ROOT / "src/adineh/main.py").read_text(encoding="utf-8")
    assert '"/v1/ingredients/lots/{lot_id}/price"' in main
    database_source = (ROOT / "src/adineh/database.py").read_text(encoding="utf-8")
    assert 'await _rpc("adineh_record_lot_price"' in database_source



def test_engine_candidate_persistence_rechecks_active_membership_and_verified_lot_assays():
    migration = (ROOT.parent / "supabase/migrations/20261215170000_harden_engine_candidate_tenant_lot_guards.sql").read_text(encoding="utf-8")
    lowered = migration.lower()
    assert "membership.tenant_id = p_tenant_id" in lowered
    assert "membership.user_id = p_actor_user_id" in lowered
    assert "membership.is_active = true" in lowered
    assert "for share" in lowered
    assert "membership.role in ('owner','nutritionist')" in lowered
    assert "p_result_class = 'candidate_only'" in lowered
    assert "lot.tenant_id = p_tenant_id" in lowered
    assert "lot.ingredient_id = v_line->>'ingredient_id'" in lowered
    assert "lot.status = 'verified'" in lowered
    assert "lot.deleted_at is null" in lowered
    assert "lot.coa_review_status in ('approved','accepted')" in lowered
    assert "assay.review_status = 'approved'" in lowered
    assert "assay.superseded_at is null" in lowered


def test_sync_rpc_writes_require_active_actor_membership_in_same_tenant():
    migration = (ROOT.parent / "supabase/migrations/20261215170000_harden_engine_candidate_tenant_lot_guards.sql").read_text(encoding="utf-8").lower()
    assert "create trigger sync_operations_actor_membership_guard" in migration
    assert "before insert on public.sync_operations" in migration
    assert "membership.tenant_id = new.tenant_id" in migration
    assert "membership.user_id = new.actor_user_id" in migration
    assert "membership.is_active = true" in migration


def test_sync_idempotent_replay_checks_current_membership_before_calling_original_rpc():
    migration = (ROOT.parent / "supabase/migrations/20261215170000_harden_engine_candidate_tenant_lot_guards.sql").read_text(encoding="utf-8").lower()
    wrapper = migration.split("create or replace function public.adineh_apply_sync_batch_guarded", 1)[1]
    membership_check = wrapper.index("membership.is_active = true")
    delegated_call = wrapper.index("return public.adineh_apply_sync_batch(")
    assert membership_check < delegated_call
    assert "membership.tenant_id = p_tenant_id" in wrapper
    assert "membership.user_id = p_actor_user_id" in wrapper
    assert "grant execute on function public.adineh_apply_sync_batch_guarded(uuid,uuid,jsonb)" in wrapper

    database_source = (ROOT / "src/adineh/database.py").read_text(encoding="utf-8")
    assert '"adineh_apply_sync_batch_guarded"' in database_source
    assert '"adineh_apply_sync_batch",' not in database_source


def test_candidate_persistence_rejects_nonfinite_or_out_of_range_inclusions():
    migration = (ROOT.parent / "supabase/migrations/20261215170000_harden_engine_candidate_tenant_lot_guards.sql").read_text(encoding="utf-8").lower()
    assert "v_inclusion_fraction numeric" in migration
    assert "v_inclusion_fraction::text in ('nan', 'infinity', '-infinity')" in migration
    assert "v_inclusion_fraction <= 0 or v_inclusion_fraction > 1" in migration


def test_coa_storage_is_private_tenant_scoped_and_create_only():
    migration = (ROOT.parent / "supabase/migrations/20261204154254_v010_sync_provenance_storage.sql").read_text(encoding="utf-8").lower()
    immutability = (ROOT.parent / "supabase/migrations/20261204184430_coa_object_immutability.sql").read_text(encoding="utf-8").lower()
    assert "values ('ingredient-coa','ingredient-coa',false,10485760" in migration
    assert "bucket_id='ingredient-coa'" in migration
    assert "private.adineh_is_tenant_member(((storage.foldername(name))[1])::uuid)" in migration
    assert "private.adineh_has_tenant_role(((storage.foldername(name))[1])::uuid" in migration
    assert "array['owner','nutritionist','lab_technician']" in migration
    assert "drop policy if exists ingredient_coa_update on storage.objects" in immutability
    assert "create policy ingredient_coa_update" not in immutability


def test_coa_metadata_replacement_resets_review_and_lot_verification():
    migration = (ROOT.parent / "supabase/migrations/20261204185007_coa_attach_audit_validation.sql").read_text(encoding="utf-8").lower()
    assert "coa_review_status='pending'" in migration
    assert "coa_reviewed_by=null" in migration
    assert "coa_reviewed_at=null" in migration
    assert "status='provisional'" in migration
    assert "verified_by=null" in migration
    assert "verified_at=null" in migration
    assert "for update" in migration
