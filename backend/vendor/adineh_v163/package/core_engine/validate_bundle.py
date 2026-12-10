from pathlib import Path
import csv
import hashlib
import json
import sys

ROOT = Path(__file__).parent
checks = {
    "data/nasem2026/table14_1_cobb500_daily_lysine.csv": 56,
    "data/nasem2026/table14_2_sid_aa_ratios.csv": 11,
    "data/nasem2026/table14_3_sid_aa_bw_bands.csv": 55,
    "data/nasem2026/table14_5_vitamins_minerals_cell_level.csv": 125,
    "data/nasem2026/nasem_table14_6_audited.csv": 44,
    "data/nasem2026/nasem_table14_7_audited.csv": 43,
    "data/nasem2026/nasem_table14_4_rawpages.csv": 31,
    "data/nasem2026/nasem_table14_7_rawpages.csv": 11,
    "data/nasem2026/nasem_table5_1_vitaminconversions.csv": 23,
    "data/nasem2026/nasem_table20_2_ingredients.csv": 98,
    "data/nasem2026/nasem_table14_7_endpointmap.csv": 114,
    "data/nasem2026/nasem_table14_6_anomalies.csv": 5,
    "data/ingredient_priors/nasem_table3_1_digestibility_priors.csv": 266,
    "data/ingredient_priors/nasem_appendix_c3_energy_estimates.csv": 68,
    "data/ingredient_priors/nasem_table6_1_mineral_sources.csv": 22,
    "data/growth/sakomura_2026_broiler_growth_parameters.csv": 24,
    "data/growth/sakomura_2026_allometry_log_intercepts.csv": 18,
    "data/growth/solka_2026_weekly_performance.csv": 45,
    "data/growth/prestarter_evidence_registry.csv": 1,
    "data/breeder_nutrition_specs_2022_generated.csv": 1239,
    "data/breeder_nutrition_specs.csv": 1447,
    "data/benchmark_diets/cobb500_phytogenic_ne_2026_formulations.csv": 60,
    "data/benchmark_diets/cobb500_phytogenic_ne_2026_nutrients.csv": 60,
    "data/benchmark_diets/ross308_iran_zinc_2024_formulations.csv": 36,
    "data/benchmark_diets/ross308_iran_zinc_2024_nutrients.csv": 27,
    "data/arian_broiler_nutrition_1399.csv": 208,
    "data/arian_table17_detailed_1399.csv": 80,
    "data/arian_single_stage_premix_1399.csv": 19,
    "data/arian_performance_reference_1399.csv": 6,
    "data/arian_performance_weekly_derived_1399.csv": 6,
    "data/ingredient_priors/evonik_2025_global_ingredient_priors.csv": 60,
    "data/ingredient_priors/evonik_2025_poultry_digestibility_coefficients.csv": 12,
    "data/ingredient_priors/evonik_2025_quality_indicators.csv": 7,
    "data/ingredient_priors/feedipedia_global_priors.csv": 12,
    "data/itpnews_product_mapping.csv": 18,
    "data/itpnews_research_snapshot_1405-09-15.csv": 16,
    "data/ingredient_costing_policy.csv": 41,
    "data/price_source_registry.csv": 7,
    "data/software_benchmark_sources.csv": 10,
    "data/feature_parity_matrix.csv": 41,
    "data/danapp_product_mapping.csv": 13,
    "data/supplier_quote_leads.csv": 1,
}
errors = []
for rel, expected in checks.items():
    p = ROOT / rel
    if not p.exists():
        errors.append(f"MISSING {rel}")
        continue
    with p.open(encoding="utf-8-sig", newline="") as f:
        n = sum(1 for _ in csv.DictReader(f))
    if n != expected:
        errors.append(f"COUNT {rel}: {n} != {expected}")

# Source provenance and exact composite keys.
master_path = ROOT / "data/breeder_nutrition_specs.csv"
if master_path.exists():
    with master_path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    keys = []
    for i, r in enumerate(rows, 2):
        for k in (
            "source_id", "source_version", "source_locator", "nutrient_id",
            "unit", "basis", "nutrient_system", "digestibility_system", "energy_system",
            "energy_normalization_system", "ratio_reference_system",
        ):
            if not r.get(k):
                errors.append(f"EMPTY {k} breeder row {i}")
        nutrient_id = r["nutrient_id"]
        if nutrient_id.startswith("SID_") and r["digestibility_system"] != "SID":
            errors.append(f"SID metadata mismatch at breeder row {i}")
        if nutrient_id.startswith("DIG_") and r["digestibility_system"] != "digestible_unspecified":
            errors.append(f"DIG metadata mismatch at breeder row {i}")
        if nutrient_id in {"TOTAL_LYS", "TOTAL_MET", "TOTAL_MET_CYS", "TOTAL_VAL", "TOTAL_ILE", "TOTAL_ARG", "TOTAL_TRP", "TOTAL_THR", "TOTAL_LEU"} and r["digestibility_system"] != "total":
            errors.append(f"total-AA metadata mismatch at breeder row {i}")
        if nutrient_id == "TOTAL_CA" and r["digestibility_system"] != "not_applicable":
            errors.append(f"total calcium incorrectly tagged as amino-acid digestibility at breeder row {i}")
        if r["basis"] == "per 1000 kcal ME" and r["energy_normalization_system"] != "ME":
            errors.append(f"energy-normalization metadata mismatch at breeder row {i}")
        if nutrient_id in {"ME", "AMEN"} and r["energy_system"] == "not_applicable":
            errors.append(f"energy-system metadata missing at breeder row {i}")
        keys.append((
            r["strain_product_id"], r["source_version"], r["market_weight_class"],
            r["phase"], r["nutrient_id"], r["source_table"],
        ))
    if len(keys) != len(set(keys)):
        errors.append("DUPLICATE breeder specification composite key")

# Arian source-version and exact table coverage.
arian = [r for r in rows if r["strain_product_id"] == "ARIAN_BROILER"]
if len(arian) != 208:
    errors.append(f"Arian profile row count {len(arian)} != 208")
if any(r["source_version"] != "1399" for r in arian):
    errors.append("Arian profile has a mixed/incorrect source version")
if any(r["digestibility_system"] != "digestible_unspecified" for r in arian if r["nutrient_id"].startswith("DIG_")):
    errors.append("Arian digestible amino acids were incorrectly relabelled SID")
if any(r["energy_system"] != "ME_UNSPECIFIED" for r in arian if r["nutrient_id"] == "ME"):
    errors.append("Arian ME was incorrectly relabelled AME/AMEn or generic ME")
if any(r["basis"] not in {"per_kg_diet_as_reported", "ratio_to_digestible_lysine"} for r in arian):
    errors.append("Arian source-reported diet/ratio basis was silently changed")


# Published recipe benchmark guardrails: preserve source totals and block incomplete ingredient matrices.
with (ROOT / "data/benchmark_diets/cobb500_phytogenic_ne_2026_formulations.csv").open(encoding="utf-8-sig", newline="") as f:
    cobb_formulas = list(csv.DictReader(f))
cobb_totals = {}
for r in cobb_formulas:
    cobb_totals[r["phase"]] = cobb_totals.get(r["phase"], 0.0) + float(r["inclusion_pct"])
if len(cobb_formulas) != 60 or any(r["solver_eligible"].lower() != "false" for r in cobb_formulas):
    errors.append("Cobb 500 published recipe benchmark row count/solver quarantine invalid")
for phase, expected in {"STARTER": 99.998, "GROWER": 100.055, "FINISHER": 100.064}.items():
    if abs(cobb_totals.get(phase, 0.0) - expected) > 1e-6:
        errors.append(f"Cobb 500 published formula source sum changed for {phase}")
if abs(cobb_totals.get("GROWER", 0.0) - 100.0) <= 0.02 or abs(cobb_totals.get("FINISHER", 0.0) - 100.0) <= 0.02:
    errors.append("Cobb 500 grower/finisher transcription discrepancy was silently normalized")

with (ROOT / "data/benchmark_diets/ross308_iran_zinc_2024_formulations.csv").open(encoding="utf-8-sig", newline="") as f:
    ross_formulas = list(csv.DictReader(f))
ross_totals = {}
for r in ross_formulas:
    ross_totals[r["phase"]] = ross_totals.get(r["phase"], 0.0) + float(r["inclusion_pct"])
if len(ross_formulas) != 36 or any(abs(v - 100.0) > 0.02 for v in ross_totals.values()):
    errors.append("Ross 308 published formula benchmark mass balance invalid")
if any(r["solver_eligible"].lower() != "false" for r in ross_formulas):
    errors.append("Ross 308 literature formula must remain solver-ineligible")

# Source class distribution: only 14 empirical cells in Table 14-5.
with (ROOT / "data/nasem2026/table14_5_vitamins_minerals_cell_level.csv").open(encoding="utf-8-sig", newline="") as f:
    rows145 = list(csv.DictReader(f))
empirical = sum(r["interpretation_class"] == "Empirical_Minimum" for r in rows145)
if empirical != 14:
    errors.append(f"Table 14-5 empirical count {empirical} !=14")

# Source registry IDs must be unique and include core sources.
with (ROOT / "data/source_register.csv").open(encoding="utf-8-sig", newline="") as f:
    source_rows = list(csv.DictReader(f))
source_ids = [r["source_id"] for r in source_rows]
if len(source_ids) != len(set(source_ids)):
    errors.append("DUPLICATE source_id")
for required in ("EVONIK_FEED_REPORT_2025", "NASEM_2026", "ARIAN_BROILER_GUIDE_1399", "SOLKA_2026_DOI_10.1007_S11259_025_10973_9", "IVANOVICH_2017", "IR_POCKET_2025"):
    if required not in source_ids:
        errors.append(f"MISSING source registry entry {required}")

# Strain registry must include Arian and distinguish it from proxies.
with (ROOT / "data/strain_product_registry.csv").open(encoding="utf-8-sig", newline="") as f:
    strain_rows = list(csv.DictReader(f))
arian_reg = [r for r in strain_rows if r["strain_product_id"] == "ARIAN_BROILER"]
if len(arian_reg) != 1 or arian_reg[0].get("source_version") != "1399":
    errors.append("ARIAN_BROILER strain registry record missing or not version-locked")


# Arian weekly source points and single-stage premix adjustment.
with (ROOT / "data/arian_performance_reference_1399.csv").open(encoding="utf-8-sig", newline="") as f:
    arian_perf = list(csv.DictReader(f))
if [int(r["age_day"]) for r in arian_perf] != [7, 14, 21, 28, 35, 42]:
    errors.append("Arian performance weekly ages differ from source Table 25")
if any(r["sex_basis"] != "MIXED_MALE_FEMALE" for r in arian_perf):
    errors.append("Arian performance sex basis is not mixed-sex as source")
with (ROOT / "data/arian_single_stage_premix_1399.csv").open(encoding="utf-8-sig", newline="") as f:
    premix = list(csv.DictReader(f))
if len(premix) != 19 or any(float(r["early_age_multiplier"]) != 1.2 for r in premix):
    errors.append("Arian Table 19 premix rows or 1.20 early-age multiplier are inconsistent")


# Data-entry templates must preserve traceability and units.
template_requirements = {
    "data/ingredient_lot_assay_template.csv": {
        "ingredient_id", "lot_code", "analyte_id", "value", "unit", "basis", "system_id",
        "method_id", "laboratory", "sample_date", "sample_n", "uncertainty_sd",
        "lod", "loq", "approval_status", "source_document_id", "source_locator",
        "reviewer", "review_date",
    },
    "data/manual_scientific_override_template.csv": {
        "nutrient_id", "value", "unit", "basis", "system_id", "source_id",
        "source_version", "source_locator", "entered_by", "reviewed_by", "reason", "approval_status",
    },
    "data/price_quote_import_template.csv": {
        "quote_id", "ingredient_id", "variant_id", "price_value", "price_unit",
        "quote_date_gregorian", "valid_until_gregorian", "quote_kind", "source_id", "lot_id",
        "source_name", "source_lineage", "unit_status", "site_id", "status", "approved_by",
    },
    "data/ingredient_availability_template.csv": {
        "ingredient_id", "variant_id", "lot_id", "availability_status", "stock_kg", "max_purchase_kg",
        "minimum_order_kg", "pack_size_kg", "supplier", "region", "checked_date",
        "stock_source_locator", "supplier_offer_quote_id", "site_id", "source",
    },
    "data/ingredient_quality_score_template.csv": {
        "ingredient_id", "variant_id", "scope_type", "lot_id", "score", "score_type",
        "method_version", "direction", "score_unit", "sample_date", "source_id",
        "source_locator", "approved_by", "approved_date", "status",
    },
    "data/ingredient_nutrient_interval_template.csv": {
        "ingredient_id", "variant_id", "lot_id", "nutrient_id", "lower_per_kg", "upper_per_kg",
        "unit", "basis", "nutrient_system_id", "scope_type", "interval_semantics", "method",
        "replicate_n", "sample_date", "source_id", "source_locator", "status", "approved_by", "approved_date",
    },
    "data/growth/compensatory_growth_calibration_template.csv": {
        "farm_id", "flock_id", "strain_product_id", "sex_basis", "protocol_id", "age_day",
        "bp_potential_model_id", "bp_potential_source_id", "bpd_base_model_id", "aa_limit_model_id",
        "energy_limit_model_id", "physiology_cap_model_id", "bp_potential_kg", "bp_actual_kg", "bpd_base_g_day", "bpd_cap_g_day",
        "aa_limit_g_day", "energy_limit_g_day", "physiology_cap_g_day", "observed_bpd_g_day", "body_protein_method",
    },
    "data/growth/flock_daily_growth_data_template.csv": {
        "farm_id", "flock_id", "date", "age_day", "feed_offered_kg", "feed_residual_kg", "feed_waste_kg",
        "sample_weight_n", "sample_weight_mean_g", "sample_weight_sd_g", "temperature_c_mean", "diet_formula_id", "ingredient_lot_ids",
    },
    "data/ingredient_procurement_availability_template.csv": {
        "ingredient_id", "variant_id", "lot_id", "availability_status", "stock_kg", "max_purchase_kg",
        "minimum_order_kg", "pack_size_kg", "supplier", "region", "checked_date",
        "stock_source_locator", "supplier_offer_quote_id", "site_id", "source",
    },
    "data/manual_ingredient_entry_template.csv": {
        "ingredient_id", "ingredient_name_fa", "ingredient_category", "grade_or_variant",
        "variant_id", "cost_per_kg", "cost_currency", "nutrients_per_kg_json",
        "nutrient_metadata_json", "source_id", "source_version", "source_locator", "reason",
    },
    "data/manual_formula_template.csv": {
        "formula_id", "ingredient_id", "inclusion_percent", "locked", "override_reason",
    },
    "data/mixing_sheet_actual_weigh_template.csv": {
        "mixing_sheet_id", "batch_no", "ingredient_id", "expected_kg", "rounded_target_kg",
        "actual_weighed_kg", "weighed_by", "weighed_at_utc", "site_id",
    },
}
for rel, required_columns in template_requirements.items():
    with (ROOT / rel).open(encoding="utf-8-sig", newline="") as f:
        header = set(next(csv.reader(f)))
    missing_columns = required_columns - header
    if missing_columns:
        errors.append(f"{rel} missing traceability columns: {sorted(missing_columns)}")


# Market-price and optional ingredient guardrails.
with (ROOT / "data/price_source_registry.csv").open(encoding="utf-8-sig", newline="") as f:
    price_sources = list(csv.DictReader(f))
if any(r["auto_apply_to_solver"].lower() != "false" for r in price_sources):
    errors.append("a public/manual price source is configured to auto-apply without review")
price_source_ids = {r["source_id"] for r in price_sources}
if not {"ITPNEWS_PUBLIC_PRICE_PORTAL", "DANAPP_PUBLIC_MARKET_REFERENCE", "USER_MANUAL_PRICE", "SUPPLIER_QUOTATION"}.issubset(price_source_ids):
    errors.append("price source registry is missing ITPNews, DanApp, manual or supplier source")
with (ROOT / "data/itpnews_research_snapshot_1405-09-15.csv").open(encoding="utf-8-sig", newline="") as f:
    itp_rows = list(csv.DictReader(f))
if any(r["quote_status"] != "PENDING_REVIEW" or r["auto_apply_to_solver"].lower() != "false" for r in itp_rows):
    errors.append("ITPNews research snapshot must remain pending review and non-operational")

# Optional microingredient defaults must never silently include unpriced additives.
with (ROOT / "data/ingredient_costing_policy.csv").open(encoding="utf-8-sig", newline="") as f:
    costing_policy = {r["ingredient_id"]: r for r in csv.DictReader(f)}
for ingredient_id in ("PHYTASE", "XYLANASE", "PROTEASE", "TOXIN_BINDER", "BETAINE"):
    if ingredient_id not in costing_policy or costing_policy[ingredient_id]["default_enabled"].lower() != "false":
        errors.append(f"optional additive {ingredient_id} must default off")
for ingredient_id in ("VITAMIN_PREMIX", "MINERAL_PREMIX"):
    if ingredient_id not in costing_policy or costing_policy[ingredient_id]["default_enabled"] != "PHASE_PROFILE_CONTROLLED":
        errors.append(f"premix {ingredient_id} must be phase-profile controlled")
with (ROOT / "data/supplier_quote_leads.csv").open(encoding="utf-8-sig", newline="") as f:
    supplier_leads = list(csv.DictReader(f))
if any(r["public_price_available"].lower() != "false" for r in supplier_leads):
    errors.append("supplier lead without public price must not claim public price availability")

# v1.5 manual workbench, advanced optimization, site, audit and benchmark assets.
for rel in (
    "src/adineh/multi_scenario.py", "src/adineh/price_book.py",
    "src/adineh/itpnews_provider.py", "src/adineh/danapp_provider.py",
    "src/adineh/manual_workbench.py", "src/adineh/mixing_sheet.py",
    "src/adineh/price_sensitivity.py", "src/adineh/price_forecast.py",
    "src/adineh/robust_formulation.py", "src/adineh/multi_blend.py",
    "src/adineh/premix.py", "src/adineh/enzyme_response.py",
    "src/adineh/infeasibility.py", "src/adineh/parametric_sweep.py",
    "src/adineh/formula_report.py", "src/adineh/nutrient_equations.py",
    "src/adineh/true_protein.py", "src/adineh/ingredient_selection.py",
    "src/adineh/multi_parametric.py", "src/adineh/ingredient_entry_price.py",
    "src/adineh/empirical_risk.py", "src/adineh/feed_economics.py",
    "src/adineh/stock_projection.py", "src/adineh/pellet_quality.py",
    "src/adineh/quadratic_response.py",
    "supabase/migrations/0003_multi_scenario_price_market.sql",
    "supabase/migrations/0004_manual_workbench_and_mixing.sql",
    "supabase/migrations/0005_interval_robustness_multiblend_procurement.sql",
    "supabase/migrations/0006_feed_mill_sites_approvals_release_gates.sql",
    "supabase/migrations/0007_v16_operations_risk_costing.sql",
    "docs/COMPETITIVE_BENCHMARK_UFFDA_WUFFDA_UFFDAU_FEEDSOFT_FA.md",
    "docs/MANUAL_WORKBENCH_AND_EXPERT_OVERRIDE_FA.md",
    "docs/API_CONTRACT_V1_6_FA.md", "docs/USER_WORKFLOW_V1_6_FA.md",
    "docs/DEVELOPER_HANDOFF_V1_6_FA.md",
    "data/software_benchmark_sources.csv", "data/feature_parity_matrix.csv",
    "data/manual_ingredient_entry_template.csv", "data/manual_formula_template.csv",
    "data/mixing_sheet_actual_weigh_template.csv", "data/ingredient_nutrient_interval_template.csv",
    "data/ingredient_procurement_availability_template.csv",
    "data/formulation_workbench_request_template.json",
    "data/price_sensitivity_scenario_template.json", "data/multi_blend_request_template.json",
    "data/multi_parametric_scenario_template.json",
    "data/finished_feed_costing_template.json",
    "data/stock_projection_template.json",
    "data/empirical_risk_analysis_template.json",
    "data/pellet_mill_screen_template.json",
    "data/pellet_mill_ingredient_profile_template.csv",
    "data/ingredient_entry_price_candidates_template.csv",
):
    if not (ROOT / rel).exists():
        errors.append(f"MISSING v1.5 asset {rel}")

# Price source registry and public-market unit ambiguity guardrails.
with (ROOT / "data/price_source_registry.csv").open(encoding="utf-8-sig", newline="") as f:
    price_sources = list(csv.DictReader(f))
price_source_ids = [r["source_id"] for r in price_sources]
if len(price_source_ids) != len(set(price_source_ids)):
    errors.append("duplicate price source IDs")
for required_id in ("ITPNEWS_PUBLIC_PRICE_PORTAL", "DANAPP_PUBLIC_MARKET_REFERENCE", "USER_MANUAL_PRICE", "SUPPLIER_OFFER", "INVOICE_HISTORY"):
    if required_id not in price_source_ids:
        errors.append(f"missing price source {required_id}")
if any(r["auto_apply_to_solver"].lower() != "false" for r in price_sources if r["source_type"] in {"MARKET_REFERENCE", "MANUAL_OVERRIDE", "SUPPLIER_OFFER", "INVOICE_HISTORY"}):
    errors.append("price source registry must not auto-apply unreviewed sources")
with (ROOT / "data/itpnews_research_snapshot_1405-09-15.csv").open(encoding="utf-8-sig", newline="") as f:
    itp_rows = list(csv.DictReader(f))
if any(r.get("unit_status") != "PORTAL_UNIT_NOT_EXPLICIT" or r.get("human_review_required", "").lower() != "true" for r in itp_rows):
    errors.append("ITPNews snapshot must preserve public-table unit ambiguity")

# Scenario template must keep generic variant data opt-in false.
try:
    with (ROOT / "data/formulation_workbench_request_template.json").open(encoding="utf-8") as f:
        workbench_request = json.load(f)
    if workbench_request.get("allow_generic_variant_availability") is not False:
        errors.append("generic variant availability must default false")
    if not isinstance(workbench_request.get("manual_edits"), dict):
        errors.append("manual_edits object missing from workbench request template")
except Exception as exc:
    errors.append(f"invalid formulation workbench request template: {type(exc).__name__}: {exc}")

# v1.6 JSON templates must be valid and preserve explicit/manual-only assumptions.
for rel in (
    "data/multi_parametric_scenario_template.json",
    "data/finished_feed_costing_template.json",
    "data/stock_projection_template.json",
    "data/empirical_risk_analysis_template.json",
    "data/pellet_mill_screen_template.json",
    "data/quadratic_response_model_template.json",
):
    try:
        with (ROOT / rel).open(encoding="utf-8") as f:
            json.load(f)
    except Exception as exc:
        errors.append(f"invalid v1.6 template {rel}: {type(exc).__name__}: {exc}")

# Developer handoff and production gates are intentionally separate.
with (ROOT / "data/handoff_gate_status.csv").open(encoding="utf-8-sig", newline="") as f:
    gate_rows = list(csv.DictReader(f))
internal = [r for r in gate_rows if r["decision_type"] == "developer_handoff"]
external = [r for r in gate_rows if r["decision_type"] == "production_release"]
integration = [r for r in gate_rows if r["decision_type"] == "application_integration"]
if len(internal) != 26 or any(r["status"] != "PASS" for r in internal):
    errors.append("developer handoff gates are incomplete or not all PASS")
if len(integration) != 4 or any(r["status"] != "DEFERRED" for r in integration):
    errors.append("application integration gates must remain explicitly DEFERRED")
if len(external) != 5 or any(r["status"] != "DEFERRED" for r in external):
    errors.append("production validation gates must remain explicitly DEFERRED in this handoff build")

# Version metadata must agree.
with (ROOT / "pyproject.toml").open(encoding="utf-8") as f:
    pyproject = f.read()
with (ROOT / "src/adineh/__init__.py").open(encoding="utf-8") as f:
    init_py = f.read()
if 'version = "1.6.3"' not in pyproject or '__version__ = "1.6.3"' not in init_py:
    errors.append("package version metadata is not synchronized to 1.6.3")
if (ROOT / "data/breeder_nutrition_specs_2022.csv").exists():
    errors.append("obsolete breeder_nutrition_specs_2022.csv remains; use versioned master")

# Key source assets included for handoff reproducibility.
required_assets = [
    "data/source_reference/Adineh_NASEM2026_Reference_v0_5_5_ArchitectureReady.xlsx",
    "sources/arian/Arian_Broiler_Rearing_Guide_1399_user_supplied.pdf",
    "docs/ARIAN_CATALOG_EXTRACTION_FA.md",
    "docs/DEVELOPER_HANDOFF_FA.md",
    "docs/DEVELOPER_HANDOFF_V1_6_FA.md",
    "data/handoff_gate_status.csv",
]
for rel in required_assets:
    if not (ROOT / rel).exists():
        errors.append(f"MISSING ASSET {rel}")

# Manifest hashes are checked for every listed file, and every package file must be listed.
manifest = ROOT / "MANIFEST_SHA256.csv"
if manifest.exists():
    with manifest.open(encoding="utf-8-sig", newline="") as f:
        entries = list(csv.DictReader(f))
    manifest_paths = [row["path"] for row in entries]
    if len(manifest_paths) != len(set(manifest_paths)):
        errors.append("MANIFEST contains duplicate paths")
    expected_paths = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path == manifest:
            continue
        rel_parts = path.relative_to(ROOT).parts
        if any(part in {"__pycache__", ".pytest_cache", ".ruff_cache", ".git"} for part in rel_parts):
            continue
        if path.name in {".coverage"} or path.suffix in {".pyc", ".pyo"}:
            continue
        expected_paths.append(path.relative_to(ROOT).as_posix())
    if set(expected_paths) != set(manifest_paths):
        missing = sorted(set(expected_paths) - set(manifest_paths))
        stale = sorted(set(manifest_paths) - set(expected_paths))
        if missing:
            errors.append(f"MANIFEST omits files: {missing[:10]}")
        if stale:
            errors.append(f"MANIFEST references absent files: {stale[:10]}")
    for row in entries:
        target = ROOT / row["path"]
        if not target.exists():
            errors.append(f"MANIFEST MISSING {row['path']}")
            continue
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        if digest != row["sha256"]:
            errors.append(f"MANIFEST HASH MISMATCH {row['path']}")
else:
    errors.append("MANIFEST_SHA256.csv missing")

if errors:
    print("FAIL")
    print("\n".join(errors))
    sys.exit(1)
print("PASS")
for k, v in checks.items():
    print(f"{v:>4} rows | {k}")
print(f"{empirical:>4} empirical cells / 125 Table 14-5 cells")
print(f"{len(arian):>4} Arian version-locked nutrient rows (guide 1399)")
