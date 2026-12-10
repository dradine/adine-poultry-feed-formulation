import csv
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SQL = (ROOT.parent / "supabase/migrations/20261204152358_initial_schema_v0_9_1.sql").read_text(encoding="utf-8")


def test_every_created_table_has_rls_enabled():
    created = set(re.findall(r"create table if not exists public\.([a-z_]+)", SQL, re.I))
    enabled = set(re.findall(r"alter table public\.([a-z_]+) enable row level security", SQL, re.I))
    assert created
    assert created <= enabled, f"Tables without RLS: {sorted(created - enabled)}"


def test_no_client_write_policy_for_engine_or_approval_tables():
    forbidden = ["engine_runs", "formula_candidates", "formula_lines", "audit_events"]
    policies = re.findall(r"create policy\s+([a-z_]+).*?on public\.([a-z_]+)\s+for\s+(select|insert|update|delete|all)", SQL, re.I | re.S)
    client_write = [(name, table, action) for name, table, action in policies
                    if table in forbidden and action.lower() != "select"]
    assert client_write == []


def test_tenant_child_foreign_keys_are_composite():
    assert "foreign key (tenant_id, lot_id) references public.ingredient_lots(tenant_id, lot_id)" in SQL
    assert "foreign key (tenant_id, flock_id) references public.flocks(tenant_id, flock_id)" in SQL
    assert "foreign key (tenant_id, formula_candidate_id)" in SQL


def test_exact_strain_profiles_are_seeded_without_numeric_requirements():
    assert "('ROSS_308', 'Ross 308'" in SQL
    assert "('ROSS_308_AP', 'Ross 308 AP'" in SQL
    assert "('ARIAN', 'Arian'" in SQL
    assert "true, 'ROSS_308'" in SQL


def test_tenant_security_helpers_are_private_and_search_path_hardened():
    lowered = SQL.lower()
    assert "create schema if not exists private" in lowered
    assert "grant usage on schema private to authenticated" in lowered
    assert "create or replace function private.adineh_is_tenant_member" in lowered
    assert "create or replace function private.adineh_has_tenant_role" in lowered
    assert "create or replace function public.adineh_" not in lowered
    assert lowered.count("set search_path = pg_catalog") == 4
    assert lowered.count("auth.uid() is not null and exists") == 2
    assert "schemas = [\"public\", \"graphql_public\"]" in (ROOT.parent / "supabase/config.toml").read_text(encoding="utf-8")


def test_offline_sync_schema_is_versioned_and_idempotency_ready():
    lowered = SQL.lower()
    assert "create table if not exists public.sync_operations" in lowered
    assert "unique (tenant_id, operation_id)" in lowered
    assert "base_version integer not null check (base_version >= 0)" in lowered
    assert "alter table public.sync_operations enable row level security" in lowered
    assert "create policy sync_operations_read" in lowered
    assert "record_version integer not null default 1" in lowered
    assert "create trigger ingredient_lots_touch_version" in lowered
    assert "create trigger flocks_touch_version" in lowered


def test_tenant_onboarding_rpc_uses_authenticated_user_identity():
    lowered = SQL.lower()
    assert "create or replace function public.create_tenant_for_current_user" in lowered
    assert "auth.uid()" in lowered
    assert "grant execute on function public.create_tenant_for_current_user(text) to authenticated" in lowered
    assert "p_user_id" not in lowered


def test_initial_migration_parses_as_postgresql():
    from pglast import parse_sql

    parse_sql(SQL)


def test_least_privilege_migration_revokes_rls_bypassing_table_privileges():
    migration = (ROOT.parent / "supabase/migrations/20261204173925_least_privilege_table_grants.sql").read_text(encoding="utf-8").lower()
    assert "revoke all privileges on all tables in schema public from anon, authenticated" in migration
    assert "public.added_supplement_specs" in migration and "to authenticated" in migration
    assert "public.ingredient_lot_prices to authenticated" in migration
    assert "grant all privileges on all tables in schema public to service_role" in migration
    assert "alter default privileges for role postgres in schema public" in migration


def test_engine_v0101_registry_is_test_passed_not_production_approved():
    migration = (ROOT.parent / "supabase/migrations/20261204181029_register_engine_v0101.sql").read_text(encoding="utf-8")
    assert "'ration_analysis','0.10.1'" in migration
    assert "'ration_lp','0.10.1'" in migration
    assert "'test_passed'" in migration
    assert "approval_status='test_passed'" in migration
    assert "test_report_hash" in migration


def test_all_supabase_migrations_parse_as_postgresql():
    from pglast import parse_sql

    for migration in sorted((ROOT.parent / "supabase/migrations").glob("*.sql")):
        parse_sql(migration.read_text(encoding="utf-8"))


def test_assay_cohort_approval_serializes_on_parent_lot_before_analysis_rows():
    migration = (ROOT.parent / "supabase/migrations/20261206130000_serialize_assay_cohort_review.sql").read_text(encoding="utf-8").lower()
    lot_lock = migration.index("from public.ingredient_lots")
    analysis_lock = migration.index("from public.ingredient_analyses")
    assert lot_lock < analysis_lock
    assert "for update" in migration[lot_lock:analysis_lock]
    assert "v_target.sample_date is null" in migration
    assert "nullif(btrim(v_target.lab_name), '') is null" in migration
    assert "grant execute on function public.adineh_review_ingredient_analysis" in migration


def test_source_review_cannot_reactivate_superseded_versions():
    migration = (ROOT.parent / "supabase/migrations/20261204183741_source_review_reactivation_guard.sql").read_text(encoding="utf-8")
    lowered = migration.lower()
    assert "approval_status='superseded'" in lowered
    assert "superseded source or strain-profile versions cannot be reactivated" in lowered
    assert "a documented review note is required for source approval" in lowered


def test_coa_storage_is_private_and_create_only():
    migration = (ROOT.parent / "supabase/migrations/20261204184430_coa_object_immutability.sql").read_text(encoding="utf-8").lower()
    assert "drop policy if exists ingredient_coa_update on storage.objects" in migration


def test_coa_attachment_is_atomic_audited_and_idempotent():
    migration = (ROOT.parent / "supabase/migrations/20261204185007_coa_attach_audit_validation.sql").read_text(encoding="utf-8").lower()
    assert "adineh_actor_has_tenant_role" in migration
    assert "coa.uploaded" in migration
    assert "before_hash,after_hash,event_payload" in migration
    assert "status='provisional'" in migration
    assert "coa_review_status='pending'" in migration
    assert "if v_row.coa_document_ref=p_object_path and v_row.coa_sha256=p_sha256 then" in migration


def test_sync_ledger_accepts_ingredient_analysis_rpc_entity_type():
    migration = (ROOT.parent / "supabase/migrations/20261204190011_sync_ingredient_analysis_entity_type.sql").read_text(encoding="utf-8").lower()
    assert "drop constraint if exists sync_operations_entity_type_check" in migration
    assert "'ingredient_analysis'" in migration
    assert "add constraint sync_operations_entity_type_check" in migration


def test_lot_and_analysis_writes_are_backend_only():
    migration = (ROOT.parent / "supabase/migrations/20261204191023_backend_only_lot_analysis_writes.sql").read_text(encoding="utf-8").lower()
    assert "revoke insert, update on table public.ingredient_lots from anon, authenticated" in migration
    assert "revoke insert on table public.ingredient_analyses from anon, authenticated" in migration
    assert "drop policy if exists ingredient_lots_update" in migration


def test_global_source_approval_requires_platform_reviewer():
    migration = (ROOT.parent / "supabase/migrations/20261204192101_platform_source_reviewers.sql").read_text(encoding="utf-8").lower()
    assert "create table private.platform_source_reviewers" in migration
    assert "enable row level security" in migration
    assert "adineh_actor_is_platform_source_reviewer" in migration
    assert "security definer" in migration
    assert "grant execute on function private.adineh_actor_is_platform_source_reviewer(uuid) to service_role" in migration
    assert "global source approval requires a platform source reviewer" in migration


def test_nasem_14_3_lookup_domain_is_distinct_from_unimplemented_regression_domain():
    migration = (ROOT.parent / "supabase/migrations/20261204192904_nasem14_3_table_scope_exact.sql").read_text(encoding="utf-8").lower()
    assert "'{bw_g_min}', '0'::jsonb" in migration
    assert "'{bw_g_max}', '4300'::jsonb" in migration
    assert '"bw_g_min":108' in migration
    assert '"bw_g_max":4306' in migration
    assert "research_only_not_implemented" in migration


def test_nasem_14_3_seed_and_reference_json_keep_first_band_at_zero():
    reference = json.loads((ROOT.parent / "data/requirements/nasem_scoped_profiles_v1.json").read_text(encoding="utf-8"))
    seed_sql = (ROOT.parent / "supabase/seeds/20261204_nasem_scoped_profiles.sql").read_text(encoding="utf-8")
    seed_payload = seed_sql.split("$seed$", 2)[1]
    seed = json.loads(seed_payload)
    assert reference == seed
    profile = next(p for p in seed["profiles"] if p["profile_key"] == "NASEM14_3_MALE_POOLED")
    first_band = [v for v in profile["values"] if v.get("phase_code") == "bw_0_600"]
    assert len(first_band) == 33
    assert {v["bw_g_min"] for v in first_band} == {0}
    assert {v["bw_g_max"] for v in first_band} == {600}


def test_nasem_14_1_seed_values_match_all_daily_source_series():
    reference = json.loads((ROOT.parent / "data/requirements/nasem_scoped_profiles_v1.json").read_text(encoding="utf-8"))
    csv_path = ROOT.parent / "research/nasem2026/NASEM_14-1_Lys_lookup.csv"
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 56
    profile_map = {p["profile_key"]: p for p in reference["profiles"]}
    column_map = {
        "ME_BIRD_DAY": ("ME_kcal_bird_day", "kcal/bird/day", "reference_only"),
        "FEED_INTAKE_BIRD_DAY": ("FI_g_day", "g/bird/day", "reference_only"),
        "LYSINE": ("SID_Lys_pct_diet", "%", "constraint"),
        "LYSINE_MG_BIRD_DAY": ("SID_Lys_mg_day", "mg/bird/day", "reference_only"),
    }
    for sex, profile_key in (("Male", "NASEM14_1_MALE"), ("Female", "NASEM14_1_FEMALE")):
        profile = profile_map[profile_key]
        assert len(profile["values"]) == 224
        assert profile["sex_basis"] == sex.lower()
        for source_row in rows:
            phase = f"day_{int(source_row['Age_day'])}"
            for nutrient_id, (column_suffix, unit, role) in column_map.items():
                matches = [
                    value for value in profile["values"]
                    if value["phase_code"] == phase and value["nutrient_id"] == nutrient_id
                ]
                assert len(matches) == 1
                value = matches[0]
                expected = float(source_row[f"{sex}_{column_suffix}"])
                assert abs(float(value["lower_value"]) - expected) < 1e-8
                assert value["unit"] == unit
                assert value["constraint_role"] == role


def test_nasem_14_3_seed_matches_all_55_verified_source_records():
    reference = json.loads((ROOT.parent / "data/requirements/nasem_scoped_profiles_v1.json").read_text(encoding="utf-8"))
    csv_path = ROOT.parent / "research/nasem2026/Adineh_NASEM2026_Reference_v0_5_5_UserScopeOverlay_v0_6__NASEM_14-3_SID.csv"
    lines = csv_path.read_text(encoding="utf-8-sig").splitlines()
    source_rows = list(csv.DictReader(lines[3:]))
    assert len(source_rows) == 55
    profile = next(p for p in reference["profiles"] if p["profile_key"] == "NASEM14_3_MALE_POOLED")
    assert len(profile["values"]) == 165
    assert profile["scope"]["bw_g_min"] == 0
    assert profile["scope"]["bw_g_max"] == 4300
    assert profile["scope"]["regression_domain"] == {
        "bw_g_min": 108,
        "bw_g_max": 4306,
        "equations": ["SID_LYSINE_PERCENT", "SID_LYSINE_MG_BIRD_DAY"],
        "activation_status": "research_only_not_implemented",
    }
    assert profile["scope"]["notes"] == "Male pooled Ross/Cobb datasets only. This engine uses the printed Table 14-3 body-weight band lookup from 0 to 4,300 g without interpolation or extrapolation. The separate SID-lysine regression equations have an empirical midpoint domain of 108 to 4,306 g and are not implemented by this lookup profile. Mean ME is research-diet context, not a ME requirement."
    assert profile["source_selection_note"] == "NASEM Table 14-3 is used here only as the male pooled Ross/Cobb printed BW-band lookup (0–4,300 g). The separate SID-Lys regression equations have a 108–4,306 g empirical midpoint domain and remain research-only/not implemented; they are not used to extend this table lookup."
    amino_map = {
        "Sulfur amino acids (Met+Cys)": "MET_CYS",
        "Methionine": "METHIONINE",
        "Lysine": "LYSINE",
        "Threonine": "THREONINE",
        "Valine": "VALINE",
        "Isoleucine": "ISOLEUCINE",
        "Arginine": "ARGININE",
        "Tryptophan": "TRYPTOPHAN",
        "Leucine": "LEUCINE",
        "Histidine": "HISTIDINE",
        "Phenylalanine": "PHENYLALANINE",
    }
    phase_map = {
        (0, 600): "bw_0_600",
        (601, 1600): "bw_601_1600",
        (1601, 2800): "bw_1601_2800",
        (2801, 3600): "bw_2801_3600",
        (3601, 4300): "bw_3601_4300",
    }
    for source_row in source_rows:
        amino_id = amino_map[source_row["Amino_acid"]]
        band = (int(source_row["BW_min_g"]), int(source_row["BW_max_g"]))
        phase = phase_map[band]
        expected_values = (
            (amino_id, "%", float(source_row["SID_pct_diet"]), "constraint"),
            (f"{amino_id}_MG_BIRD_DAY", "mg/bird/day", float(source_row["SID_mg_bird_day"]), "reference_only"),
            ("ME_RESEARCH_DIET", "kcal/kg", float(source_row["Mean_ME_kcal_kg_research_diet"]), "reference_only"),
        )
        for nutrient_id, unit, expected, role in expected_values:
            matches = [
                value for value in profile["values"]
                if value["phase_code"] == phase and value["nutrient_id"] == nutrient_id
                and value["unit"] == unit
            ]
            expected_count = 11 if nutrient_id == "ME_RESEARCH_DIET" else 1
            assert len(matches) == expected_count
            for value in matches:
                assert abs(float(value["lower_value"]) - expected) < 1e-8
                assert value["constraint_role"] == role
                assert value["bw_g_min"] == band[0]
                assert value["bw_g_max"] == band[1]


def test_nasem_14_3_first_table_band_starts_at_zero_grams():
    migration = (ROOT.parent / "supabase/migrations/20261204193243_nasem14_3_first_band_min.sql").read_text(encoding="utf-8").lower()
    assert "requirement_values_bw_g_min_check" in migration
    assert "bw_g_min >= 0" in migration
    assert "rv.phase_code='bw_0_600'" in migration
    assert "set bw_g_min=0" in migration

def test_platform_reviewer_capability_is_service_role_only():
    migration = (ROOT.parent / "supabase/migrations/20261204203138_platform_reviewer_capability_rpc.sql").read_text(encoding="utf-8").lower()
    assert "private.adineh_actor_is_platform_source_reviewer" in migration
    assert "revoke all on function public.adineh_is_platform_source_reviewer(uuid) from public,anon,authenticated" in migration
    assert "grant execute on function public.adineh_is_platform_source_reviewer(uuid) to service_role" in migration


def test_numeric_source_read_policies_require_approval_and_commercial_license():
    migration = (ROOT.parent / "supabase/migrations/20261204210243_license_gated_numeric_source_reads.sql").read_text(encoding="utf-8").lower()
    assert "approval_status = 'approved'" in migration
    assert "sv.approval_status = 'approved'" in migration
    assert "sd.license_status in ('commercial_permitted', 'public_domain')" in migration
    assert "spv.approval_status = 'approved'" in migration
    assert "drop policy if exists added_supplement_specs_read" in migration
    assert "drop policy if exists requirement_values_read" in migration


def test_nasem_14_3_source_hash_is_derived_from_the_final_seed_not_a_premature_migration():
    migration_dir = ROOT.parent / "supabase/migrations"
    premature_hash_refresh = migration_dir / "20261204215039_nasem14_3_extract_hash_refresh.sql"
    assert not premature_hash_refresh.exists()

    seed = (ROOT.parent / "supabase/seeds/20261204_nasem_scoped_profiles.sql").read_text(encoding="utf-8")
    seed_function = (migration_dir / "20261204160258_nasem_scoped_reference.sql").read_text(encoding="utf-8").lower()
    assert '"source_id":"NASEM14_3"' in seed
    assert '"source_version_label":"2026"' in seed
    assert "extensions.digest" in seed_function
    assert "normalized_extract" in seed_function
    assert "'draft'" in seed_function
    assert "nasem source hash mismatch" in seed_function


def test_breeder_seed_is_idempotent_and_source_data_is_reproducible():
    migration = (ROOT.parent / "supabase/migrations/20261204214749_breeder_supplement_seed_idempotency.sql").read_text(encoding="utf-8").lower()
    assert "added_supplement_specs_seed_identity_uidx" in migration
    assert "on conflict do nothing" in migration
    assert "get diagnostics v_inserted = row_count" in migration
    source = json.loads((ROOT.parent / "data/requirements/breeder_profiles_v1.json").read_text(encoding="utf-8"))
    seed_sql = (ROOT.parent / "supabase/seeds/20261204_breeder_profiles.sql").read_text(encoding="utf-8")
    seed_payload = seed_sql.split("$breeder_seed$", 2)[1]
    seed = json.loads(seed_payload)
    assert source == seed
    assert len(seed["profiles"]) == 10
    assert len(seed["supplements"]) == 432


def test_breeder_seed_reconstructs_profile_scope_for_idempotent_supplement_rows():
    migration = (ROOT.parent / "supabase/migrations/20261204214945_breeder_seed_scope_idempotency.sql").read_text(encoding="utf-8").lower()
    assert "missing profile metadata for supplement profile_key" in migration
    assert "'profile_key',v_supplement->>'profile_key'" in migration
    assert "'table_number',nullif(v_profile->'scope'->>'table_number','')::integer" in migration
    assert "'market_weight_min_g',nullif(v_profile->>'market_weight_min_g','')::numeric" in migration
    assert "'market_weight_max_g',nullif(v_profile->>'market_weight_max_g','')::numeric" in migration
    assert "on conflict do nothing" in migration


def test_supabase_local_config_matches_live_postgres_and_loads_all_seeds():
    config = (ROOT.parent / "supabase/config.toml").read_text(encoding="utf-8")
    assert "major_version = 17" in config
    assert "./seeds/20261204_breeder_profiles.sql" in config
    assert "./seeds/20261204_nasem_scoped_profiles.sql" in config


def test_engine_v0102_registry_migration_matches_immutable_engine_source_report():
    migration = (ROOT.parent / "supabase/migrations/20261204211310_register_engine_v0102.sql").read_text(encoding="utf-8").lower()
    report = ROOT.parent / "docs/validation/ENGINE_SOURCE_CI_2026-12-05_v0.10.2.md"
    report_hash = hashlib.sha256(report.read_bytes()).hexdigest()
    assert "ration_analysis','0.10.2'" in migration
    assert "ration_lp','0.10.2'" in migration
    assert "1402b2316772ae3bd4147d16ada014417dc96125" in migration
    assert "approval_status='test_passed'" in migration
    assert "f199264918566747866e0bab17a811ef58a4325c5e7c840a5776307d07325697" in migration
    assert report_hash == "f199264918566747866e0bab17a811ef58a4325c5e7c840a5776307d07325697"
