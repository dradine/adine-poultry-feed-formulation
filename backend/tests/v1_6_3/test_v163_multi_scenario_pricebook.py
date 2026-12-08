from datetime import date, datetime, timezone
from dataclasses import replace
import pytest

from adineh_v163.formulation import Ingredient, NutrientConstraint, NutrientMeta
from adineh_v163.multi_scenario import (
    IngredientAvailability, IngredientQualityScore,
    generate_multi_scenario_formulations, reformulate_without_ingredients,
)
from adineh_v163.price_book import (
    PriceQuote, build_price_snapshot, normalize_price_to_irr_per_kg,
    normalize_price_to_toman_per_kg, prepare_priced_ingredients,
)
from adineh_v163.itpnews_provider import (
    ITPNEWS_PRODUCT_MAP, itpnews_record_to_quote, parse_itpnews_product_html,
    parse_jalali_date, ITPNewsMarketRecord,
)


def _ingredients():
    cp = NutrientMeta("g/kg", "as-fed", "NA")
    me = NutrientMeta("kcal/kg", "as-fed", "AMEn")
    matrix = [
        ("A", 100.0, 300.0, 3000.0),
        ("B", 104.0, 330.0, 3100.0),
        ("C", 102.0, 315.0, 3050.0),
    ]
    return [
        Ingredient(
            ingredient_id=i, cost_per_kg=cost,
            nutrients_per_kg={"CP": cpv, "AMEn": me_v},
            matrix_status="MANUAL_SCENARIO",
            nutrient_metadata={"CP": cp, "AMEn": me},
            cost_currency="IRR", evidence_class="USER_ENTERED_SCENARIO",
            source_id="USER_MANUAL_SCENARIO", source_version="test-v1",
            source_locator="test fixture",
        )
        for i, cost, cpv, me_v in matrix
    ]


def _constraints():
    return [
        NutrientConstraint("CP", minimum_per_kg=300, unit="g/kg", basis="as-fed", system_id="NA"),
        NutrientConstraint("AMEn", minimum_per_kg=3000, unit="kcal/kg", basis="as-fed", system_id="AMEn"),
    ]


def _scores():
    return {
        i: IngredientQualityScore(i, score, "APPROVED_INGREDIENT_QUALITY", "QIDX-v1",
                                  "LAB_QC", f"qc/{i}", "nutritionist", date(2026, 12, 1))
        for i, score in [("A", 50), ("B", 95), ("C", 75)]
    }


def test_multi_scenario_returns_economic_balanced_and_premium_tradeoffs():
    result = generate_multi_scenario_formulations(
        _ingredients(), _constraints(), run_mode="SCENARIO",
        balanced_max_price_premium_pct=2,
        premium_max_price_premium_pct=5,
        quality_scores=_scores(),
    )
    options = {x["label"]: x for x in result["alternatives"]}
    assert result["status"] == "MULTI_OPTION_READY"
    assert options["ECONOMIC_LEAST_COST"]["cost_per_kg"] == pytest.approx(100)
    assert options["BALANCED_COST_QUALITY"]["cost_per_kg"] == pytest.approx(102)
    assert options["PREMIUM_QUALITY"]["cost_per_kg"] == pytest.approx(104)
    assert all(x["status"] == "VALIDATED_SCENARIO" for x in options.values())
    assert all(x["production_eligible"] is False for x in options.values())


def test_target_price_and_total_budget_are_hard_caps():
    result = generate_multi_scenario_formulations(
        _ingredients(), _constraints(), run_mode="SCENARIO",
        target_price_per_kg=102.5, total_budget=10200, batch_size_kg=100,
        quality_scores=_scores(), premium_max_price_premium_pct=5,
    )
    assert result["budget_cap_per_kg"] == pytest.approx(102)
    for option in result["alternatives"]:
        if option.get("cost_per_kg") is not None:
            assert option["cost_per_kg"] <= 102 + 1e-8


def test_budget_below_minimum_reports_gap_without_relaxing_nutrients():
    result = generate_multi_scenario_formulations(
        _ingredients(), _constraints(), run_mode="SCENARIO", target_price_per_kg=90,
    )
    assert result["status"] == "BUDGET_INFEASIBLE"
    assert result["budget_diagnostic"]["minimum_feasible_cost_per_kg"] == pytest.approx(100)
    assert result["budget_diagnostic"]["shortfall_per_kg"] == pytest.approx(10)


def test_quality_option_requires_approved_quality_scores():
    result = generate_multi_scenario_formulations(_ingredients(), _constraints(), run_mode="SCENARIO")
    premium = next(x for x in result["alternatives"] if x["label"] == "PREMIUM_QUALITY")
    assert premium["status"] == "NOT_CONFIGURED"


def test_quality_score_requires_complete_provenance_and_coverage():
    bad = dict(_scores())
    bad.pop("B")
    with pytest.raises(ValueError, match="coverage"):
        generate_multi_scenario_formulations(
            _ingredients(), _constraints(), run_mode="SCENARIO", quality_scores=bad,
        )


def test_unavailable_ingredient_triggers_full_ration_reoptimization():
    ingredients = _ingredients()
    original = {"A": 1.0}
    result = reformulate_without_ingredients(
        original, ingredients, _constraints(), ["A"], run_mode="SCENARIO",
    )
    assert result["status"] == "REFORMULATED"
    assert "A" in result["removed_ingredients"]
    assert result["new_formulation"]["inclusion_fraction"].get("A", 0) == 0
    assert result["method"] == "FULL_REOPTIMIZATION_NOT_ONE_TO_ONE_SUBSTITUTION"


def test_market_confirmed_filter_excludes_unknown_availability():
    availability = {
        "A": IngredientAvailability("A", "AVAILABLE_FOR_PURCHASE", date(2026, 12, 5), source="supplier"),
        "B": IngredientAvailability("B", "UNKNOWN"),
        "C": IngredientAvailability("C", "UNAVAILABLE", date(2026, 12, 6), source="user-confirmed"),
    }
    result = generate_multi_scenario_formulations(
        _ingredients(), _constraints(), run_mode="SCENARIO",
        availability=availability, availability_mode="MARKET_CONFIRMED",
        as_of_date=date(2026, 12, 6),
    )
    assert result["excluded_ingredients"] == ["B", "C"]
    assert result["alternatives"][0]["inclusion_fraction"] == {"A": pytest.approx(1.0)}


def test_in_stock_mode_caps_max_inclusion_by_stock_to_batch_ratio():
    availability = {
        "A": IngredientAvailability("A", "IN_STOCK", date(2026, 12, 6), stock_kg=50, source="warehouse"),
        "B": IngredientAvailability("B", "IN_STOCK", date(2026, 12, 6), stock_kg=100, source="warehouse"),
        "C": IngredientAvailability("C", "IN_STOCK", date(2026, 12, 6), stock_kg=100, source="warehouse"),
    }
    result = generate_multi_scenario_formulations(
        _ingredients(), _constraints(), run_mode="SCENARIO", availability=availability,
        availability_mode="IN_STOCK", batch_size_kg=100, as_of_date=date(2026, 12, 6),
    )
    econ = result["alternatives"][0]
    assert econ["status"] == "VALIDATED_SCENARIO"
    assert econ["inclusion_fraction"]["A"] <= 0.5 + 1e-8


def test_price_normalization_rial_toman_tonne_and_bag():
    assert normalize_price_to_irr_per_kg(603500, "IRR_PER_KG") == 603500
    assert normalize_price_to_irr_per_kg(60350, "TOMAN_PER_KG") == 603500
    assert normalize_price_to_irr_per_kg(603500000, "IRR_PER_TONNE") == 603500
    assert normalize_price_to_irr_per_kg(60350000, "TOMAN_PER_TONNE") == 603500
    assert normalize_price_to_irr_per_kg(6035000, "TOMAN_PER_BAG", 100) == 603500
    assert normalize_price_to_toman_per_kg(603500, "IRR_PER_KG") == pytest.approx(60350)


def _approved_quote(quote_id, kind, value, quote_date, unit="IRR_PER_KG"):
    return PriceQuote(
        quote_id, "MAIZE_GRAIN", value, unit, quote_date, kind, "test source",
        status="APPROVED", source_id="TEST", approved_by="reviewer", approved_date=quote_date,
    )


def test_manual_override_has_priority_over_itp_market_reference():
    quotes = [
        _approved_quote("itp", "MARKET_REFERENCE", 600000, date(2026, 12, 6)),
        _approved_quote("manual", "MANUAL_OVERRIDE", 620000, date(2026, 12, 5)),
    ]
    snapshot = build_price_snapshot(quotes, as_of_date=date(2026, 12, 6),
                                    requested_variants={"MAIZE_GRAIN": None})
    assert snapshot["selected_prices_irr_per_kg"]["MAIZE_GRAIN"] == 620000
    assert snapshot["provenance"]["MAIZE_GRAIN"]["quote_id"] == "manual"


def test_stale_price_is_not_selected_by_default():
    quotes = [_approved_quote("old", "SUPPLIER_OFFER", 600000, date(2026, 11, 1))]
    snapshot = build_price_snapshot(quotes, as_of_date=date(2026, 12, 6), max_age_days=7,
                                    requested_variants={"MAIZE_GRAIN": None})
    assert snapshot["status"] == "PRICE_SNAPSHOT_INCOMPLETE"
    assert snapshot["missing_ingredient_ids"] == ["MAIZE_GRAIN"]
    assert snapshot["stale_quotes"][0]["quote_id"] == "old"


def test_generic_variant_quote_is_warned_when_used_for_specific_variant():
    quote = _approved_quote("generic", "MARKET_REFERENCE", 600000, date(2026, 12, 6))
    snapshot = build_price_snapshot([quote], as_of_date=date(2026, 12, 6),
                                    requested_variants={"MAIZE_GRAIN": "MAIZE_YELLOW_DRY"},
                                    allow_generic_variant_quote=True)
    assert snapshot["selected_prices_irr_per_kg"]["MAIZE_GRAIN"] == 600000
    assert "MAIZE_GRAIN:GENERIC_VARIANT_MARKET_PRICE_USED" in snapshot["warnings"]


def test_missing_required_price_blocks_and_optional_unpriced_can_be_excluded():
    ingredients = _ingredients()
    snapshot = {"currency": "IRR", "unit": "per_kg", "selected_prices_irr_per_kg": {"A": 100, "B": 104}}
    result = prepare_priced_ingredients(ingredients, snapshot)
    assert result["status"] == "PRICED_CANDIDATES_READY"
    assert [i.ingredient_id for i in result["ingredients"]] == ["A", "B"]
    assert "C" in result["unpriced_optional_excluded_ids"]

    blocked = prepare_priced_ingredients(
        ingredients, snapshot, optional_ingredient_enabled={"C": True},
    )
    assert blocked["status"] == "BLOCKED_MISSING_REQUIRED_PRICES"
    assert blocked["missing_required_price_ids"] == ["C"]


def test_disabled_optional_ingredient_does_not_need_price():
    ingredients = _ingredients()
    result = prepare_priced_ingredients(
        ingredients, {"currency": "IRR", "unit": "per_kg", "selected_prices_irr_per_kg": {"A": 100, "B": 104}},
        optional_ingredient_enabled={"C": False},
    )
    assert result["status"] == "PRICED_CANDIDATES_READY"
    assert result["excluded_optional_ids"] == ["C"]


def test_jalali_date_conversion_and_itpnews_html_parser():
    assert parse_jalali_date("۱۴۰۵/۰۹/۱۴") == date(2026, 12, 5)
    html = """
    <table>
      <tr><th>نام محصول</th><th>آخرین گزارش ثبت شده</th><th>حداقل</th><th>حداکثر</th><th>میانگین</th><th>تغییر</th></tr>
      <tr><td>ذرت</td><td>۱۴۰۵/۹/۱۴</td><td>۵۷۰,۰۰۰</td><td>۶۴۰,۰۰۰</td><td>۶۰۳,۵۰۰</td><td>۱,۰۰۰</td></tr>
    </table>
    """
    record = parse_itpnews_product_html(
        html, ingredient_id="MAIZE_GRAIN", product_id=13, expected_product_name="ذرت",
    )
    assert record.quote_date == date(2026, 12, 5)
    assert record.minimum_irr_per_kg == 570000
    assert record.maximum_irr_per_kg == 640000
    assert record.mean_irr_per_kg == 603500
    quote = itpnews_record_to_quote(record)
    assert quote.status == "PENDING_REVIEW"
    assert quote.quote_kind == "MARKET_REFERENCE"
    assert ITPNEWS_PRODUCT_MAP["MAIZE_GRAIN"]["product_id"] == 13


def test_itpnews_parser_rejects_bad_price_range():
    html = "<table><tr><td>ذرت</td><td>۱۴۰۵/۹/۱۴</td><td>۶۴۰۰۰۰</td><td>۵۷۰۰۰۰</td><td>۶۰۰۰۰۰</td></tr></table>"
    with pytest.raises(ValueError, match="inconsistent"):
        parse_itpnews_product_html(html, ingredient_id="MAIZE_GRAIN", product_id=13,
                                   expected_product_name="ذرت")


def test_balanced_higher_spec_retains_all_base_constraints():
    stronger_cp = NutrientConstraint("CP", minimum_per_kg=320, unit="g/kg", basis="as-fed", system_id="NA")
    result = generate_multi_scenario_formulations(
        _ingredients(), _constraints(), run_mode="SCENARIO", balanced_constraints=[stronger_cp],
    )
    balanced = next(x for x in result["alternatives"] if x["label"] == "BALANCED_HIGHER_SPEC")
    assert balanced["status"] == "VALIDATED_SCENARIO"
    assert balanced["nutrient_totals"]["CP"] >= 320 - 1e-8
    assert balanced["nutrient_totals"]["AMEn"] >= 3000 - 1e-8


def test_premium_higher_spec_retains_base_constraints_without_quality_score():
    stronger_cp = NutrientConstraint("CP", minimum_per_kg=320, unit="g/kg", basis="as-fed", system_id="NA")
    result = generate_multi_scenario_formulations(
        _ingredients(), _constraints(), run_mode="SCENARIO", premium_constraints=[stronger_cp],
    )
    premium = next(x for x in result["alternatives"] if x["label"] == "PREMIUM_HIGHER_SPEC")
    assert premium["status"] == "VALIDATED_SCENARIO"
    assert premium["nutrient_totals"]["CP"] >= 320 - 1e-8
    assert premium["nutrient_totals"]["AMEn"] >= 3000 - 1e-8


def test_required_ingredient_cannot_be_disabled():
    ingredients = _ingredients()
    ingredients[0] = Ingredient(
        ingredient_id="A", cost_per_kg=100, nutrients_per_kg={"CP": 300, "AMEn": 3000},
        min_inclusion=0.1, matrix_status="MANUAL_SCENARIO",
        nutrient_metadata={"CP": NutrientMeta("g/kg", "as-fed", "NA"),
                            "AMEn": NutrientMeta("kcal/kg", "as-fed", "AMEn")},
        cost_currency="IRR", evidence_class="USER_ENTERED_SCENARIO",
        source_id="USER_MANUAL_SCENARIO", source_version="test-v1", source_locator="test fixture",
    )
    result = prepare_priced_ingredients(
        ingredients, {"currency": "IRR", "unit": "per_kg", "selected_prices_irr_per_kg": {"A": 100, "B": 104}},
        optional_ingredient_enabled={"A": False},
    )
    assert result["status"] == "BLOCKED_REQUIRED_INGREDIENT_DISABLED"


def test_danapp_market_page_parser_handles_persian_month_and_thousands_dot():
    from adineh_v163.danapp_provider import (
        DANAPP_PRODUCT_MAP, danapp_record_to_quote, parse_danapp_market_page_html,
    )
    html = """
    <main>
      <h2>آخرین قیمت گزارش‌شده</h2>
      <p>۶۱.۶۰۰ تومان</p>
      <p>به ازای کیلوگرم</p>
      <p>تاریخ گزارش: ۷ آبان ۱۴۰۵</p>
    </main>
    """
    record = parse_danapp_market_page_html(
        html, ingredient_id="MAIZE_GRAIN", slug="corn", expected_product_name="ذرت دامی",
    )
    assert record.price_toman_per_kg == 61600
    assert record.quote_date == date(2026, 10, 29)
    quote = danapp_record_to_quote(record)
    assert quote.price_unit == "TOMAN_PER_KG"
    assert quote.status == "PENDING_REVIEW"
    assert quote.source_lineage == "DANAPP_RECORDED_DATA_ORIGIN_POSSIBLE_ITPNEWS_OVERLAP"
    assert DANAPP_PRODUCT_MAP["MAIZE_GRAIN"]["slug"] == "corn"


def test_without_quality_profile_engine_still_generates_distinct_supply_diversified_option():
    result = generate_multi_scenario_formulations(
        _ingredients(), _constraints(), run_mode="SCENARIO",
        diversified_max_price_premium_pct=5,
    )
    economic = next(x for x in result["alternatives"] if x["label"] == "ECONOMIC_LEAST_COST")
    alternative = next(x for x in result["alternatives"] if x["label"] == "BALANCED_SUPPLY_DIVERSIFIED")
    premium = next(x for x in result["alternatives"] if x["label"] == "PREMIUM_QUALITY")
    assert result["status"] == "MULTI_OPTION_READY"
    assert alternative["status"] == "VALIDATED_SCENARIO"
    assert alternative["diversification_excluded_ingredient_id"] == "A"
    assert alternative["cost_per_kg"] <= economic["cost_per_kg"] * 1.05 + 1e-8
    assert premium["status"] == "NOT_CONFIGURED"
    assert "SUPPLY_DIVERSIFICATION_NOT_A_PREMIUM_NUTRITION_CLAIM" in alternative["warnings"]


def test_end_to_end_priced_multi_scenario_uses_snapshot_and_returns_provenance():
    from adineh_v163.multi_scenario import generate_priced_multi_scenario_formulations
    snapshot = {
        "status": "PRICE_SNAPSHOT_READY",
        "as_of_date": "2026-12-06", "currency": "IRR", "unit": "per_kg", "site_id": None,
        "selected_prices_irr_per_kg": {"A": 100, "B": 104, "C": 102},
        "provenance": {
            k: {"quote_id": f"Q-{k}", "source_name": "approved manual price", "price_per_kg_irr": v}
            for k, v in {"A": 100, "B": 104, "C": 102}.items()
        },
    }
    result = generate_priced_multi_scenario_formulations(
        _ingredients(), _constraints(), snapshot, run_mode="SCENARIO",
        quality_scores=_scores(), balanced_max_price_premium_pct=2,
        premium_max_price_premium_pct=5,
    )
    assert result["status"] == "MULTI_OPTION_READY"
    assert result["price_snapshot_as_of"] == "2026-12-06"
    assert set(result["price_provenance"]) == {"A", "B", "C"}
    assert result["production_eligible"] is False


def test_end_to_end_priced_multi_scenario_blocks_missing_required_price():
    from adineh_v163.multi_scenario import generate_priced_multi_scenario_formulations
    snapshot = {"status": "PRICE_SNAPSHOT_INCOMPLETE", "currency": "IRR", "unit": "per_kg", "site_id": None, "selected_prices_irr_per_kg": {"A": 100}}
    result = generate_priced_multi_scenario_formulations(
        _ingredients(), _constraints(), snapshot, run_mode="SCENARIO",
        required_ingredient_ids=["B"],
    )
    assert result["status"] == "BLOCKED_MISSING_REQUIRED_PRICES"
    assert result["alternatives"] == []


def test_analyze_existing_ration_with_price_snapshot_reports_full_cost():
    from adineh_v163.ration_analysis import Target, analyze_ration_with_price_snapshot
    ingredients = _ingredients()
    snapshot = {
        "as_of_date": "2026-12-06",
        "selected_prices_irr_per_kg": {"A": 100, "C": 102},
        "provenance": {"A": {"quote_id": "QA"}, "C": {"quote_id": "QC"}},
    }
    report = analyze_ration_with_price_snapshot(
        {"A": 0.5, "C": 0.5}, ingredients,
        {"CP": Target(minimum=300, unit="g/kg", basis="as-fed", system_id="NA")},
        snapshot,
    )
    assert report["status"] == "PASS"
    assert report["cost_status"] == "COMPLETE"
    assert report["ingredient_cost_per_kg_feed"] == pytest.approx(101)
    assert report["cost_currency"] == "IRR"


def test_analyze_existing_ration_does_not_impute_missing_microingredient_price():
    from adineh_v163.ration_analysis import Target, analyze_ration_with_price_snapshot
    ingredients = _ingredients()
    snapshot = {"as_of_date": "2026-12-06", "selected_prices_irr_per_kg": {"A": 100}}
    report = analyze_ration_with_price_snapshot(
        {"A": 0.5, "C": 0.5}, ingredients,
        {"CP": Target(minimum=300, unit="g/kg", basis="as-fed", system_id="NA")},
        snapshot,
    )
    assert report["status"] == "PASS"
    assert report["cost_status"] == "INCOMPLETE"
    assert report["ingredient_cost_per_kg_feed"] is None
    assert report["missing_price_ingredient_ids"] == ["C"]


def test_optional_addons_default_off_but_required_premix_requires_price():
    from dataclasses import replace
    ingredients = _ingredients()
    phytase = replace(ingredients[0], ingredient_id="PHYTASE")
    ingredients_with_addon = ingredients + [phytase]
    result = prepare_priced_ingredients(
        ingredients_with_addon,
        {"currency": "IRR", "unit": "per_kg", "selected_prices_irr_per_kg": {"A": 100, "B": 104, "C": 102}},
    )
    assert result["status"] == "PRICED_CANDIDATES_READY"
    assert "PHYTASE" in result["excluded_optional_ids"]

    premix = replace(ingredients[0], ingredient_id="VITAMIN_PREMIX", min_inclusion=0.01)
    blocked = prepare_priced_ingredients(
        ingredients + [premix],
        {"currency": "IRR", "unit": "per_kg", "selected_prices_irr_per_kg": {"A": 100, "B": 104, "C": 102}},
    )
    assert blocked["status"] == "BLOCKED_MISSING_REQUIRED_PRICES"
    assert "VITAMIN_PREMIX" in blocked["missing_required_price_ids"]


def test_generic_variant_quote_is_blocked_by_default():
    quote = _approved_quote("generic-default", "SUPPLIER_OFFER", 600000, date(2026, 12, 6))
    snapshot = build_price_snapshot(
        [quote], as_of_date=date(2026, 12, 6),
        requested_variants={"MAIZE_GRAIN": "MAIZE_YELLOW_DRY"},
    )
    assert snapshot["status"] == "PRICE_SNAPSHOT_INCOMPLETE"
    assert snapshot["selected_prices_irr_per_kg"] == {}
    assert snapshot["missing_ingredient_ids"] == ["MAIZE_GRAIN"]


def test_equal_priority_same_date_quotes_require_explicit_human_selection():
    q1 = _approved_quote("supplier-1", "SUPPLIER_OFFER", 600000, date(2026, 12, 6))
    q2 = _approved_quote("supplier-2", "SUPPLIER_OFFER", 590000, date(2026, 12, 6))
    snapshot = build_price_snapshot(
        [q1, q2], as_of_date=date(2026, 12, 6),
        requested_variants={"MAIZE_GRAIN": None},
    )
    assert snapshot["status"] == "PRICE_SNAPSHOT_INCOMPLETE"
    assert snapshot["selected_prices_irr_per_kg"] == {}
    assert snapshot["ambiguous_quotes"][0]["candidate_quote_ids"] == ["supplier-1", "supplier-2"]


def test_explicit_quote_selection_resolves_ambiguous_supplier_quotes():
    q1 = _approved_quote("supplier-1", "SUPPLIER_OFFER", 600000, date(2026, 12, 6))
    q2 = _approved_quote("supplier-2", "SUPPLIER_OFFER", 590000, date(2026, 12, 6))
    snapshot = build_price_snapshot(
        [q1, q2], as_of_date=date(2026, 12, 6),
        requested_variants={"MAIZE_GRAIN": None},
        selected_quote_ids={"MAIZE_GRAIN": "supplier-2"},
    )
    assert snapshot["selected_prices_irr_per_kg"]["MAIZE_GRAIN"] == 590000


def test_unavailable_optional_ingredient_is_excluded_before_price_coverage():
    ingredients = _ingredients()
    snapshot = {"currency": "IRR", "unit": "per_kg",
                "selected_prices_irr_per_kg": {"A": 100, "B": 104}, "provenance": {}}
    result = prepare_priced_ingredients(
        ingredients, snapshot, unavailable_ingredient_ids=["C"],
    )
    assert result["status"] == "PRICED_CANDIDATES_READY"
    assert "C" in result["excluded_optional_ids"]
    assert not result["missing_required_price_ids"]


def test_required_unavailable_ingredient_blocks_even_if_price_exists():
    ingredients = _ingredients()
    snapshot = {"currency": "IRR", "unit": "per_kg",
                "selected_prices_irr_per_kg": {"A": 100, "B": 104, "C": 130}, "provenance": {}}
    result = prepare_priced_ingredients(
        ingredients, snapshot, required_ingredient_ids=["C"],
        unavailable_ingredient_ids=["C"],
    )
    assert result["status"] == "BLOCKED_REQUIRED_INGREDIENT_UNAVAILABLE"


def test_expired_supplier_offer_is_not_selected_for_price_snapshot():
    quote = _approved_quote("expired-offer", "SUPPLIER_OFFER", 600000, date(2026, 12, 1))
    quote = replace(quote, valid_until=date(2026, 12, 5))
    snapshot = build_price_snapshot(
        [quote], as_of_date=date(2026, 12, 6),
        requested_variants={"MAIZE_GRAIN": None},
    )
    assert snapshot["status"] == "PRICE_SNAPSHOT_INCOMPLETE"
    assert snapshot["rejected_quotes"][0]["reason"] == "CONTRACT_OR_OFFER_EXPIRED"


def test_itpnews_public_quote_keeps_portal_unit_ambiguity_and_pending_review():
    from adineh_v163.itpnews_provider import ITPNewsMarketRecord, itpnews_record_to_quote
    record = ITPNewsMarketRecord(
        ingredient_id="MAIZE_GRAIN", product_id=12, product_name="Corn",
        jalali_date="1405/09/10", quote_date=date(2026, 12, 1),
        minimum_irr_per_kg=500000, maximum_irr_per_kg=600000, mean_irr_per_kg=550000,
        source_url="https://price.itpnews.com/12/chart",
        observed_at=datetime(2026, 12, 1, tzinfo=timezone.utc),
    )
    quote = itpnews_record_to_quote(record)
    assert quote.status == "PENDING_REVIEW"
    assert quote.unit_status == "PORTAL_UNIT_NOT_EXPLICIT"
    with pytest.raises(ValueError, match="unconfirmed unit assumption"):
        replace(quote, status="APPROVED", approved_by="reviewer", approved_date=date(2026, 12, 2)).validate()


def test_price_sensitivity_fully_resolves_each_price_case():
    from adineh_v163.price_sensitivity import run_price_sensitivity
    ingredients = _ingredients()
    constraints = _constraints()
    snapshot = {
        "status": "PRICE_SNAPSHOT_READY", "currency": "IRR", "unit": "per_kg",
        "as_of_date": "2026-12-06",
        "selected_prices_irr_per_kg": {"A": 100, "B": 104, "C": 130},
        "provenance": {
            k: {"quote_id": f"Q-{k}", "quote_kind": "SUPPLIER_OFFER",
                "quote_status": "APPROVED", "variant_id": None}
            for k in ("A", "B", "C")
        },
    }
    result = run_price_sensitivity(
        ingredients, constraints, snapshot,
        scenarios={"BASE": {}, "HIGH_A": {"A": 1.2}},
        scenario_kind="MULTIPLIER", run_mode="SCENARIO",
    )
    assert result["status"] == "PRICE_SENSITIVITY_COMPLETE"
    assert result["scenarios"]["BASE"]["alternatives"]
    assert result["production_eligible"] is False


def test_site_specific_price_quotes_cannot_leak_across_feed_mills():
    quote = replace(_approved_quote("site-q", "SUPPLIER_OFFER", 600000, date(2026, 12, 6)), site_id="MILL_A")
    wrong_site = build_price_snapshot(
        [quote], as_of_date=date(2026, 12, 6),
        requested_variants={"MAIZE_GRAIN": None}, site_id="MILL_B",
    )
    assert wrong_site["status"] == "PRICE_SNAPSHOT_INCOMPLETE"
    assert wrong_site["rejected_quotes"][0]["reason"] == "SITE_ID_MISMATCH"
    right_site = build_price_snapshot(
        [quote], as_of_date=date(2026, 12, 6),
        requested_variants={"MAIZE_GRAIN": None}, site_id="MILL_A",
    )
    assert right_site["status"] == "PRICE_SNAPSHOT_READY"


def test_approved_public_market_reference_is_still_blocked_for_operational_cost():
    quote = _approved_quote("public-market", "MARKET_REFERENCE", 600000, date(2026, 12, 6))
    snapshot = build_price_snapshot(
        [quote], as_of_date=date(2026, 12, 6),
        requested_variants={"MAIZE_GRAIN": None},
    )
    ingredient = Ingredient(
        "MAIZE_GRAIN", 100, {"CP": 80}, cost_currency="IRR",
        nutrient_metadata={"CP": NutrientMeta("g/kg", "as-fed", "NA")},
    )
    result = prepare_priced_ingredients([ingredient], snapshot, run_mode="OPERATIONAL")
    assert result["status"] == "BLOCKED_MARKET_REFERENCE_FOR_OPERATIONAL_COST"


def test_operational_supplier_offer_requires_approved_fresh_ir_per_kg_snapshot():
    quote = _approved_quote("operational-supplier", "SUPPLIER_OFFER", 600000, date(2026, 12, 6))
    snapshot = build_price_snapshot(
        [quote], as_of_date=date(2026, 12, 6),
        requested_variants={"MAIZE_GRAIN": None}, max_age_days=7,
    )
    ingredient = Ingredient(
        "MAIZE_GRAIN", 100, {"CP": 80}, cost_currency="IRR",
        nutrient_metadata={"CP": NutrientMeta("g/kg", "as-fed", "NA")},
    )
    result = prepare_priced_ingredients([ingredient], snapshot, run_mode="OPERATIONAL")
    assert result["status"] == "PRICED_CANDIDATES_READY"


def test_operational_price_snapshot_rejects_stale_quotes_even_if_stale_opt_in_used():
    quote = _approved_quote("stale-supplier", "SUPPLIER_OFFER", 600000, date(2026, 11, 1))
    snapshot = build_price_snapshot(
        [quote], as_of_date=date(2026, 12, 6), requested_variants={"MAIZE_GRAIN": None},
        max_age_days=7, allow_stale=True,
    )
    ingredient = Ingredient(
        "MAIZE_GRAIN", 100, {"CP": 80}, cost_currency="IRR",
        nutrient_metadata={"CP": NutrientMeta("g/kg", "as-fed", "NA")},
    )
    result = prepare_priced_ingredients([ingredient], snapshot, run_mode="OPERATIONAL")
    assert result["status"] == "BLOCKED_PRICE_PROVENANCE_INVALID"


def test_operational_invoice_price_requires_exact_lot_id():
    quote = replace(_approved_quote("invoice-lot", "INVOICE_HISTORY", 600000, date(2026, 12, 6)), lot_id="LOT-A")
    snapshot = build_price_snapshot(
        [quote], as_of_date=date(2026, 12, 6), requested_variants={"MAIZE_GRAIN": None},
    )
    ingredient = Ingredient(
        "MAIZE_GRAIN", 100, {"CP": 80}, cost_currency="IRR", lot_id="LOT-B",
        nutrient_metadata={"CP": NutrientMeta("g/kg", "as-fed", "NA")},
    )
    result = prepare_priced_ingredients([ingredient], snapshot, run_mode="OPERATIONAL")
    assert result["status"] == "BLOCKED_PRICE_PROVENANCE_INVALID"
