"""Auditable manual ration editing, expert overrides and re-optimization.

Manual edits are first-class workflow objects. The module never silently normalizes a
formula, silently relaxes a nutrient constraint, or upgrades a manually edited ration
into production-approved status.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from typing import Mapping, Sequence
import math

from .formulation import (
    FormulationError, Ingredient, NutrientConstraint, RatioConstraint,
    solve_least_cost,
)
from .validator import validate_formula

_ALLOWED_INGREDIENT_OVERRIDE_FIELDS = {
    "cost_per_kg", "cost_currency", "nutrients_per_kg", "nutrient_metadata",
    "min_inclusion", "max_inclusion",
}


def _reason_for(key: str, reasons: Mapping[str, str]) -> str:
    reason = reasons.get(key)
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError(f"a non-empty override reason is required for {key}")
    return reason.strip()


def _constraint_is_relaxed(old: NutrientConstraint, new: NutrientConstraint | None) -> bool:
    if new is None:
        return True
    if old.minimum_per_kg is not None:
        if new.minimum_per_kg is None or new.minimum_per_kg < old.minimum_per_kg - 1e-12:
            return True
    if old.maximum_per_kg is not None:
        if new.maximum_per_kg is None or new.maximum_per_kg > old.maximum_per_kg + 1e-12:
            return True
    return False


def _validate_fraction_map(values: Mapping[str, float], label: str) -> None:
    if not isinstance(values, Mapping) or not values:
        raise ValueError(f"{label} must be a non-empty mapping")
    for key, value in values.items():
        if not isinstance(key, str) or not key:
            raise ValueError(f"{label} contains an invalid ingredient ID")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError(f"{label}[{key}] must be finite and between 0 and 1")


def prepare_manual_workbench(
    base_ingredients: Sequence[Ingredient],
    base_constraints: Sequence[NutrientConstraint],
    *,
    base_ratio_constraints: Sequence[RatioConstraint] = (),
    add_ingredients: Sequence[Ingredient] = (),
    remove_ingredient_ids: Sequence[str] = (),
    replace_ingredients: Mapping[str, Ingredient] | None = None,
    ingredient_overrides: Mapping[str, Mapping] | None = None,
    ingredient_bounds: Mapping[str, tuple[float, float]] | None = None,
    locked_inclusions: Mapping[str, float] | None = None,
    forced_inclusion_minimums: Mapping[str, float] | None = None,
    constraint_overrides: Mapping[str, NutrientConstraint | None] | None = None,
    ratio_constraints: Sequence[RatioConstraint] | None = None,
    remove_ratio_ids: Sequence[str] = (),
    override_reasons: Mapping[str, str] | None = None,
    authorized_expert_override: bool = False,
    requested_run_mode: str = "OPERATIONAL",
    editor_id: str | None = None,
) -> dict:
    """Apply explicit edits to an immutable base snapshot and return a versionable draft.

    `locked_inclusions` and `ingredient_bounds` use kg/kg fractions, not percentages.
    Any direct edit or relaxation downgrades the run to SCENARIO. Nutrient constraints
    can be removed/relaxed only with an explicit authorization flag and reason.
    """
    if not base_ingredients or not base_constraints:
        raise ValueError("base ingredients and base constraints are required")
    if requested_run_mode not in {"OPERATIONAL", "SCENARIO"}:
        raise ValueError("requested_run_mode must be OPERATIONAL or SCENARIO")
    if not isinstance(authorized_expert_override, bool):
        raise ValueError("authorized_expert_override must be boolean")
    for label, value in (("override_reasons", override_reasons), ("replace_ingredients", replace_ingredients),
                         ("ingredient_overrides", ingredient_overrides), ("ingredient_bounds", ingredient_bounds),
                         ("locked_inclusions", locked_inclusions), ("forced_inclusion_minimums", forced_inclusion_minimums),
                         ("constraint_overrides", constraint_overrides)):
        if value is not None and not isinstance(value, Mapping):
            raise ValueError(f"{label} must be a mapping")
    if isinstance(remove_ingredient_ids, str) or isinstance(remove_ratio_ids, str):
        raise ValueError("remove_ingredient_ids and remove_ratio_ids must be sequences, not strings")
    reasons = override_reasons or {}
    replacements = replace_ingredients or {}
    ingredient_overrides = ingredient_overrides or {}
    ingredient_bounds = ingredient_bounds or {}
    locked_inclusions = locked_inclusions or {}
    forced_inclusion_minimums = forced_inclusion_minimums or {}
    constraint_overrides = constraint_overrides or {}
    if len({f"{r.numerator_nutrient_id}/{r.denominator_nutrient_id}" for r in base_ratio_constraints}) != len(base_ratio_constraints):
        raise ValueError("base ratio constraint IDs must be unique")
    if ratio_constraints is not None:
        if len({f"{r.numerator_nutrient_id}/{r.denominator_nutrient_id}" for r in ratio_constraints}) != len(ratio_constraints):
            raise ValueError("replacement ratio constraint IDs must be unique")

    base_by_id = {i.ingredient_id: i for i in base_ingredients}
    if len(base_by_id) != len(base_ingredients):
        raise ValueError("base ingredient IDs must be unique")
    if len({c.nutrient_id for c in base_constraints}) != len(base_constraints):
        raise ValueError("base nutrient constraints must have unique nutrient IDs")
    for old_id, new_ing in replacements.items():
        if old_id not in base_by_id:
            raise ValueError(f"replacement source ingredient does not exist: {old_id}")
        if not isinstance(new_ing, Ingredient):
            raise ValueError(f"replacement for {old_id} must be an Ingredient")
    if any(not isinstance(i, Ingredient) for i in add_ingredients):
        raise ValueError("add_ingredients must contain Ingredient objects")

    events: list[dict] = []
    warnings: list[str] = []
    scenario_required = requested_run_mode == "SCENARIO"
    remove_ids = set(remove_ingredient_ids)
    if remove_ids - set(base_by_id):
        raise ValueError(f"cannot remove unknown ingredient IDs: {sorted(remove_ids - set(base_by_id))}")

    working = dict(base_by_id)
    for old_id, new_ing in replacements.items():
        working.pop(old_id, None)
        if new_ing.ingredient_id in working and new_ing.ingredient_id != old_id:
            raise ValueError(f"replacement ID already exists: {new_ing.ingredient_id}")
        working[new_ing.ingredient_id] = new_ing
        scenario_required = True
        events.append({"action": "REPLACE_INGREDIENT", "old_id": old_id,
                       "new_id": new_ing.ingredient_id, "reason": _reason_for(f"replace:{old_id}", reasons)})

    for ingredient_id in sorted(remove_ids):
        working.pop(ingredient_id, None)
        scenario_required = True
        events.append({"action": "REMOVE_INGREDIENT", "ingredient_id": ingredient_id,
                       "reason": reasons.get(f"remove:{ingredient_id}", "User-requested removal")})

    for ing in add_ingredients:
        if ing.ingredient_id in working:
            raise ValueError(f"added ingredient ID already exists: {ing.ingredient_id}")
        working[ing.ingredient_id] = ing
        scenario_required = True
        events.append({"action": "ADD_INGREDIENT", "ingredient_id": ing.ingredient_id,
                       "reason": reasons.get(f"add:{ing.ingredient_id}", "User-added ingredient")})

    for ingredient_id, changes in ingredient_overrides.items():
        if ingredient_id not in working:
            raise ValueError(f"cannot edit unknown ingredient: {ingredient_id}")
        if not isinstance(changes, Mapping) or not changes:
            raise ValueError(f"ingredient override for {ingredient_id} must be a non-empty mapping")
        unknown = set(changes) - _ALLOWED_INGREDIENT_OVERRIDE_FIELDS
        if unknown:
            raise ValueError(f"unsupported ingredient override fields for {ingredient_id}: {sorted(unknown)}")
        old = working[ingredient_id]
        if "cost_per_kg" in changes:
            value = changes["cost_per_kg"]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{ingredient_id}: manual cost_per_kg must be finite and >0")
            currency = changes.get("cost_currency", old.cost_currency)
            if not isinstance(currency, str) or not currency.strip():
                raise ValueError(f"{ingredient_id}: manual price requires explicit currency")
        if "nutrients_per_kg" in changes:
            nutrient_values = changes["nutrients_per_kg"]
            if not isinstance(nutrient_values, Mapping) or not nutrient_values or any(
                not isinstance(k, str) or not k or isinstance(v, bool) or not isinstance(v, (int, float))
                or not math.isfinite(v) or v < 0 for k, v in nutrient_values.items()
            ):
                raise ValueError(f"{ingredient_id}: manual nutrient matrix must contain finite non-negative values")
        updated = replace(old, **dict(changes))
        # A manually edited nutrient matrix is never represented as a same-lot approved COA.
        if "cost_per_kg" in changes:
            updated = replace(
                updated, source_id="USER_MANUAL_PRICE_OVERRIDE", source_version="manual-v1",
                source_locator=f"manual-workbench/price/{ingredient_id}",
            )
        if "nutrients_per_kg" in changes or "nutrient_metadata" in changes:
            updated = replace(
                updated, matrix_status="MANUAL_SCENARIO",
                evidence_class="MANUAL_EXPERT_OVERRIDE",
                source_id="USER_MANUAL_OVERRIDE", source_version="manual-v1",
                source_locator=f"manual-workbench/nutrients/{ingredient_id}",
            )
            warnings.append(f"{ingredient_id}:MANUAL_NUTRIENT_MATRIX_REQUIRES_SCENARIO_REVIEW")
        working[ingredient_id] = updated
        scenario_required = True
        events.append({"action": "EDIT_INGREDIENT", "ingredient_id": ingredient_id,
                       "fields": sorted(changes),
                       "reason": _reason_for(f"ingredient:{ingredient_id}", reasons)})

    for ingredient_id, bounds in ingredient_bounds.items():
        if ingredient_id not in working or not isinstance(bounds, (tuple, list)) or len(bounds) != 2:
            raise ValueError(f"invalid inclusion bounds for {ingredient_id}")
        lo, hi = bounds
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in bounds) or not 0 <= lo <= hi <= 1:
            raise ValueError(f"invalid inclusion bounds for {ingredient_id}")
        old = working[ingredient_id]
        relaxed = lo < old.min_inclusion - 1e-12 or hi > old.max_inclusion + 1e-12
        if relaxed:
            if not authorized_expert_override:
                raise ValueError(f"relaxing inclusion bounds for {ingredient_id} requires authorized_expert_override")
            reason = _reason_for(f"bounds:{ingredient_id}", reasons)
            scenario_required = True
            events.append({"action": "RELAX_INCLUSION_BOUNDS", "ingredient_id": ingredient_id,
                           "old_bounds": [old.min_inclusion, old.max_inclusion],
                           "new_bounds": [lo, hi], "reason": reason})
        else:
            events.append({"action": "TIGHTEN_INCLUSION_BOUNDS", "ingredient_id": ingredient_id,
                           "new_bounds": [lo, hi]})
        scenario_required = True
        working[ingredient_id] = replace(old, min_inclusion=float(lo), max_inclusion=float(hi))

    for ingredient_id, fraction in locked_inclusions.items():
        _validate_fraction_map({ingredient_id: fraction}, "locked_inclusions")
        if ingredient_id not in working:
            raise ValueError(f"cannot lock unknown ingredient: {ingredient_id}")
        old = working[ingredient_id]
        outside = fraction < old.min_inclusion - 1e-12 or fraction > old.max_inclusion + 1e-12
        if outside:
            if not authorized_expert_override:
                raise ValueError(f"locking {ingredient_id} outside existing bounds requires authorized_expert_override")
            reason = _reason_for(f"lock:{ingredient_id}", reasons)
            events.append({"action": "LOCK_INCLUSION_OUTSIDE_BOUNDS", "ingredient_id": ingredient_id,
                           "fraction": fraction, "reason": reason})
            scenario_required = True
        else:
            events.append({"action": "LOCK_INCLUSION", "ingredient_id": ingredient_id, "fraction": fraction})
        working[ingredient_id] = replace(old, min_inclusion=float(fraction), max_inclusion=float(fraction))
        scenario_required = True

    for ingredient_id, minimum in forced_inclusion_minimums.items():
        if ingredient_id not in working:
            raise ValueError(f"cannot force unknown ingredient: {ingredient_id}")
        if isinstance(minimum, bool) or not isinstance(minimum, (int, float)) or not math.isfinite(minimum) or not 0 < minimum <= 1:
            raise ValueError(f"forced minimum for {ingredient_id} must be in (0,1]")
        old = working[ingredient_id]
        if minimum > old.max_inclusion + 1e-12:
            raise ValueError(f"forced minimum exceeds max inclusion for {ingredient_id}")
        working[ingredient_id] = replace(old, min_inclusion=max(old.min_inclusion, float(minimum)))
        events.append({"action": "FORCE_INGREDIENT", "ingredient_id": ingredient_id, "minimum_fraction": minimum})
        scenario_required = True

    base_constraint_by_id = {c.nutrient_id: c for c in base_constraints}
    active_constraints = dict(base_constraint_by_id)
    for nutrient_id, new_constraint in constraint_overrides.items():
        if nutrient_id not in base_constraint_by_id:
            if new_constraint is None or new_constraint.nutrient_id != nutrient_id:
                raise ValueError(f"new constraint for {nutrient_id} must be a matching NutrientConstraint")
            active_constraints[nutrient_id] = new_constraint
            scenario_required = True
            events.append({"action": "ADD_NUTRIENT_CONSTRAINT", "nutrient_id": nutrient_id})
            continue
        old = base_constraint_by_id[nutrient_id]
        if new_constraint is not None and (not isinstance(new_constraint, NutrientConstraint) or new_constraint.nutrient_id != nutrient_id):
            raise ValueError(f"constraint override for {nutrient_id} must be None or a matching NutrientConstraint")
        relaxed = _constraint_is_relaxed(old, new_constraint)
        if relaxed:
            if not authorized_expert_override:
                raise ValueError(f"relaxing/removing nutrient constraint {nutrient_id} requires authorized_expert_override")
            reason = _reason_for(f"constraint:{nutrient_id}", reasons)
            scenario_required = True
            events.append({"action": "RELAX_OR_REMOVE_NUTRIENT_CONSTRAINT", "nutrient_id": nutrient_id,
                           "old_minimum": old.minimum_per_kg, "old_maximum": old.maximum_per_kg,
                           "new_minimum": None if new_constraint is None else new_constraint.minimum_per_kg,
                           "new_maximum": None if new_constraint is None else new_constraint.maximum_per_kg,
                           "reason": reason})
        else:
            events.append({"action": "TIGHTEN_NUTRIENT_CONSTRAINT", "nutrient_id": nutrient_id})
        scenario_required = True
        if new_constraint is None:
            active_constraints.pop(nutrient_id, None)
        else:
            active_constraints[nutrient_id] = new_constraint

    base_ratio_map = {f"{r.numerator_nutrient_id}/{r.denominator_nutrient_id}": r for r in base_ratio_constraints}
    active_ratio_map = dict(base_ratio_map)
    if ratio_constraints is not None:
        # Replacing a ratio set is a consequential expert edit. Existing ratios may not silently disappear.
        new_map = {f"{r.numerator_nutrient_id}/{r.denominator_nutrient_id}": r for r in ratio_constraints}
        removed = set(active_ratio_map) - set(new_map)
        weakened = [k for k in set(active_ratio_map) & set(new_map)
                    if new_map[k].minimum_ratio < active_ratio_map[k].minimum_ratio - 1e-12]
        if removed or weakened:
            if not authorized_expert_override:
                raise ValueError("removing or weakening ratio constraints requires authorized_expert_override")
            for key in sorted(removed | set(weakened)):
                _reason_for(f"ratio:{key}", reasons)
            scenario_required = True
        active_ratio_map = new_map
        scenario_required = True
        events.append({"action": "REPLACE_RATIO_CONSTRAINT_SET", "ratio_ids": sorted(new_map),
                       "removed_ratio_ids": sorted(removed), "weakened_ratio_ids": sorted(weakened)})
    for ratio_id in remove_ratio_ids:
        if ratio_id not in active_ratio_map:
            raise ValueError(f"unknown ratio constraint: {ratio_id}")
        if not authorized_expert_override:
            raise ValueError(f"removing ratio constraint {ratio_id} requires authorized_expert_override")
        reason = _reason_for(f"ratio:{ratio_id}", reasons)
        active_ratio_map.pop(ratio_id)
        scenario_required = True
        events.append({"action": "REMOVE_RATIO_CONSTRAINT", "ratio_id": ratio_id, "reason": reason})

    final_ingredients = list(working.values())
    if not final_ingredients:
        raise ValueError("manual edits removed all ingredients")
    if not active_constraints and not active_ratio_map:
        raise ValueError("at least one active nutrient or ratio constraint must remain")
    ids = {i.ingredient_id for i in final_ingredients}
    if len(ids) != len(final_ingredients):
        raise ValueError("ingredient IDs must be unique after edits")
    for c in active_constraints.values():
        if c.unit is None or c.basis is None or c.system_id is None:
            raise ValueError(f"{c.nutrient_id}: unit, basis and system_id are mandatory")
    if scenario_required:
        warnings.append("MANUAL_EDITS_OR_EXPERT_OVERRIDES_FORCE_SCENARIO_MODE")
    return {
        "status": "DRAFT_READY",
        "ingredients": final_ingredients,
        "base_ingredients": list(base_ingredients),
        "constraints": [active_constraints[k] for k in sorted(active_constraints)],
        "base_constraints": list(base_constraints),
        "ratio_constraints": list(active_ratio_map.values()),
        "base_ratio_constraints": list(base_ratio_constraints),
        "run_mode": "SCENARIO" if scenario_required else requested_run_mode,
        "warnings": sorted(set(warnings)),
        "audit_log": events,
        "editor_id": editor_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "expert_override_authorized": authorized_expert_override,
        "production_eligible": False,
    }


def _validate_inclusion_formula(inclusions: Mapping[str, float], ingredients: Sequence[Ingredient],
                                constraints: Sequence[NutrientConstraint],
                                ratio_constraints: Sequence[RatioConstraint]) -> dict:
    by_id = {i.ingredient_id: i for i in ingredients}
    if not isinstance(inclusions, Mapping) or not inclusions:
        raise ValueError("manual formula inclusions must be a non-empty mapping")
    if set(inclusions) - set(by_id):
        raise ValueError(f"manual formula contains unknown ingredient IDs: {sorted(set(inclusions)-set(by_id))}")
    if any(not isinstance(k, str) or not k or isinstance(v, bool) or not isinstance(v, (int, float))
           or not math.isfinite(v) or v < 0 for k, v in inclusions.items()):
        raise ValueError("manual formula contains invalid inclusion fractions")
    formula = {k: float(v) for k, v in inclusions.items()}
    if not math.isclose(sum(formula.values()), 1.0, rel_tol=0.0, abs_tol=1e-8):
        raise ValueError(f"manual formula must sum to exactly 1.0 kg/kg; got {sum(formula.values())}")
    used = {k: v for k, v in formula.items() if v > 1e-12}
    used_ingredients = [by_id[k] for k in used]
    matrix = {k: dict(by_id[k].nutrients_per_kg) for k in used}
    metadata = {k: dict(by_id[k].nutrient_metadata or {}) for k in used}
    c_map = {c.nutrient_id: (c.minimum_per_kg, c.maximum_per_kg) for c in constraints}
    c_meta = {c.nutrient_id: c for c in constraints}
    ratios = tuple((r.numerator_nutrient_id, r.denominator_nutrient_id,
                    r.minimum_ratio, r.denominator_minimum) for r in ratio_constraints)
    report = validate_formula(
        used, matrix, c_map,
        inclusion_bounds={i.ingredient_id: (i.min_inclusion, i.max_inclusion) for i in used_ingredients},
        ratio_constraints=ratios, nutrient_metadata=metadata,
        constraint_metadata=c_meta, require_metadata=True,
    )
    return {"passed": report.passed, "errors": list(report.errors),
            "mass_fraction": report.mass_fraction, "nutrient_totals": dict(report.nutrient_totals),
            "status": "PASS" if report.passed else "NON_COMPLIANT"}


def analyze_manual_formula(
    inclusions: Mapping[str, float],
    ingredients: Sequence[Ingredient],
    constraints: Sequence[NutrientConstraint],
    *,
    ratio_constraints: Sequence[RatioConstraint] = (),
    input_unit: str = "FRACTION",
    prices_per_kg: Mapping[str, float] | None = None,
    batch_size_kg: float | None = None,
    accepted_deviation_nutrient_ids: Sequence[str] = (),
    override_reason: str | None = None,
    original_constraints: Sequence[NutrientConstraint] | None = None,
) -> dict:
    """Analyze an exact user-entered formula without optimizing or silently normalizing it."""
    if input_unit not in {"FRACTION", "PERCENT"}:
        raise ValueError("input_unit must be FRACTION or PERCENT")
    if input_unit == "PERCENT":
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in inclusions.values()):
            raise ValueError("percentage formula values must be finite numbers")
        fractions = {k: float(v) / 100.0 for k, v in inclusions.items()}
    else:
        fractions = dict(inclusions)
    validation = _validate_inclusion_formula(fractions, ingredients, constraints, ratio_constraints)
    original_validation = None
    if original_constraints is not None:
        original_validation = _validate_inclusion_formula(fractions, ingredients, original_constraints, ratio_constraints)
    by_id = {i.ingredient_id: i for i in ingredients}
    used = {k: v for k, v in fractions.items() if v > 1e-12}
    prices = dict(prices_per_kg or {})
    if prices_per_kg is not None and set(prices) != set(used):
        raise ValueError("prices_per_kg must cover exactly the used formula ingredients")
    if prices_per_kg is None:
        prices = {k: float(by_id[k].cost_per_kg) for k in used if by_id[k].cost_per_kg > 0}
    cost_complete = set(prices) == set(used) and all(
        isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0
        for v in prices.values()
    )
    currencies = {by_id[k].cost_currency for k in used if by_id[k].cost_currency}
    if len(currencies) > 1:
        cost_complete = False
    cost = sum(used[k] * prices[k] for k in used) if cost_complete else None
    if batch_size_kg is not None and (isinstance(batch_size_kg, bool) or not isinstance(batch_size_kg, (int, float)) or not math.isfinite(batch_size_kg) or batch_size_kg <= 0):
        raise ValueError("batch_size_kg must be finite and >0")
    contribution = {}
    for ingredient_id, fraction in used.items():
        ing = by_id[ingredient_id]
        contribution[ingredient_id] = {
            "inclusion_fraction": fraction,
            "inclusion_percent": fraction * 100,
            "amount_kg_per_tonne": fraction * 1000,
            "nutrient_contribution": {n: fraction * v for n, v in ing.nutrients_per_kg.items()},
            "price_per_kg": prices.get(ingredient_id),
            "cost_contribution_per_kg_feed": None if not cost_complete else fraction * prices[ingredient_id],
        }
    if isinstance(accepted_deviation_nutrient_ids, str):
        raise ValueError("accepted_deviation_nutrient_ids must be a sequence, not a string")
    accepted = sorted(set(accepted_deviation_nutrient_ids))
    if accepted and (not isinstance(override_reason, str) or not override_reason.strip()):
        raise ValueError("accepted deviations require a non-empty override_reason")
    if accepted:
        unknown = set(accepted) - {c.nutrient_id for c in constraints}
        if unknown:
            raise ValueError(f"accepted deviation references unknown nutrient IDs: {sorted(unknown)}")
    return {
        "status": "PASS" if validation["passed"] else ("EXPERT_ACCEPTED_DEVIATION_NOT_COMPLIANT" if accepted else "NON_COMPLIANT"),
        "active_profile_validation": validation,
        "original_profile_validation": original_validation,
        "ingredient_breakdown": contribution,
        "nutrient_totals": validation["nutrient_totals"],
        "ingredient_cost_per_kg_feed": cost,
        "batch_cost": None if cost is None or batch_size_kg is None else cost * batch_size_kg,
        "cost_status": "COMPLETE" if cost_complete else "INCOMPLETE",
        "cost_currency": next(iter({by_id[k].cost_currency for k in used if by_id[k].cost_currency}), None),
        "accepted_deviation_nutrient_ids": accepted,
        "override_reason": override_reason,
        "compliance_claim": "NOT_COMPLIANT" if not validation["passed"] else "MEETS_ACTIVE_PROFILE_ONLY",
        "production_eligible": False,
        "method": "EXACT_USER_FORMULA_ANALYSIS_NO_OPTIMIZATION_NO_AUTO_NORMALIZATION",
    }



def analyze_manual_formula_partial(
    inclusions: Mapping[str, float],
    ingredients: Sequence[object],
    requirements: Sequence[object],
) -> dict:
    """Return a non-compliance partial report without treating absent nutrients as zero.

    Only nutrient totals supported by a compatible value for every included ingredient
    are reported as totals. Incomplete rows expose a known subtotal separately and keep
    the actual supply unknown. The formula is never normalized or optimized.
    """
    if not isinstance(inclusions, Mapping) or not inclusions:
        raise ValueError("partial analysis requires a non-empty inclusion mapping")
    if not ingredients:
        raise ValueError("partial analysis requires ingredient identities")
    fractions: dict[str, float] = {}
    for key, raw in inclusions.items():
        if not isinstance(key, str) or not key or isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise ValueError("partial analysis contains an invalid inclusion")
        value = float(raw)
        if not math.isfinite(value) or value < 0 or value > 1:
            raise ValueError(f"invalid inclusion fraction for {key}")
        fractions[key] = value
    mass_fraction = sum(fractions.values())
    if not math.isclose(mass_fraction, 1.0, rel_tol=0.0, abs_tol=1e-8):
        raise ValueError(f"manual formula must sum to exactly 1.0 kg/kg; got {mass_fraction}")
    by_id = {str(_analysis_field(item, "ingredient_id", "")): item for item in ingredients}
    if len(by_id) != len(ingredients) or set(fractions) - set(by_id):
        raise ValueError("partial analysis ingredient IDs must uniquely cover the formula")
    used = {key: value for key, value in fractions.items() if value > 1e-12}

    def compatible(item, nutrient_id, unit, basis, digestibility_system, energy_system):
        nutrient_map = _analysis_field(item, "nutrients", {}) or {}
        record = nutrient_map.get(nutrient_id)
        if record is None:
            return None
        value = _analysis_field(record, "value")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            return None
        if _analysis_field(record, "unit") != unit or _analysis_field(record, "basis") != basis:
            return None
        if digestibility_system is not None and _analysis_field(record, "digestibility_system") != digestibility_system:
            return None
        if energy_system is not None and _analysis_field(record, "energy_system") != energy_system:
            return None
        return float(value)

    nutrient_rows = []
    complete_totals: dict[str, float] = {}
    for requirement in requirements:
        nutrient_id = str(_analysis_field(requirement, "nutrient_id", ""))
        ratio_denominator_id = _analysis_field(requirement, "ratio_energy_nutrient_id")
        requested_values = [(nutrient_id, _analysis_field(requirement, "ratio_numerator_unit") or _analysis_field(requirement, "unit"),
                            _analysis_field(requirement, "basis"),
                            _analysis_field(requirement, "digestibility_system"),
                            None if ratio_denominator_id else _analysis_field(requirement, "energy_system"))]
        if ratio_denominator_id:
            requested_values.append((str(ratio_denominator_id),
                                     _analysis_field(requirement, "ratio_denominator_unit"),
                                     _analysis_field(requirement, "basis"),
                                     "not_applicable",
                                     _analysis_field(requirement, "energy_system")))
        subtotals = {key: 0.0 for key, *_ in requested_values}
        missing_by_ingredient: dict[str, list[str]] = {}
        for ingredient_id, fraction in used.items():
            ingredient = by_id[ingredient_id]
            for key, unit, basis, digestibility_system, energy_system in requested_values:
                value = compatible(ingredient, key, unit, basis, digestibility_system, energy_system)
                if value is None:
                    missing_by_ingredient.setdefault(ingredient_id, []).append(key)
                else:
                    subtotals[key] += fraction * value
        missing_ids = sorted(missing_by_ingredient)
        if missing_ids:
            supply = None
            status = "MISSING"
        elif ratio_denominator_id:
            denominator = subtotals[str(ratio_denominator_id)]
            supply = subtotals[nutrient_id] * 1000.0 / denominator if denominator > 0 else None
            lower = _analysis_field(requirement, "lower")
            upper = _analysis_field(requirement, "upper")
            status = "MISSING" if supply is None else "WITHIN_RANGE" if (
                (lower is None or supply >= float(lower) - 1e-8)
                and (upper is None or supply <= float(upper) + 1e-8)
            ) else "OUT_OF_RANGE"
        else:
            supply = subtotals[nutrient_id]
            lower = _analysis_field(requirement, "lower")
            upper = _analysis_field(requirement, "upper")
            status = "WITHIN_RANGE" if (
                (lower is None or supply >= float(lower) - 1e-8)
                and (upper is None or supply <= float(upper) + 1e-8)
            ) else "OUT_OF_RANGE"
        if not missing_ids and supply is not None:
            complete_totals[nutrient_id] = float(supply)
            if ratio_denominator_id:
                complete_totals[str(ratio_denominator_id)] = subtotals[str(ratio_denominator_id)]
        nutrient_rows.append({
            "nutrient_id": nutrient_id,
            "supply": None if missing_ids else supply,
            "known_subtotal": None if ratio_denominator_id else subtotals[nutrient_id],
            "known_subtotal_by_nutrient": dict(subtotals),
            "unit": _analysis_field(requirement, "unit"),
            "basis": _analysis_field(requirement, "basis"),
            "digestibility_system": _analysis_field(requirement, "digestibility_system"),
            "energy_system": _analysis_field(requirement, "energy_system"),
            "lower": _analysis_field(requirement, "lower"),
            "upper": _analysis_field(requirement, "upper"),
            "status": status,
            "missing_ingredients": missing_ids,
            "missing_ingredient_nutrients": missing_by_ingredient,
            "coverage_complete": not missing_ids,
        })

    ingredient_breakdown = {}
    for ingredient_id, fraction in used.items():
        ingredient = by_id[ingredient_id]
        nutrient_map = _analysis_field(ingredient, "nutrients", {}) or {}
        contributions = {}
        for nutrient_id, record in nutrient_map.items():
            value = _analysis_field(record, "value")
            basis = _analysis_field(record, "basis")
            if basis == "as_fed" and isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)):
                contributions[str(nutrient_id)] = fraction * float(value)
        ingredient_breakdown[ingredient_id] = {
            "inclusion_fraction": fraction,
            "inclusion_percent": fraction * 100.0,
            "amount_kg_per_tonne": fraction * 1000.0,
            "nutrient_contribution": contributions,
            "profile_coverage": "AVAILABLE" if nutrient_map else "MISSING",
            "known_nutrient_ids": sorted(contributions),
        }
    incomplete = any(row["status"] == "MISSING" for row in nutrient_rows)
    return {
        "status": "PARTIAL_DATA_ONLY" if incomplete else "ANALYZED",
        "analysis_mode": "PARTIAL_DATA_ONLY" if incomplete else "EXACT_FORMULA_PARTIAL_ENGINE",
        "active_profile_validation": {
            "passed": False if incomplete else all(row["status"] == "WITHIN_RANGE" for row in nutrient_rows),
            "mass_fraction": mass_fraction,
            "nutrient_totals": complete_totals,
        },
        "nutrient_totals": complete_totals,
        "nutrients": nutrient_rows,
        "ingredient_breakdown": ingredient_breakdown,
        "ingredient_cost_per_kg_feed": None,
        "cost_status": "INCOMPLETE",
        "cost_currency": None,
        "production_eligible": False,
        "formula_changed": False,
        "optimization_performed": False,
        "warnings": [
            "PARTIAL_NUTRIENT_COVERAGE: مقادیر ثبت‌نشده صفر فرض نشده‌اند؛ جمع شناخته‌شده فقط زیرمجموعه داده‌های موجود است و مقدار کل/کفایت این مواد مغذی نامشخص می‌ماند."
        ] if incomplete else [],
        "method": "V1_6_3_PARTIAL_EXACT_FORMULA_ANALYSIS_NO_NORMALIZATION",
    }


def _analysis_field(item, key: str, default=None):
    if isinstance(item, Mapping):
        return item.get(key, default)
    return getattr(item, key, default)


def optimize_manual_workbench(
    workbench: Mapping,
    *,
    max_cost_per_kg: float | None = None,
    objective_name: str = "MIN_COST_AFTER_MANUAL_EDITS",
    locked_inclusions: Mapping[str, float] | None = None,
) -> dict:
    """Re-optimize the edited ingredient list and active constraints from scratch."""
    if workbench.get("status") != "DRAFT_READY":
        raise ValueError("workbench must be a DRAFT_READY object")
    ingredients = list(workbench["ingredients"])
    constraints = list(workbench["constraints"])
    ratios = list(workbench["ratio_constraints"])
    locks = locked_inclusions or {}
    _validate_fraction_map(locks, "locked_inclusions") if locks else None
    by_id = {i.ingredient_id: i for i in ingredients}
    if set(locks) - set(by_id):
        raise ValueError("locked inclusion contains unknown ingredient IDs")
    for ingredient_id, fraction in locks.items():
        old = by_id[ingredient_id]
        if fraction < old.min_inclusion - 1e-12 or fraction > old.max_inclusion + 1e-12:
            raise ValueError(f"locked inclusion for {ingredient_id} is outside workbench bounds")
        by_id[ingredient_id] = replace(old, min_inclusion=float(fraction), max_inclusion=float(fraction))
    ingredients = list(by_id.values())
    audit_log = list(workbench.get("audit_log", []))
    warnings = list(workbench.get("warnings", []))
    run_mode = workbench.get("run_mode", "SCENARIO")
    if locks:
        run_mode = "SCENARIO"
        for ingredient_id, fraction in locks.items():
            audit_log.append({"action": "LOCK_INCLUSION_AT_OPTIMIZE", "ingredient_id": ingredient_id,
                              "fraction": fraction, "reason": "User lock supplied at optimization step"})
        warnings.append("OPTIMIZE_TIME_LOCKS_FORCE_SCENARIO_MODE")
    result = solve_least_cost(
        ingredients, constraints, ratio_constraints=ratios,
        run_mode=run_mode,
        max_cost_per_kg=max_cost_per_kg, objective_name=objective_name,
    )
    if result.status not in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
        return {"status": result.status, "message": result.message,
                "audit_log": audit_log,
                "warnings": warnings,
                "production_eligible": False, "solver_result": result}
    active_validation = _validate_inclusion_formula(
        result.inclusion_fraction, ingredients, constraints, ratios
    )
    original_validation = None
    original_constraints = workbench.get("base_constraints")
    if original_constraints:
        original_validation = _validate_inclusion_formula(
            result.inclusion_fraction, ingredients, original_constraints,
            workbench.get("base_ratio_constraints", ratios),
        )
    expert_override = any(
        e["action"] in {"RELAX_OR_REMOVE_NUTRIENT_CONSTRAINT", "RELAX_INCLUSION_BOUNDS",
                        "LOCK_INCLUSION_OUTSIDE_BOUNDS", "REMOVE_RATIO_CONSTRAINT",
                        "REPLACE_RATIO_CONSTRAINT_SET", "LOCK_INCLUSION_AT_OPTIMIZE"}
        for e in workbench.get("audit_log", [])
    )
    return {
        "status": "OPTIMIZED_WITH_EXPERT_OVERRIDE" if expert_override else "OPTIMIZED_MANUAL_DRAFT",
        "inclusion_fraction": dict(result.inclusion_fraction),
        "inclusion_percent": {k: v * 100 for k, v in result.inclusion_fraction.items()},
        "cost_per_kg": result.objective_cost_per_kg,
        "cost_currency": result.cost_currency,
        "nutrient_totals": dict(result.nutrient_totals or {}),
        "ratio_values": dict(result.ratio_values or {}),
        "active_profile_validation": active_validation,
        "original_profile_validation": original_validation,
        "sensitivity_report": result.sensitivity_report,
        "solver_message": result.message,
        "run_mode": result.run_mode,
        "audit_log": audit_log,
        "warnings": warnings,
        "expert_override_authorized": workbench.get("expert_override_authorized", False),
        "compliance_claim": "MEETS_ACTIVE_PROFILE_ONLY" if active_validation["passed"] else "NOT_COMPLIANT",
        "production_eligible": False,
        "policy": "Manual draft is fully re-optimized and independently checked. Any removed/relaxed original constraint remains visible in original_profile_validation and does not become compliant by acknowledgement.",
    }
