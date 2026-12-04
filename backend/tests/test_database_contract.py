from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATABASE = (ROOT / "src/adineh/database.py").read_text(encoding="utf-8")
SCHEMA = (ROOT / "src/adineh/schemas.py").read_text(encoding="utf-8")


def test_lot_price_reader_uses_the_live_schema_column():
    assert '"price_source"' in DATABASE
    assert '"source_note"' not in DATABASE
    assert 'source_id=str(price.get("price_source") or "INGREDIENT_LOT_PRICE")' in DATABASE


def test_engine_requirement_profiles_are_loaded_only_from_approved_sources_for_execution():
    assert '"approval_status": "in.(approved,draft)" if include_draft else "eq.approved"' in DATABASE
    assert '"source_versions.approval_status": "in.(approved,draft)" if include_draft else "eq.approved"' in DATABASE
    assert '"strain_profile_versions.approval_status": "in.(approved,draft)" if include_draft else "eq.approved"' in DATABASE


def test_ingredient_matrix_requires_verified_lots_approved_analyses_and_valid_prices():
    assert '"status") != "verified"' in DATABASE
    assert '"review_status":"eq.approved"' in DATABASE
    assert '"superseded_at":"is.null"' in DATABASE
    assert '"valid_from"' in DATABASE and '"valid_until"' in DATABASE


def test_requirement_payload_carries_source_license_and_scope_approval():
    assert '"license_status": source.get("license_status", "unknown")' in DATABASE
    assert '"strain_profile_approval_status": strain.get("approval_status", "unknown")' in DATABASE
    assert 'class RequirementResolutionRequest' in SCHEMA
