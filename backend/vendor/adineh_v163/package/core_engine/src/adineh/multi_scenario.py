"""Multi-scenario broiler feed formulation with price/budget caps and availability filters.

The module deliberately separates hard nutritional constraints from economic objectives.
A missing ingredient is handled by excluding it and re-solving the complete ration; it is
never replaced kilogram-for-kilogram by a presumed equivalent.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date
from typing import Mapping, Sequence
import math

from .formulation import (
    FormulationError, FormulationResult, Ingredient, NutrientConstraint,
    RatioConstraint, solve_least_cost,
)
from .validator import validate_formula
from .price_book import prepare_priced_ingredients


_AVAILABILITY_STATUSES = {
    "AVAILABLE_FOR_PURCHASE", "IN_STOCK", "LIMITED", "UNAVAILABLE", "UNKNOWN"
}
_AVAILABILITY_MODES = {"IGNORE", "MARKET_CONFIRMED", "IN_STOCK"}


@dataclass(frozen=True)
class IngredientAvailability:
    ingredient_id: str
    status: str
    checked_date: date | None = None
    stock_kg: float | None = None
    max_purchase_kg: float | None = None
    minimum_order_kg: float = 0.0
    supplier: str | None = None
    region: str | None = None
    source: str | None = None
    variant_id: str | None = None
    stock_source_locator: str | None = None
    supplier_offer_quote_id: str | None = None
    pack_size_kg: float | None = None
    site_id: str | None = None
    lot_id: str | None = None

    def validate(self) -> None:
        if not self.ingredient_id or self.status not in _AVAILABILITY_STATUSES:
            raise ValueError("availability requires ingredient_id and a supported status")
        if self.checked_date is not None and not isinstance(self.checked_date, date):
            raise ValueError("checked_date must be a date")
        for name, value in (("stock_kg", self.stock_kg), ("max_purchase_kg", self.max_purchase_kg),
                            ("minimum_order_kg", self.minimum_order_kg),
                            ("pack_size_kg", self.pack_size_kg)):
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or value < 0
            ):
                raise ValueError(f"{name} must be finite and >=0")
        if self.status in {"AVAILABLE_FOR_PURCHASE", "IN_STOCK", "LIMITED", "UNAVAILABLE"}:
            if self.checked_date is None or not (self.source or self.supplier):
                raise ValueError("confirmed availability requires checked_date and source or supplier")
        if self.status == "IN_STOCK" and self.stock_kg is None:
            raise ValueError("IN_STOCK status requires stock_kg")
        if self.status == "LIMITED" and self.stock_kg is None and self.max_purchase_kg is None:
            raise ValueError("LIMITED status requires stock_kg or max_purchase_kg")
        if self.variant_id is not None and (not isinstance(self.variant_id, str) or not self.variant_id.strip()):
            raise ValueError("availability variant_id must be a non-empty string when supplied")
        if self.supplier_offer_quote_id is not None and (not isinstance(self.supplier_offer_quote_id, str) or not self.supplier_offer_quote_id.strip()):
            raise ValueError("supplier_offer_quote_id must be a non-empty string when supplied")
        if self.lot_id is not None and (not isinstance(self.lot_id, str) or not self.lot_id.strip()):
            raise ValueError("availability lot_id must be a non-empty string when supplied")


@dataclass(frozen=True)
class IngredientQualityScore:
    ingredient_id: str
    score: float
    score_type: str
    method_version: str
    source_id: str
    source_locator: str
    approved_by: str
    approved_date: date
    scope_type: str = "INGREDIENT"
    lot_id: str | None = None
    variant_id: str | None = None
    sample_date: date | None = None
    direction: str = "HIGHER_IS_BETTER"
    score_unit: str = "SCORE_0_100"

    def validate(self) -> None:
        if not self.ingredient_id:
            raise ValueError("quality score ingredient_id is required")
        if isinstance(self.score, bool) or not isinstance(self.score, (int, float)) or not math.isfinite(self.score) or not 0 <= self.score <= 100:
            raise ValueError(f"{self.ingredient_id}: quality score must be in [0,100]")
        if not all((self.score_type, self.method_version, self.source_id, self.source_locator, self.approved_by)):
            raise ValueError(f"{self.ingredient_id}: quality score provenance is incomplete")
        if not isinstance(self.approved_date, date):
            raise ValueError(f"{self.ingredient_id}: approved_date must be a date")
        if self.scope_type not in {"INGREDIENT", "VARIANT", "LOT"}:
            raise ValueError(f"{self.ingredient_id}: invalid quality score scope_type")
        if self.sample_date is not None and not isinstance(self.sample_date, date):
            raise ValueError(f"{self.ingredient_id}: sample_date must be a date")
        if self.direction != "HIGHER_IS_BETTER" or self.score_unit != "SCORE_0_100":
            raise ValueError(f"{self.ingredient_id}: score must be transformed to HIGHER_IS_BETTER SCORE_0_100 scale")


def _budget_cap(
    target_price_per_kg: float | None,
    total_budget: float | None,
    batch_size_kg: float | None,
) -> float | None:
    for name, value in (("target_price_per_kg", target_price_per_kg), ("total_budget", total_budget),
                        ("batch_size_kg", batch_size_kg)):
        if value is not None and (
            isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or value <= 0
        ):
            raise ValueError(f"{name} must be finite and >0")
    if total_budget is not None and batch_size_kg is None:
        raise ValueError("batch_size_kg is required when total_budget is supplied")
    caps = []
    if target_price_per_kg is not None:
        caps.append(float(target_price_per_kg))
    if total_budget is not None:
        caps.append(float(total_budget) / float(batch_size_kg))
    return min(caps) if caps else None


def _validate_premium_pct(value: float | None, name: str) -> None:
    if value is not None and (
        isinstance(value, bool) or not isinstance(value, (int, float))
        or not math.isfinite(value) or value < 0
    ):
        raise ValueError(f"{name} must be finite and >=0")


def _eligible_ingredients(
    ingredients: Sequence[Ingredient],
    availability: Mapping[str, IngredientAvailability] | None,
    availability_mode: str,
    batch_size_kg: float | None,
    as_of_date: date,
    max_availability_age_days: int,
    unavailable_ingredient_ids: set[str],
    allow_generic_variant_availability: bool = False,
    site_id: str | None = None,
    allow_global_availability: bool = False,
) -> tuple[list[Ingredient], list[str], list[str]]:
    if availability_mode not in _AVAILABILITY_MODES:
        raise ValueError(f"availability_mode must be one of {sorted(_AVAILABILITY_MODES)}")
    if isinstance(max_availability_age_days, bool) or not isinstance(max_availability_age_days, int) or max_availability_age_days < 0:
        raise ValueError("max_availability_age_days must be a non-negative integer")
    availability = availability or {}
    eligible, excluded, warnings = [], [], []
    seen = set()
    for ing in ingredients:
        if ing.ingredient_id in seen:
            raise ValueError(f"duplicate ingredient ID: {ing.ingredient_id}")
        seen.add(ing.ingredient_id)
        if ing.ingredient_id in unavailable_ingredient_ids:
            excluded.append(ing.ingredient_id)
            continue
        record = availability.get(ing.ingredient_id)
        if record is None:
            if availability_mode in {"MARKET_CONFIRMED", "IN_STOCK"}:
                excluded.append(ing.ingredient_id)
                continue
            warnings.append(f"{ing.ingredient_id}:AVAILABILITY_UNKNOWN")
            eligible.append(ing)
            continue
        record.validate()
        if record.ingredient_id != ing.ingredient_id:
            raise ValueError(f"{ing.ingredient_id}: availability record identity mismatch")
        if record.site_id != site_id:
            if record.site_id is None and site_id is not None and allow_global_availability:
                warnings.append(f"{ing.ingredient_id}:GLOBAL_AVAILABILITY_EXPLICITLY_ALLOWED")
            elif record.site_id is None and site_id is None:
                pass
            else:
                excluded.append(ing.ingredient_id)
                warnings.append(f"{ing.ingredient_id}:AVAILABILITY_SITE_MISMATCH")
                continue
        if ing.variant_id is not None and record.variant_id != ing.variant_id:
            if record.variant_id is None and allow_generic_variant_availability:
                warnings.append(f"{ing.ingredient_id}:GENERIC_VARIANT_AVAILABILITY_EXPLICITLY_ALLOWED")
            elif availability_mode == "IGNORE":
                warnings.append(f"{ing.ingredient_id}:AVAILABILITY_VARIANT_MISMATCH_IGNORED")
            else:
                excluded.append(ing.ingredient_id)
                warnings.append(f"{ing.ingredient_id}:AVAILABILITY_VARIANT_MISMATCH")
                continue
        elif ing.variant_id is None and record.variant_id is not None:
            if availability_mode == "IGNORE":
                warnings.append(f"{ing.ingredient_id}:VARIANT_SPECIFIC_AVAILABILITY_IGNORED")
            else:
                excluded.append(ing.ingredient_id)
                warnings.append(f"{ing.ingredient_id}:AVAILABILITY_REQUIRES_EXACT_VARIANT")
                continue
        if record.status == "UNAVAILABLE":
            excluded.append(ing.ingredient_id)
            continue
        if record.status == "UNKNOWN":
            if availability_mode in {"MARKET_CONFIRMED", "IN_STOCK"}:
                excluded.append(ing.ingredient_id)
                continue
            warnings.append(f"{ing.ingredient_id}:AVAILABILITY_UNKNOWN")
            eligible.append(ing)
            continue
        if record.checked_date is None:
            warnings.append(f"{ing.ingredient_id}:AVAILABILITY_DATE_MISSING")
        elif (as_of_date - record.checked_date).days > max_availability_age_days:
            if availability_mode in {"MARKET_CONFIRMED", "IN_STOCK"}:
                excluded.append(ing.ingredient_id)
                continue
            warnings.append(f"{ing.ingredient_id}:AVAILABILITY_STALE")
        if availability_mode == "IN_STOCK":
            stock = float(record.stock_kg or 0.0)
            if record.status not in {"IN_STOCK", "LIMITED"} or stock <= 0:
                excluded.append(ing.ingredient_id)
                continue
            if batch_size_kg is None:
                raise ValueError("batch_size_kg is required for IN_STOCK availability mode")
            max_fraction = min(float(ing.max_inclusion), stock / float(batch_size_kg))
            if max_fraction < float(ing.min_inclusion) - 1e-12:
                excluded.append(ing.ingredient_id)
                continue
            eligible.append(replace(ing, max_inclusion=max_fraction))
        elif record.status == "LIMITED" and batch_size_kg is not None:
            stock = float(record.stock_kg or 0.0)
            purchase = float(record.max_purchase_kg or 0.0)
            max_fraction = min(float(ing.max_inclusion), (stock + purchase) / float(batch_size_kg))
            if max_fraction < float(ing.min_inclusion) - 1e-12:
                excluded.append(ing.ingredient_id)
                continue
            eligible.append(replace(ing, max_inclusion=max_fraction))
        else:
            eligible.append(ing)
    return eligible, sorted(set(excluded)), sorted(set(warnings))


def _combine_constraints(
    base: Sequence[NutrientConstraint], extra: Sequence[NutrientConstraint] | None,
) -> list[NutrientConstraint]:
    """Merge higher-spec constraints with base requirements; never drop base minima/maxima."""
    merged = {c.nutrient_id: c for c in base}
    for c in (extra or ()):
        previous = merged.get(c.nutrient_id)
        if previous is None:
            merged[c.nutrient_id] = c
            continue
        if (previous.unit, previous.basis, previous.system_id) != (c.unit, c.basis, c.system_id):
            raise ValueError(f"{c.nutrient_id}: higher-spec metadata differs from base requirement")
        minima = [v for v in (previous.minimum_per_kg, c.minimum_per_kg) if v is not None]
        maxima = [v for v in (previous.maximum_per_kg, c.maximum_per_kg) if v is not None]
        lo = max(minima) if minima else None
        hi = min(maxima) if maxima else None
        if lo is not None and hi is not None and lo > hi:
            raise ValueError(f"{c.nutrient_id}: combined base and higher-spec constraints are infeasible")
        merged[c.nutrient_id] = NutrientConstraint(
            c.nutrient_id, minimum_per_kg=lo, maximum_per_kg=hi,
            unit=previous.unit, basis=previous.basis, system_id=previous.system_id,
        )
    return [merged[k] for k in sorted(merged)]


def _validate_solution(
    result: FormulationResult,
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    ratio_constraints: Sequence[RatioConstraint],
) -> dict:
    if result.status not in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
        return {"passed": False, "errors": (result.message,), "status": result.status}
    by_id = {i.ingredient_id: i for i in ingredients}
    used = {k: v for k, v in result.inclusion_fraction.items() if v > 1e-12}
    used_ingredients = [by_id[k] for k in used]
    matrix = {i.ingredient_id: dict(i.nutrients_per_kg) for i in used_ingredients}
    metadata = {i.ingredient_id: dict(i.nutrient_metadata or {}) for i in used_ingredients}
    c_map = {c.nutrient_id: (c.minimum_per_kg, c.maximum_per_kg) for c in constraints}
    c_meta = {c.nutrient_id: _target_meta(c) for c in constraints}
    rc = tuple((r.numerator_nutrient_id, r.denominator_nutrient_id, r.minimum_ratio, r.denominator_minimum)
               for r in ratio_constraints)
    report = validate_formula(
        used, matrix, c_map, inclusion_bounds={i.ingredient_id: (i.min_inclusion, i.max_inclusion) for i in used_ingredients},
        ratio_constraints=rc, nutrient_metadata=metadata, constraint_metadata=c_meta, require_metadata=True,
    )
    return {"passed": report.passed, "errors": report.errors, "mass_fraction": report.mass_fraction,
            "nutrient_totals": report.nutrient_totals,
            "status": "PASS" if report.passed else "VALIDATION_FAILED"}


def _target_meta(c: NutrientConstraint):
    from .formulation import NutrientMeta
    return NutrientMeta(c.unit or "", c.basis or "", c.system_id or "")


def _option(
    label: str,
    result: FormulationResult | None,
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    ratio_constraints: Sequence[RatioConstraint],
    batch_size_kg: float | None,
    quality_scores: Mapping[str, IngredientQualityScore] | None = None,
    warnings: Sequence[str] = (),
    unavailable: Sequence[str] = (),
    not_configured_reason: str | None = None,
) -> dict:
    if result is None:
        return {"label": label, "status": "NOT_CONFIGURED" if not_configured_reason else "NOT_GENERATED",
                "message": not_configured_reason or "No formulation result", "warnings": list(warnings),
                "excluded_ingredients": list(unavailable), "production_eligible": False}
    if result.status not in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
        return {"label": label, "status": result.status, "message": result.message,
                "cost_per_kg": None, "batch_cost": None, "inclusion_fraction": {},
                "production_eligible": False, "warnings": list(warnings),
                "excluded_ingredients": list(unavailable)}
    validation = _validate_solution(result, ingredients, constraints, ratio_constraints)
    actual_cost = result.objective_cost_per_kg
    score = None
    if quality_scores is not None and all(k in quality_scores for k in result.inclusion_fraction):
        score = sum(result.inclusion_fraction[k] * quality_scores[k].score for k in result.inclusion_fraction)
    status = "VALIDATED_SCENARIO" if result.run_mode == "SCENARIO" and validation["passed"] else (
        "VALIDATED" if validation["passed"] else "VALIDATION_FAILED")
    return {
        "label": label, "status": status, "message": result.message,
        "cost_per_kg": actual_cost,
        "batch_cost": None if batch_size_kg is None else actual_cost * batch_size_kg,
        "cost_currency": result.cost_currency,
        "inclusion_fraction": dict(result.inclusion_fraction),
        "nutrient_totals": dict(result.nutrient_totals or {}),
        "ratio_values": dict(result.ratio_values or {}),
        "quality_score": score,
        "quality_score_type": next(iter({v.score_type for v in quality_scores.values()}), None) if quality_scores else None,
        "objective_name": result.objective_name,
        "objective_value": result.objective_value,
        "cost_cap_per_kg": result.cost_cap_per_kg,
        "validation": validation,
        "sensitivity_report": result.sensitivity_report,
        "run_mode": result.run_mode,
        "production_eligible": False,
        "warnings": list(warnings),
        "excluded_ingredients": list(unavailable),
    }


def generate_multi_scenario_formulations(
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    *,
    ratio_constraints: Sequence[RatioConstraint] = (),
    run_mode: str = "OPERATIONAL",
    target_price_per_kg: float | None = None,
    total_budget: float | None = None,
    batch_size_kg: float | None = None,
    balanced_max_price_premium_pct: float | None = None,
    premium_max_price_premium_pct: float | None = None,
    diversified_max_price_premium_pct: float | None = 5.0,
    balanced_constraints: Sequence[NutrientConstraint] | None = None,
    premium_constraints: Sequence[NutrientConstraint] | None = None,
    quality_scores: Mapping[str, IngredientQualityScore] | None = None,
    max_quality_score_age_days: int | None = None,
    availability: Mapping[str, IngredientAvailability] | None = None,
    availability_mode: str = "IGNORE",
    allow_generic_variant_availability: bool = False,
    site_id: str | None = None,
    allow_global_availability: bool = False,
    max_availability_age_days: int = 7,
    as_of_date: date | None = None,
    unavailable_ingredient_ids: Sequence[str] = (),
) -> dict:
    """Generate economic, balanced and quality options under shared hard constraints.

    `target_price_per_kg` and `total_budget` are hard ceilings, not nutrient targets.
    Balanced/premium alternatives require an explicit quality-score registry or an
    approved higher-specification nutrient profile. Missing quality data are never guessed.
    """
    if not ingredients:
        raise ValueError("ingredients cannot be empty")
    if not constraints:
        raise ValueError("base nutritional constraints cannot be empty")
    if run_mode not in {"OPERATIONAL", "SCENARIO"}:
        raise ValueError("run_mode must be OPERATIONAL or SCENARIO")
    _validate_premium_pct(balanced_max_price_premium_pct, "balanced_max_price_premium_pct")
    _validate_premium_pct(premium_max_price_premium_pct, "premium_max_price_premium_pct")
    _validate_premium_pct(diversified_max_price_premium_pct, "diversified_max_price_premium_pct")
    cap = _budget_cap(target_price_per_kg, total_budget, batch_size_kg)
    as_of = as_of_date or date.today()
    if not isinstance(allow_generic_variant_availability, bool) or not isinstance(allow_global_availability, bool):
        raise ValueError("allow_generic_variant_availability and allow_global_availability must be boolean")
    if site_id is not None and (not isinstance(site_id, str) or not site_id.strip()):
        raise ValueError("site_id must be a non-empty string when supplied")
    if max_quality_score_age_days is not None and (isinstance(max_quality_score_age_days, bool) or not isinstance(max_quality_score_age_days, int) or max_quality_score_age_days < 0):
        raise ValueError("max_quality_score_age_days must be a non-negative integer")
    eligible, excluded, availability_warnings = _eligible_ingredients(
        ingredients, availability, availability_mode, batch_size_kg, as_of,
        max_availability_age_days, set(unavailable_ingredient_ids),
        allow_generic_variant_availability, site_id, allow_global_availability,
    )
    if not eligible:
        return {"status": "BLOCKED_NO_ELIGIBLE_INGREDIENTS", "alternatives": [],
                "excluded_ingredients": excluded, "warnings": availability_warnings,
                "budget_cap_per_kg": cap, "batch_size_kg": batch_size_kg,
                "message": "No ingredients remain after availability and exclusion filters."}

    common = dict(ratio_constraints=list(ratio_constraints), run_mode=run_mode)
    economic = solve_least_cost(eligible, list(constraints), max_cost_per_kg=cap,
                                objective_name="MIN_TOTAL_INGREDIENT_COST", **common)
    budget_diagnostic = None
    if economic.status not in {"OPTIMAL", "OPTIMAL_SCENARIO"} and cap is not None:
        unconstrained = solve_least_cost(eligible, list(constraints), objective_name="MIN_TOTAL_INGREDIENT_COST", **common)
        if unconstrained.status in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
            budget_diagnostic = {
                "status": "BUDGET_BELOW_MINIMUM_FEASIBLE_COST",
                "minimum_feasible_cost_per_kg": unconstrained.objective_cost_per_kg,
                "requested_cap_per_kg": cap,
                "shortfall_per_kg": max(0.0, unconstrained.objective_cost_per_kg - cap),
                "message": "The target budget is below the least-cost nutritionally feasible ration. Nutritional constraints were not relaxed.",
            }
    options = []
    options.append(_option("ECONOMIC_LEAST_COST", economic, eligible, constraints, ratio_constraints,
                           batch_size_kg, warnings=availability_warnings, unavailable=excluded))

    # Balanced option: use a versioned higher-specification profile when one is supplied.
    balanced_result = None
    balanced_label = "BALANCED_HIGHER_SPEC"
    balanced_reason = None
    if balanced_constraints:
        balanced_combined = _combine_constraints(constraints, balanced_constraints)
        balanced_result = solve_least_cost(
            eligible, balanced_combined, max_cost_per_kg=cap,
            objective_name="MIN_COST_WITH_BALANCED_SPEC", **common,
        )
        if balanced_result.status in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
            options.append(_option(balanced_label, balanced_result, eligible, balanced_combined,
                                   ratio_constraints, batch_size_kg, warnings=availability_warnings,
                                   unavailable=excluded))
        else:
            options.append(_option(balanced_label, balanced_result, eligible, balanced_combined,
                                   ratio_constraints, batch_size_kg, warnings=availability_warnings,
                                   unavailable=excluded))
    elif quality_scores is not None and balanced_max_price_premium_pct is not None and economic.status in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
        score_map = _validate_quality_scores(quality_scores, eligible, run_mode, as_of, max_quality_score_age_days)
        balanced_cap = economic.objective_cost_per_kg * (1 + balanced_max_price_premium_pct / 100)
        if cap is not None:
            balanced_cap = min(balanced_cap, cap)
        balanced_result = solve_least_cost(
            eligible, list(constraints), max_cost_per_kg=balanced_cap,
            objective_coefficients={k: -v.score for k, v in score_map.items()},
            objective_name="MAX_APPROVED_QUALITY_SCORE", **common,
        )
        options.append(_option("BALANCED_COST_QUALITY", balanced_result, eligible, constraints,
                               ratio_constraints, batch_size_kg, score_map,
                               warnings=availability_warnings, unavailable=excluded))
    else:
        # Fallback alternative when no higher-spec profile or approved quality index exists:
        # remove one dominant non-mandatory ingredient and fully re-optimize the ration.
        # This is explicitly a supply-diversified option, not a claim of superior nutrition.
        diversified_result = None
        diversified_ingredients = None
        diversified_removed_id = None
        if economic.status in {"OPTIMAL", "OPTIMAL_SCENARIO"} and diversified_max_price_premium_pct is not None:
            candidates_to_exclude = sorted(
                (i for i in eligible
                 if economic.inclusion_fraction.get(i.ingredient_id, 0.0) > 1e-8
                 and i.min_inclusion <= 1e-12),
                key=lambda i: economic.inclusion_fraction.get(i.ingredient_id, 0.0),
                reverse=True,
            )
            diversified_cap = economic.objective_cost_per_kg * (1 + diversified_max_price_premium_pct / 100)
            if cap is not None:
                diversified_cap = min(diversified_cap, cap)
            for candidate in candidates_to_exclude:
                trial_ingredients = [i for i in eligible if i.ingredient_id != candidate.ingredient_id]
                if not trial_ingredients:
                    continue
                trial = solve_least_cost(
                    trial_ingredients, list(constraints), max_cost_per_kg=diversified_cap,
                    objective_name="MIN_COST_WITH_DOMINANT_INGREDIENT_EXCLUDED", **common,
                )
                if trial.status in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
                    trial_validation = _validate_solution(trial, trial_ingredients, constraints, ratio_constraints)
                    if trial_validation["passed"]:
                        diversified_result = trial
                        diversified_ingredients = trial_ingredients
                        diversified_removed_id = candidate.ingredient_id
                        break
        if diversified_result is not None:
            diversified_option = _option(
                "BALANCED_SUPPLY_DIVERSIFIED", diversified_result, diversified_ingredients,
                constraints, ratio_constraints, batch_size_kg,
                warnings=availability_warnings + ["SUPPLY_DIVERSIFICATION_NOT_A_PREMIUM_NUTRITION_CLAIM"],
                unavailable=excluded + [diversified_removed_id],
            )
            diversified_option["diversification_excluded_ingredient_id"] = diversified_removed_id
            diversified_option["commercial_premium_cap_pct"] = diversified_max_price_premium_pct
            options.append(diversified_option)
        else:
            balanced_reason = "برای گزینه متعادل، پروفایل تغذیه‌ای سطح بالاتر یا شاخص کیفیت نسخه‌دار و تأییدشده تعریف نشده و جایگزین متنوع‌سازی نیز با قیود/بودجه فعلی feasible نیست."
            options.append(_option("BALANCED_HIGHER_SPEC", None, eligible, constraints, ratio_constraints,
                                   batch_size_kg, warnings=availability_warnings, unavailable=excluded,
                                   not_configured_reason=balanced_reason))

    # Premium option: use either an approved higher-spec profile, an approved quality index,
    # or both. Base nutrient constraints are always retained.
    premium_result = None
    premium_combined = _combine_constraints(constraints, premium_constraints)
    if quality_scores is not None:
        score_map = _validate_quality_scores(quality_scores, eligible, run_mode, as_of, max_quality_score_age_days)
        premium_cap = None
        if economic.status in {"OPTIMAL", "OPTIMAL_SCENARIO"} and premium_max_price_premium_pct is not None:
            premium_cap = economic.objective_cost_per_kg * (1 + premium_max_price_premium_pct / 100)
        if cap is not None:
            premium_cap = cap if premium_cap is None else min(premium_cap, cap)
        premium_result = solve_least_cost(
            eligible, premium_combined, max_cost_per_kg=premium_cap,
            objective_coefficients={k: -v.score for k, v in score_map.items()},
            objective_name="MAX_APPROVED_QUALITY_SCORE", **common,
        )
        options.append(_option("PREMIUM_QUALITY", premium_result, eligible, premium_combined,
                               ratio_constraints, batch_size_kg, score_map,
                               warnings=availability_warnings, unavailable=excluded))
    elif premium_constraints:
        premium_cap = None
        if economic.status in {"OPTIMAL", "OPTIMAL_SCENARIO"} and premium_max_price_premium_pct is not None:
            premium_cap = economic.objective_cost_per_kg * (1 + premium_max_price_premium_pct / 100)
        if cap is not None:
            premium_cap = cap if premium_cap is None else min(premium_cap, cap)
        premium_result = solve_least_cost(
            eligible, premium_combined, max_cost_per_kg=premium_cap,
            objective_name="MIN_COST_WITH_PREMIUM_SPEC", **common,
        )
        options.append(_option("PREMIUM_HIGHER_SPEC", premium_result, eligible, premium_combined,
                               ratio_constraints, batch_size_kg,
                               warnings=availability_warnings, unavailable=excluded))
    else:
        options.append(_option("PREMIUM_QUALITY", None, eligible, constraints, ratio_constraints,
                               batch_size_kg, warnings=availability_warnings, unavailable=excluded,
                               not_configured_reason="شاخص کیفیت تأییدشده یا پروفایل تغذیه‌ای Premium برای این سویه/فاز تعریف نشده است؛ موتور نباید کیفیت را حدس بزند."))

    successful = [o for o in options if o.get("status") in {"VALIDATED", "VALIDATED_SCENARIO"}]
    # Detect identical formulae instead of pretending that they are independent options.
    seen = {}
    for option in successful:
        signature = tuple(sorted((k, round(v, 8)) for k, v in option["inclusion_fraction"].items() if v > 1e-8))
        if signature in seen:
            option["duplicate_of"] = seen[signature]
            option["status"] = "DUPLICATE_OF_EXISTING_OPTION"
        else:
            seen[signature] = option["label"]

    if economic.status in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
        status = "MULTI_OPTION_READY" if len([o for o in options if o.get("status") in {"VALIDATED", "VALIDATED_SCENARIO"}]) >= 2 else "ECONOMIC_OPTION_READY"
    elif budget_diagnostic:
        status = "BUDGET_INFEASIBLE"
    else:
        status = economic.status
    return {
        "status": status,
        "alternatives": options,
        "budget_cap_per_kg": cap,
        "target_price_per_kg": target_price_per_kg,
        "total_budget": total_budget,
        "batch_size_kg": batch_size_kg,
        "budget_diagnostic": budget_diagnostic,
        "excluded_ingredients": excluded,
        "availability_mode": availability_mode,
        "warnings": availability_warnings,
        "price_currency": next(iter({i.cost_currency for i in eligible}), None),
        "run_mode": run_mode,
        "production_eligible": False,
        "policy": "All alternatives preserve hard nutrient and ratio constraints. A missing ingredient is excluded and the entire ration is re-optimized. Quality objectives require approved, versioned scores or nutrient specifications.",
    }


def _validate_quality_scores(
    quality_scores: Mapping[str, IngredientQualityScore], ingredients: Sequence[Ingredient],
    run_mode: str = "SCENARIO", as_of_date: date | None = None,
    max_quality_score_age_days: int | None = None,
) -> dict[str, IngredientQualityScore]:
    expected = {i.ingredient_id for i in ingredients}
    if set(quality_scores) != expected:
        missing = sorted(expected - set(quality_scores))
        extra = sorted(set(quality_scores) - expected)
        raise ValueError(f"quality score coverage must match eligible ingredients; missing={missing}, extra={extra}")
    score_types, method_versions = set(), set()
    as_of_date = as_of_date or date.today()
    for ingredient_id, score in quality_scores.items():
        if not isinstance(score, IngredientQualityScore) or score.ingredient_id != ingredient_id:
            raise ValueError(f"invalid quality score record for {ingredient_id}")
        score.validate()
        score_types.add(score.score_type)
        method_versions.add(score.method_version)
        if run_mode == "OPERATIONAL":
            ing = next(i for i in ingredients if i.ingredient_id == ingredient_id)
            if score.scope_type != "LOT" or not ing.lot_id or score.lot_id != ing.lot_id:
                raise ValueError(f"{ingredient_id}: OPERATIONAL quality score must match exact lot")
            if not ing.variant_id or score.variant_id != ing.variant_id or score.sample_date is None:
                raise ValueError(f"{ingredient_id}: OPERATIONAL quality score must match exact variant and sample date")
            if max_quality_score_age_days is None:
                raise ValueError("OPERATIONAL quality scores require max_quality_score_age_days")
            if (as_of_date - score.sample_date).days > max_quality_score_age_days:
                raise ValueError(f"{ingredient_id}: quality score exceeds max_quality_score_age_days")
            if score.sample_date > as_of_date or score.approved_date > as_of_date:
                raise ValueError(f"{ingredient_id}: quality score is dated after as_of_date")
    if len(score_types) != 1 or len(method_versions) != 1:
        raise ValueError("one consistent score_type and method_version are required per optimization run")
    return dict(quality_scores)


def reformulate_without_ingredients(
    original_inclusion_fraction: Mapping[str, float],
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    unavailable_ingredient_ids: Sequence[str],
    **kwargs,
) -> dict:
    """Re-solve the complete ration after one or more ingredients become unavailable."""
    if not original_inclusion_fraction:
        raise ValueError("original_inclusion_fraction cannot be empty")
    if not unavailable_ingredient_ids:
        raise ValueError("at least one unavailable ingredient is required")
    original_cost = sum(
        original_inclusion_fraction.get(i.ingredient_id, 0.0) * float(i.cost_per_kg)
        for i in ingredients
    )
    result = generate_multi_scenario_formulations(
        ingredients, constraints,
        unavailable_ingredient_ids=unavailable_ingredient_ids,
        **kwargs,
    )
    economic = next((x for x in result.get("alternatives", []) if x.get("label") == "ECONOMIC_LEAST_COST"), None)
    if not economic or economic.get("status") not in {"VALIDATED", "VALIDATED_SCENARIO"}:
        return {"status": "NO_FEASIBLE_SUBSTITUTE_FORMULATION", "formulation_result": result,
                "unavailable_ingredient_ids": list(unavailable_ingredient_ids),
                "message": "No valid complete ration could be generated after excluding unavailable ingredients."}
    new = economic["inclusion_fraction"]
    ids = set(original_inclusion_fraction) | set(new)
    changes = {k: new.get(k, 0.0) - original_inclusion_fraction.get(k, 0.0) for k in sorted(ids)}
    additions = sorted(k for k, delta in changes.items() if delta > 1e-8 and original_inclusion_fraction.get(k, 0.0) <= 1e-8)
    removals = sorted(k for k, delta in changes.items() if delta < -1e-8 and new.get(k, 0.0) <= 1e-8)
    return {
        "status": "REFORMULATED",
        "unavailable_ingredient_ids": list(unavailable_ingredient_ids),
        "original_cost_per_kg": original_cost,
        "new_cost_per_kg": economic["cost_per_kg"],
        "cost_delta_per_kg": economic["cost_per_kg"] - original_cost,
        "added_ingredients": additions,
        "removed_ingredients": removals,
        "inclusion_fraction_changes": changes,
        "new_formulation": economic,
        "formulation_result": result,
        "method": "FULL_REOPTIMIZATION_NOT_ONE_TO_ONE_SUBSTITUTION",
        "production_eligible": False,
    }


def generate_priced_multi_scenario_formulations(
    base_ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    price_snapshot: Mapping,
    *,
    optional_ingredient_enabled: Mapping[str, bool] | None = None,
    required_ingredient_ids: Sequence[str] = (),
    unavailable_ingredient_ids: Sequence[str] = (),
    site_id: str | None = None,
    max_price_age_days: int | None = None,
    **formulation_kwargs,
) -> dict:
    """End-to-end price-book -> priced candidate set -> multi-scenario solver workflow."""
    run_mode = formulation_kwargs.get("run_mode", "SCENARIO")
    if run_mode not in {"SCENARIO", "OPERATIONAL"}:
        raise ValueError("run_mode must be SCENARIO or OPERATIONAL")
    if price_snapshot.get("site_id") != site_id:
        return {"status": "BLOCKED_PRICE_SNAPSHOT_SITE_MISMATCH", "alternatives": [],
                "production_eligible": False,
                "message": "Price snapshot site_id must match the formulation site_id."}
    prepared = prepare_priced_ingredients(
        base_ingredients, price_snapshot,
        optional_ingredient_enabled=optional_ingredient_enabled,
        required_ingredient_ids=required_ingredient_ids,
        unavailable_ingredient_ids=unavailable_ingredient_ids,
        run_mode=run_mode, site_id=site_id,
        allow_global_quotes=formulation_kwargs.get("allow_global_quotes", False),
        max_price_age_days=max_price_age_days,
    )
    if prepared["status"] != "PRICED_CANDIDATES_READY":
        return {
            "status": prepared["status"], "alternatives": [],
            "price_coverage": prepared,
            "price_snapshot_as_of": price_snapshot.get("as_of_date"),
            "price_provenance": price_snapshot.get("provenance", {}),
            "production_eligible": False,
            "message": prepared.get("message", "Approved prices are incomplete; no economic formulation was run."),
        }
    result = generate_multi_scenario_formulations(
        prepared["ingredients"], constraints, site_id=site_id,
        **{k: v for k, v in formulation_kwargs.items() if k not in {"allow_global_quotes", "max_price_age_days"}},
    )
    used_ids = set()
    for option in result.get("alternatives", []):
        used_ids.update(option.get("inclusion_fraction", {}).keys())
    result["price_coverage"] = prepared
    result["price_snapshot_as_of"] = price_snapshot.get("as_of_date")
    result["price_provenance"] = {
        ingredient_id: price_snapshot.get("provenance", {}).get(ingredient_id)
        for ingredient_id in sorted(used_ids)
    }
    result["price_snapshot_status"] = price_snapshot.get("status")
    result["production_eligible"] = False
    return result
