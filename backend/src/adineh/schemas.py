from __future__ import annotations

from typing import Any, Literal
from datetime import date, datetime, timezone
from uuid import UUID
import math
import os
from pydantic import BaseModel, ConfigDict, Field, model_validator

Basis = Literal["as_fed", "dry_matter"]
EnergySystem = Literal["ME", "ME_WPSA", "ME_AS_REPORTED", "ME_UNSPECIFIED", "AME", "AME_NIRS_REPORTED", "AMEn", "AMEn_BROILER", "NE"]
DigestibilitySystem = Literal[
    "total", "AID", "SID", "available", "available_classical", "available_cobb_unspecified", "available_hubbard_unspecified", "available_unspecified", "digestible", "digestible_unspecified", "DIGESTIBLE_AS_REPORTED", "SID_NIRS_REPORTED", "not_applicable"
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class SourceProvenance(StrictModel):
    source_version_id: str | None = Field(default=None, min_length=1, max_length=160)
    source_id: str = Field(min_length=1, max_length=160)
    source_version: str = Field(min_length=1, max_length=80)
    source_hash: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    locator: str = Field(min_length=1, max_length=240)
    evidence_class: Literal[
        "NASEM_minimum", "breeder_recommendation", "literature_prior",
        "COA", "laboratory", "farm_observation", "farm_target", "owner_proxy", "synthetic", "price_quote", "user_entered"
    ]
    license_status: Literal[
        "unknown", "research_only", "non_commercial", "commercial_permitted", "public_domain"
    ] = "unknown"


class NutrientValue(StrictModel):
    value: float | None
    unit: str = Field(min_length=1, max_length=40)
    basis: Basis
    digestibility_system: DigestibilitySystem = "not_applicable"
    energy_system: EnergySystem | None = None
    provenance: SourceProvenance

    @model_validator(mode="after")
    def check_value(self):
        if self.value is not None and (self.value < 0 or self.value == float("inf") or self.value != self.value):
            raise ValueError("Nutrient value must be finite and non-negative, or null")
        return self


class Ingredient(StrictModel):
    ingredient_id: str = Field(min_length=1, max_length=100)
    lot_id: str | None = Field(default=None, max_length=80)
    canonical_name: str = Field(min_length=1, max_length=160)
    nutrients: dict[str, NutrientValue]
    cost_per_kg: float = Field(gt=0, allow_inf_nan=False)
    cost_currency: str = Field(default="IRR", min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    cost_basis: Literal["per_kg_as_fed"] = "per_kg_as_fed"
    min_inclusion: float = Field(default=0, ge=0, le=1, allow_inf_nan=False)
    max_inclusion: float = Field(default=1, ge=0, le=1, allow_inf_nan=False)
    provenance: SourceProvenance
    cost_provenance: SourceProvenance

    @model_validator(mode="after")
    def check_bounds(self):
        if self.min_inclusion > self.max_inclusion:
            raise ValueError("min_inclusion cannot exceed max_inclusion")
        if self.provenance.evidence_class not in {
            "COA", "laboratory", "literature_prior", "synthetic", "user_entered"
        }:
            raise ValueError("Ingredient provenance must describe composition evidence")
        if self.cost_provenance.evidence_class not in {"price_quote", "user_entered", "synthetic"}:
            raise ValueError("Cost provenance must be price_quote, user_entered or synthetic")
        return self


class RationAnalysisIngredient(StrictModel):
    """Client identifies the lot only; the API resolves assay and price evidence server-side."""
    ingredient_id: str = Field(min_length=1, max_length=100)
    lot_id: str | None = Field(default=None, max_length=80)
    variant_id: str | None = Field(default=None, max_length=80)
    canonical_name: str = Field(min_length=1, max_length=160)
    nutrients: dict[str, NutrientValue] = Field(default_factory=dict)
    cost_per_kg: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    cost_currency: str | None = Field(default=None, min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    cost_basis: Literal["per_kg_as_fed"] | None = None
    min_inclusion: float = Field(default=0, ge=0, le=1, allow_inf_nan=False)
    max_inclusion: float = Field(default=1, ge=0, le=1, allow_inf_nan=False)
    provenance: SourceProvenance | None = None
    cost_provenance: SourceProvenance | None = None

    @model_validator(mode="after")
    def check_analysis_ingredient(self):
        if self.min_inclusion > self.max_inclusion:
            raise ValueError("min_inclusion cannot exceed max_inclusion")
        if self.cost_per_kg is None:
            if any(value is not None for value in (self.cost_currency, self.cost_basis, self.cost_provenance)):
                raise ValueError("Price metadata cannot be supplied without a positive price.")
        elif self.cost_currency is None or self.cost_basis != "per_kg_as_fed" or self.cost_provenance is None:
            raise ValueError("A supplied price requires currency, as-fed basis and provenance.")
        return self


class NutrientRequirement(StrictModel):
    nutrient_id: str = Field(min_length=1, max_length=100)
    unit: str = Field(min_length=1, max_length=40)
    basis: Basis
    digestibility_system: DigestibilitySystem = "not_applicable"
    energy_system: EnergySystem | None = None
    ratio_energy_nutrient_id: str | None = Field(default=None, max_length=100)
    ratio_numerator_unit: str | None = Field(default=None, max_length=40)
    ratio_denominator_unit: str | None = Field(default=None, max_length=40)
    lower: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    upper: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    provenance: SourceProvenance

    @model_validator(mode="after")
    def check_bounds(self):
        if self.lower is None and self.upper is None:
            raise ValueError("At least one of lower or upper requirement bounds is required")
        if self.lower is not None and self.upper is not None and self.lower > self.upper:
            raise ValueError("lower cannot exceed upper")
        ratio_fields = (self.ratio_energy_nutrient_id, self.ratio_numerator_unit, self.ratio_denominator_unit)
        if any(value is not None for value in ratio_fields):
            if any(value is None for value in ratio_fields) or self.energy_system is None or self.basis != "as_fed":
                raise ValueError("Energy-normalized requirements need complete ratio metadata, an energy system and as_fed basis")
        if self.provenance.evidence_class not in {
            "NASEM_minimum", "breeder_recommendation", "farm_target", "synthetic"
        }:
            raise ValueError("Requirement provenance evidence class is not valid")
        return self


class ProxyDeclaration(StrictModel):
    is_proxy: Literal[True]
    requested_profile: Literal["ARIAN"]
    proxy_profile: Literal["ROSS_308"]
    source_version: str = Field(min_length=1)
    source_hash: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    user_acknowledgement: bool

    @model_validator(mode="after")
    def require_ack(self):
        if not self.user_acknowledgement:
            raise ValueError("Arian proxy requires explicit user acknowledgement")
        return self


class RationAnalysisRequest(StrictModel):
    strain_profile_id: str = Field(min_length=1, max_length=100)
    profile_version: str = Field(min_length=1, max_length=80)
    profile_provenance: SourceProvenance
    phase_code: str = Field(min_length=1, max_length=80)
    age_day: int = Field(ge=0)
    sex_basis: Literal["male", "female", "as_hatched", "mixed", "unknown"]
    target_weight_g: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    live_weight_g: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    target_market_weight_g: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    market_class: str | None = Field(default=None, max_length=80)
    early_developing: bool = False
    digestibility_preference: Literal["SID", "digestible", "total"] | None = None
    requirement_policy: Literal["auto", "NASEM_minimum", "breeder_recommendation", "farm_target", "synthetic"]
    currency: str = Field(default="IRR", min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    inclusions: dict[str, float]
    ingredients: list[RationAnalysisIngredient] = Field(min_length=1)
    requirements: list[NutrientRequirement] = Field(min_length=1)
    proxy_declaration: ProxyDeclaration | None = None

    @model_validator(mode="before")
    @classmethod
    def accept_existing_ingredient_models(cls, values):
        if isinstance(values, dict):
            values = dict(values)
            ingredients = values.get("ingredients")
            if isinstance(ingredients, list):
                values["ingredients"] = [
                    item.model_dump(mode="python") if isinstance(item, Ingredient) else item
                    for item in ingredients
                ]
        return values

    @model_validator(mode="after")
    def validate_proxy_presence(self):
        if self.strain_profile_id == "ARIAN" and self.proxy_declaration is None:
            raise ValueError("Arian profile requires an explicit Ross 308 proxy declaration")
        if self.strain_profile_id == "ARIAN":
            if self.requirement_policy not in {"auto", "breeder_recommendation"}:
                raise ValueError("Arian Ross 308 proxy requires breeder_recommendation or auto policy with explicit source-aware selection")
            if self.profile_provenance.evidence_class != "owner_proxy":
                raise ValueError("Arian profile provenance must be owner_proxy")
            if (self.profile_provenance.source_hash != self.proxy_declaration.source_hash or
                    self.profile_provenance.source_version != self.proxy_declaration.source_version):
                raise ValueError("Arian profile provenance must match proxy source version/hash")
        elif self.profile_provenance.evidence_class not in {
            "breeder_recommendation", "NASEM_minimum", "literature_prior", "synthetic", "user_entered"
        }:
            raise ValueError("Profile provenance must identify a source class or an explicitly user-entered preview context")
        if self.strain_profile_id != "ARIAN" and self.proxy_declaration is not None:
            raise ValueError("Proxy declaration is only valid for Arian profile")
        allowed_requirement_classes = (
            {"breeder_recommendation", "NASEM_minimum"}
            if self.requirement_policy == "auto"
            else {self.requirement_policy}
        )
        if any(r.provenance.evidence_class not in allowed_requirement_classes for r in self.requirements):
            raise ValueError("Requirement evidence class must match requirement_policy unless policy is auto; do not blend standards outside source-aware selection")
        if self.requirement_policy == "synthetic" and os.getenv("APP_ENV", "development") == "production":
            raise ValueError("Synthetic requirements are forbidden in production")
        return self


class FormulationRequest(StrictModel):
    strain_profile_id: str = Field(min_length=1, max_length=100)
    profile_version: str = Field(min_length=1, max_length=80)
    profile_provenance: SourceProvenance
    phase_code: str = Field(min_length=1, max_length=80)
    age_day: int = Field(ge=0)
    sex_basis: Literal["male", "female", "as_hatched", "mixed", "unknown"]
    target_weight_g: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    live_weight_g: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    target_market_weight_g: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    market_class: str | None = Field(default=None, max_length=80)
    early_developing: bool = False
    digestibility_preference: Literal["SID", "digestible", "total"] | None = None
    requirement_policy: Literal["auto", "NASEM_minimum", "breeder_recommendation", "farm_target", "synthetic"]
    ingredients: list[Ingredient] = Field(min_length=1)
    requirements: list[NutrientRequirement] = Field(min_length=1)
    currency: str = Field(min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    decimals: int = Field(default=5, ge=2, le=8)
    proxy_declaration: ProxyDeclaration | None = None
    ingredient_use_policy_manifest: list[dict[str, Any]] = Field(default_factory=list)
    research_omitted_requirement_ids: list[str] = Field(default_factory=list, max_length=200)

    @model_validator(mode="after")
    def validate_proxy_presence(self):
        if self.ingredient_use_policy_manifest:
            raise ValueError("Client-supplied ingredient-use policy manifests are forbidden; policies are resolved server-side.")
        if self.strain_profile_id == "ARIAN" and self.proxy_declaration is None:
            raise ValueError("Arian profile requires an explicit Ross 308 proxy declaration")
        if self.strain_profile_id == "ARIAN":
            if self.requirement_policy not in {"auto", "breeder_recommendation"}:
                raise ValueError("Arian Ross 308 proxy can use only its declared breeder profile or source-aware auto selection")
            if self.profile_provenance.evidence_class != "owner_proxy":
                raise ValueError("Arian profile provenance must be owner_proxy")
            if (self.profile_provenance.source_hash != self.proxy_declaration.source_hash or
                    self.profile_provenance.source_version != self.proxy_declaration.source_version):
                raise ValueError("Arian profile provenance must match proxy source version/hash")
        elif self.profile_provenance.evidence_class not in {
            "breeder_recommendation", "NASEM_minimum", "literature_prior", "synthetic"
        }:
            raise ValueError("Profile provenance must identify an approved source class")
        if self.strain_profile_id != "ARIAN" and self.proxy_declaration is not None:
            raise ValueError("Proxy declaration is only valid for Arian profile")
        allowed_requirement_classes = (
            {"breeder_recommendation", "NASEM_minimum"}
            if self.requirement_policy == "auto"
            else {self.requirement_policy}
        )
        if any(r.provenance.evidence_class not in allowed_requirement_classes for r in self.requirements):
            raise ValueError("Requirement evidence class is incompatible with selected policy; auto permits only source-resolved breeder/NASEM rows")
        if self.requirement_policy == "synthetic" and os.getenv("APP_ENV", "development") == "production":
            raise ValueError("Synthetic requirements are forbidden in production")
        return self


class MultiScenarioFormulationRequest(FormulationRequest):
    target_price_per_kg: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    total_budget: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    batch_size_kg: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    balanced_max_price_premium_pct: float | None = Field(default=5.0, ge=0, allow_inf_nan=False)
    premium_max_price_premium_pct: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    diversified_max_price_premium_pct: float | None = Field(default=5.0, ge=0, allow_inf_nan=False)
    unavailable_ingredient_ids: list[str] = Field(default_factory=list)
    as_of_date: date | None = None

    @model_validator(mode="after")
    def validate_multi_scenario_inputs(self):
        if self.total_budget is not None and self.batch_size_kg is None:
            raise ValueError("batch_size_kg is required when total_budget is supplied")
        if len(set(self.unavailable_ingredient_ids)) != len(self.unavailable_ingredient_ids):
            raise ValueError("unavailable_ingredient_ids must be unique")
        selected = {item.ingredient_id for item in self.ingredients}
        unknown = set(self.unavailable_ingredient_ids) - selected
        if unknown:
            raise ValueError(f"Unavailable ingredient IDs must be selected ingredients: {sorted(unknown)}")
        if self.requirement_policy == "synthetic":
            raise ValueError("Multi-scenario formulation requires source-resolved requirements and approved lots; synthetic scenarios use the isolated development endpoint.")
        return self


class ManualWorkbenchRequest(FormulationRequest):
    base_inclusions: dict[str, float] = Field(min_length=1)
    add_ingredient_ids: list[str] = Field(default_factory=list)
    remove_ingredient_ids: list[str] = Field(default_factory=list)
    replace_ingredient_ids: dict[str, str] = Field(default_factory=dict)
    ingredient_bounds: dict[str, list[float]] = Field(default_factory=dict)
    locked_inclusions: dict[str, float] = Field(default_factory=dict)
    forced_inclusion_minimums: dict[str, float] = Field(default_factory=dict)
    change_reason: str = Field(min_length=3, max_length=500)
    manual_price_overrides: dict[str, float] = Field(default_factory=dict)
    max_cost_per_kg: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    total_budget: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    batch_size_kg: float | None = Field(default=None, gt=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def validate_manual_workbench(self):
        ingredient_ids = {item.ingredient_id for item in self.ingredients}
        base_ids = set(self.base_inclusions)
        if not base_ids or not base_ids.issubset(ingredient_ids):
            raise ValueError("base_inclusions must cover selected base ingredient IDs")
        if any(not math.isfinite(value) or value < 0 or value > 1 for value in self.base_inclusions.values()):
            raise ValueError("base inclusion fractions must be finite values in [0,1]")
        if not math.isclose(sum(self.base_inclusions.values()), 1.0, rel_tol=0, abs_tol=1e-8):
            raise ValueError("base formula mass balance must equal 1.0; it is never auto-normalized")
        if len(set(self.add_ingredient_ids)) != len(self.add_ingredient_ids):
            raise ValueError("add_ingredient_ids must be unique")
        if len(set(self.remove_ingredient_ids)) != len(self.remove_ingredient_ids):
            raise ValueError("remove_ingredient_ids must be unique")
        if set(self.add_ingredient_ids) - ingredient_ids:
            raise ValueError("all added ingredient IDs must have selected server-resolvable lots")
        if set(self.add_ingredient_ids) & base_ids:
            raise ValueError("base ingredients cannot also be listed as additions")
        if set(self.remove_ingredient_ids) - base_ids:
            raise ValueError("only base formula ingredients can be removed")
        replacement_sources = set(self.replace_ingredient_ids)
        replacement_targets = list(self.replace_ingredient_ids.values())
        if replacement_sources - base_ids:
            raise ValueError("replacement source IDs must belong to the base formula")
        if any(source == target for source, target in self.replace_ingredient_ids.items()):
            raise ValueError("replacement source and target must differ")
        if len(set(replacement_targets)) != len(replacement_targets):
            raise ValueError("replacement target ingredient IDs must be unique")
        if set(replacement_targets) - ingredient_ids or set(replacement_targets) & base_ids:
            raise ValueError("replacement targets must be selected new ingredient lots, not base ingredients")
        if replacement_sources & set(self.remove_ingredient_ids):
            raise ValueError("an ingredient cannot be both removed and replaced")
        if set(self.add_ingredient_ids) & set(replacement_targets):
            raise ValueError("replacement targets must not also be listed as added ingredients")
        final_ids = (base_ids - set(self.remove_ingredient_ids) - replacement_sources) | set(self.add_ingredient_ids) | set(replacement_targets)
        if not final_ids:
            raise ValueError("manual workbench must retain at least one ingredient")
        for ingredient_id, bounds in self.ingredient_bounds.items():
            if ingredient_id not in final_ids or len(bounds) != 2:
                raise ValueError("ingredient_bounds must reference active ingredients and contain [min,max]")
            low, high = bounds
            if any(not math.isfinite(value) for value in bounds) or low < 0 or high > 1 or low > high:
                raise ValueError("ingredient bounds must satisfy 0 <= min <= max <= 1")
        if set(self.manual_price_overrides) - final_ids:
            raise ValueError("manual price overrides must reference active ingredients")
        if any(not math.isfinite(value) or value <= 0 for value in self.manual_price_overrides.values()):
            raise ValueError("manual price overrides must be finite positive values")
        if self.total_budget is not None and self.batch_size_kg is None:
            raise ValueError("batch_size_kg is required when total_budget is supplied")
        for mapping_name, mapping in (
            ("locked_inclusions", self.locked_inclusions),
            ("forced_inclusion_minimums", self.forced_inclusion_minimums),
        ):
            if set(mapping) - final_ids:
                raise ValueError(f"{mapping_name} references an ingredient that will not be active")
            if any(
                not math.isfinite(value) or value < (1e-12 if mapping_name == "forced_inclusion_minimums" else 0) or value > 1
                for value in mapping.values()
            ):
                raise ValueError(f"{mapping_name} values must be finite fractions in the allowed range")
        if not (
            self.add_ingredient_ids or self.remove_ingredient_ids or self.replace_ingredient_ids
            or self.ingredient_bounds or self.locked_inclusions or self.forced_inclusion_minimums
            or self.manual_price_overrides
        ):
            raise ValueError("at least one explicit manual workbench edit is required")
        if self.requirement_policy == "synthetic":
            raise ValueError("Manual workbench requires source-resolved requirements and approved lots; synthetic inputs are not accepted.")
        return self


class FeedMillSiteCreateRequest(StrictModel):
    site_code: str = Field(min_length=1, max_length=32, pattern=r"^[A-Z0-9_-]{1,32}$")
    site_name: str = Field(min_length=2, max_length=120)
    operation_id: UUID = Field(strict=False)
    timezone: str = Field(default="Asia/Tehran", min_length=1, max_length=80)


class InventoryMovementRequest(StrictModel):
    site_id: UUID = Field(strict=False)
    lot_id: UUID = Field(strict=False)
    operation_id: UUID = Field(strict=False)
    movement_type: Literal["RECEIPT", "ADJUSTMENT_IN", "ADJUSTMENT_OUT"]
    quantity_kg: float = Field(gt=0, allow_inf_nan=False)
    reference_type: str | None = Field(default=None, max_length=80)
    reference_id: UUID | None = Field(default=None, strict=False)
    occurred_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class InventoryLotReserveRequest(StrictModel):
    site_id: UUID = Field(strict=False)
    lot_id: UUID = Field(strict=False)
    operation_id: UUID = Field(strict=False)
    quantity_kg: float = Field(gt=0, allow_inf_nan=False)
    reference_type: str = Field(default="manual", min_length=1, max_length=80)
    reference_id: UUID | None = Field(default=None, strict=False)
    expires_at: datetime | None = None

    @model_validator(mode="after")
    def validate_expiry(self):
        if self.expires_at is not None and self.expires_at.tzinfo is None:
            raise ValueError("Reservation expiry timestamp must include a timezone")
        if self.expires_at is not None and self.expires_at <= datetime.now(timezone.utc):
            raise ValueError("Reservation expiry must be in the future")
        return self

class InventoryReserveRequest(StrictModel):
    site_id: UUID = Field(strict=False)
    ingredient_id: str = Field(min_length=1, max_length=100)
    variant_id: UUID | None = Field(default=None, strict=False)
    operation_id: UUID = Field(strict=False)
    quantity_kg: float = Field(gt=0, allow_inf_nan=False)
    reference_type: str = Field(default="manual", min_length=1, max_length=80)
    reference_id: UUID | None = Field(default=None, strict=False)
    expires_at: datetime | None = None
    as_of_date: date | None = None

    @model_validator(mode="after")
    def check_fefo_inputs(self):
        if self.as_of_date is not None:
            raise ValueError("Atomic FEFO uses the database transaction date; historical as_of_date is not supported.")
        if self.expires_at is not None and self.expires_at.tzinfo is None:
            raise ValueError("Reservation expiry timestamp must include a timezone")
        if self.expires_at is not None and self.expires_at <= datetime.now(timezone.utc):
            raise ValueError("Reservation expiry must be in the future")
        return self


class InventoryOperationRequest(StrictModel):
    reservation_id: UUID = Field(strict=False)
    operation_id: UUID = Field(strict=False)


class InventoryConsumeRequest(StrictModel):
    reservation_id: UUID = Field(strict=False)
    consume_operation_id: UUID = Field(strict=False)


class InventoryBatchTransitionRequest(StrictModel):
    batch_id: UUID = Field(strict=False)
    operation_id: UUID = Field(strict=False)
    action: Literal["release", "consume"]


class InventoryStockProjectionRequest(StrictModel):
    site_id: UUID = Field(strict=False)
    # Optional exact variant choice per ingredient. If omitted, the API only
    # auto-selects when exactly one active approved variant exists.
    variant_ids: dict[str, str] = Field(default_factory=dict)
    formula_inclusions: dict[str, dict[str, float]] = Field(min_length=1)
    daily_feed_production_kg: dict[str, float] = Field(min_length=1)
    horizon_days: int = Field(default=14, ge=1, le=365)
    target_cover_days: int | None = Field(default=None, ge=1, le=365)
    as_of_date: date | None = None
    max_stock_age_days: int = Field(default=1, ge=0, le=30)

    @model_validator(mode="after")
    def validate_projection_inputs(self):
        if set(self.formula_inclusions) != set(self.daily_feed_production_kg):
            raise ValueError("Formula inclusion and daily production keys must match exactly")
        used_ingredients: set[str] = set()
        for formula_id, inclusion in self.formula_inclusions.items():
            if not formula_id or not inclusion:
                raise ValueError("Every production formula must include at least one ingredient")
            values = list(inclusion.values())
            if any(
                not isinstance(value, (int, float)) or isinstance(value, bool)
                or not math.isfinite(float(value)) or value < 0 or value > 1
                for value in values
            ):
                raise ValueError("Ingredient inclusion fractions must be finite values between 0 and 1")
            if abs(sum(values) - 1.0) > 1e-6:
                raise ValueError("Each production formula must have an inclusion mass balance of 1.0")
            used_ingredients.update(inclusion)
        if set(self.variant_ids) - used_ingredients:
            raise ValueError("Variant selections may only reference ingredients used by the production plan")
        for ingredient_id, variant_id in self.variant_ids.items():
            try:
                UUID(variant_id)
            except (TypeError, ValueError, AttributeError) as exc:
                raise ValueError(f"{ingredient_id}: variant selection must be a valid UUID") from exc
        for value in self.daily_feed_production_kg.values():
            if (
                not isinstance(value, (int, float)) or isinstance(value, bool)
                or not math.isfinite(float(value)) or value <= 0
            ):
                raise ValueError("Daily feed production must be finite and positive for every formula")
        # The authoritative date is the inventory site's timezone, validated after
        # the atomic snapshot returns; UTC-date validation here would reject some
        # legitimate local dates near midnight for sites east of UTC.
        return self


class MultiBlendFormulaInput(StrictModel):
    formula_id: str = Field(min_length=1, max_length=100)
    batch_kg: float = Field(gt=0, allow_inf_nan=False)
    batches: int = Field(default=1, ge=1, le=100000)
    formulation: FormulationRequest


class MultiBlendScenarioRequest(StrictModel):
    formulas: list[MultiBlendFormulaInput] = Field(min_length=2, max_length=20)
    stock_kg: dict[str, float] = Field(default_factory=dict)
    max_purchase_kg: dict[str, float] = Field(default_factory=dict)
    max_cost_per_kg_by_formula: dict[str, float] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_multi_blend(self):
        ids = [item.formula_id for item in self.formulas]
        if len(ids) != len(set(ids)):
            raise ValueError("Multi-blend formula IDs must be unique")
        for mapping_name, mapping in (
            ("stock_kg", self.stock_kg),
            ("max_purchase_kg", self.max_purchase_kg),
            ("max_cost_per_kg_by_formula", self.max_cost_per_kg_by_formula),
        ):
            for key, value in mapping.items():
                if not key or not math.isfinite(value) or value < 0:
                    raise ValueError(f"{mapping_name} values must be finite and non-negative")
        return self


class RobustNutrientIntervalInput(StrictModel):
    ingredient_id: str = Field(min_length=1, max_length=100)
    nutrient_id: str = Field(min_length=1, max_length=100)
    lower_per_kg: float = Field(ge=0, allow_inf_nan=False)
    upper_per_kg: float = Field(ge=0, allow_inf_nan=False)
    unit: str = Field(min_length=1, max_length=40)
    basis: Literal["as-fed"] = "as-fed"
    system_id: str = Field(min_length=1, max_length=80)
    scope_type: Literal["INGREDIENT", "VARIANT", "LOT"] = "INGREDIENT"
    interval_semantics: Literal["HARD_BOUNDS", "MIN_MAX_OBSERVED"] = "MIN_MAX_OBSERVED"
    method: str = Field(min_length=1, max_length=120)
    replicate_n: int = Field(default=1, ge=1, le=100000)
    sample_date: date | None = None
    source_id: str = Field(min_length=1, max_length=160)
    source_locator: str = Field(min_length=1, max_length=240)
    status: Literal["SCENARIO"] = "SCENARIO"
    variant_id: str | None = Field(default=None, max_length=100)
    lot_id: str | None = Field(default=None, max_length=80)

    @model_validator(mode="after")
    def validate_interval(self):
        if self.lower_per_kg > self.upper_per_kg:
            raise ValueError("Robust interval lower bound cannot exceed upper bound")
        return self


class RobustScenarioRequest(StrictModel):
    formulation: FormulationRequest
    intervals: list[RobustNutrientIntervalInput] = Field(min_length=1, max_length=2000)
    as_of_date: date | None = None
    max_cost_per_kg: float | None = Field(default=None, ge=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def validate_interval_identity(self):
        keys = [(item.ingredient_id, item.nutrient_id) for item in self.intervals]
        if len(keys) != len(set(keys)):
            raise ValueError("Robust interval ingredient/nutrient keys must be unique")
        if self.as_of_date is not None and self.as_of_date > datetime.now(timezone.utc).date():
            raise ValueError("Robust scenario date cannot be in the future")
        return self


class EngineResponse(StrictModel):
    status: str
    result_class: Literal["analysis", "candidate_only"]
    source_snapshot_hash: str
    payload: dict
    warnings: list[str] = Field(default_factory=list)


class RequirementResolutionRequest(StrictModel):
    strain_profile_id: str = Field(min_length=1, max_length=100)
    sex_basis: Literal["male", "female", "as_hatched", "mixed", "unknown"]
    age_day: int = Field(ge=0, le=70)
    target_market_weight_g: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    live_weight_g: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    market_class: str | None = Field(default=None, max_length=80)
    early_developing: bool = False
    allow_nasem_fallback: bool = True
    proxy_acknowledged: bool = False
    digestibility_preference: Literal["SID", "digestible", "total"] | None = None
    include_research_preview_values: bool = False
    required_nutrients: list[str] = Field(min_length=1, max_length=100)


class NativeStrainCataloguePreviewRequest(StrictModel):
    """Owner-only source catalogue preview; never a solver/production input."""
    strain_profile_id: Literal["INDIAN_RIVER", "ARIAN_BROILER"]
    age_day: int = Field(ge=0, le=70)
    target_market_weight_kg: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    profile_code: str | None = Field(default=None, max_length=80)
    profile_kind: Literal["standard_corn_wheat_soy", "all_plant_protein_based"] = "standard_corn_wheat_soy"
    source_table: str | None = Field(default=None, max_length=20)
    nutrient_ids: list[str] = Field(default_factory=list, max_length=80)

    @model_validator(mode="after")
    def validate_catalogue_preview_scope(self):
        if self.strain_profile_id == "INDIAN_RIVER" and self.target_market_weight_kg is None:
            raise ValueError("Indian River preview requires target_market_weight_kg")
        if self.strain_profile_id == "ARIAN_BROILER" and self.profile_code is not None:
            raise ValueError("profile_code applies only to Indian River")
        if self.strain_profile_id == "INDIAN_RIVER" and self.source_table is not None:
            raise ValueError("source_table applies only to Arian")
        if self.source_table is not None and self.source_table not in {"15", "16", "17", "18", "19"}:
            raise ValueError("Arian source_table must be one of 15, 16, 17 or 18")
        if len(set(self.nutrient_ids)) != len(self.nutrient_ids):
            raise ValueError("nutrient_ids must be unique")
        return self


class IndianRiverReferenceAnalysisRequest(StrictModel):
    """Manual exact-formula comparison to native Indian River references; never a solver input."""
    age_day: int = Field(ge=0, le=70)
    target_market_weight_kg: float = Field(gt=0, allow_inf_nan=False)
    profile_code: str | None = Field(default=None, max_length=80)
    profile_kind: Literal["standard_corn_wheat_soy", "all_plant_protein_based"] = "standard_corn_wheat_soy"
    starter_extension_end_day: int | None = Field(default=None, ge=10, le=14)
    inclusions: dict[str, float]
    ingredients: list[RationAnalysisIngredient] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_reference_analysis_formula(self):
        ingredient_ids = [item.ingredient_id for item in self.ingredients]
        if len(ingredient_ids) != len(set(ingredient_ids)):
            raise ValueError("Indian River analysis requires unique ingredient IDs")
        if set(ingredient_ids) != set(self.inclusions):
            raise ValueError("Formula inclusions must cover exactly the submitted ingredient IDs")
        if not self.inclusions:
            raise ValueError("At least one ingredient inclusion is required")
        if any(
            isinstance(value, bool) or not math.isfinite(float(value)) or not 0 <= float(value) <= 1
            for value in self.inclusions.values()
        ):
            raise ValueError("Ingredient inclusions must be finite fractions between zero and one")
        if not math.isclose(sum(float(value) for value in self.inclusions.values()), 1.0, rel_tol=0, abs_tol=1e-8):
            raise ValueError("Exact-formula analysis requires mass balance of 1.0; the input is never normalized")
        if any(item.lot_id is not None or item.cost_per_kg is not None for item in self.ingredients):
            raise ValueError("This reference-only route accepts manual ingredient matrices only; server lot and price analysis use the verified lot workflow")
        return self


class SyncOperationRequest(StrictModel):
    operation_id: str = Field(pattern=r"^[0-9a-fA-F-]{36}$")
    entity_id: str = Field(pattern=r"^[0-9a-fA-F-]{36}$")
    entity_type: Literal["ingredient_lot", "flock", "feed_mill_constraint", "ration_draft"]
    action: Literal["upsert", "delete"]
    base_version: int = Field(ge=0)
    device_id: str | None = Field(default=None, max_length=120)
    payload: dict


class SyncBatchRequest(StrictModel):
    operations: list[SyncOperationRequest] = Field(min_length=1, max_length=100)


class WorkspaceCreateRequest(StrictModel):
    name: str = Field(min_length=2, max_length=120)


class CoaMetadataRequest(StrictModel):
    object_path: str = Field(min_length=10, max_length=500)
    sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    file_name: str = Field(min_length=1, max_length=180)
    mime_type: Literal["application/pdf", "image/jpeg", "image/png"]


class IngredientLotPriceCreateRequest(StrictModel):
    operation_id: UUID = Field(strict=False)
    price_per_kg_as_fed: float = Field(gt=0, allow_inf_nan=False)
    currency: Literal["IRR", "USD", "EUR"]


class IngredientAnalysisPayload(StrictModel):
    lot_id: UUID = Field(strict=False)
    nutrient_id: str = Field(min_length=1, max_length=100)
    value: float = Field(ge=0, allow_inf_nan=False)
    unit: str = Field(min_length=1, max_length=40)
    basis: Literal["as_fed", "dry_matter"]
    digestibility_system: DigestibilitySystem
    energy_system: EnergySystem | None = None
    method: str = Field(min_length=1, max_length=100)
    lab_name: str = Field(min_length=1, max_length=160)
    uncertainty: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    sample_date: date
    source_version_id: UUID | None = Field(default=None, strict=False)


class IngredientAnalysisSyncRequest(StrictModel):
    operation_id: UUID = Field(strict=False)
    analysis_id: UUID = Field(strict=False)
    base_version: Literal[0] = 0
    payload: IngredientAnalysisPayload


class ReviewDecisionRequest(StrictModel):
    decision: Literal["approved", "rejected"]
    replace_existing: bool = False
    review_note: str | None = Field(default=None, max_length=500)


class LotReviewRequest(StrictModel):
    decision: Literal["verified", "rejected", "provisional"]
    review_note: str | None = Field(default=None, max_length=500)


class CoaReviewRequest(StrictModel):
    decision: Literal["approved", "rejected"]
    review_note: str | None = Field(default=None, max_length=500)


class SourceProfileReviewRequest(StrictModel):
    decision: Literal["approved", "blocked"]
    license_status: Literal["unknown", "research_only", "non_commercial", "commercial_permitted", "public_domain"] | None = None
    review_note: str | None = Field(default=None, max_length=500)


class IngredientUsePolicyReviewRequest(StrictModel):
    decision: Literal["approved", "blocked"]
    review_note: str = Field(min_length=5, max_length=2000)


class IngredientUsePolicyCreateRequest(StrictModel):
    ingredient_id: str = Field(min_length=1, max_length=100)
    policy_version: str = Field(min_length=1, max_length=80)
    source_version_id: str = Field(pattern=r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
    scope: dict[str, Any]
    min_inclusion: float = Field(ge=0, le=1, allow_inf_nan=False)
    max_inclusion: float = Field(ge=0, le=1, allow_inf_nan=False)
    evidence_locator: str = Field(min_length=1, max_length=240)
    policy_label: str = Field(min_length=1, max_length=240)
    creation_note: str = Field(min_length=5, max_length=2000)
    supersedes_policy_id: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")

    @model_validator(mode="after")
    def validate_policy_scope_and_bounds(self):
        try:
            UUID(self.source_version_id)
            if self.supersedes_policy_id:
                UUID(self.supersedes_policy_id)
        except ValueError as exc:
            raise ValueError("Source and superseded policy IDs must be valid UUIDs") from exc
        if self.min_inclusion > self.max_inclusion:
            raise ValueError("Ingredient-use policy bounds must satisfy minimum <= maximum")
        if not self.evidence_locator.strip() or not self.policy_label.strip() or not self.creation_note.strip():
            raise ValueError("Evidence locator, policy label and creation rationale cannot be blank")
        if self.scope.get("species") != "chicken" or self.scope.get("production_class") != "broiler":
            raise ValueError("Current policy authoring supports chicken broilers only")
        strains = self.scope.get("strain_profile_ids")
        sexes = self.scope.get("sex_basis")
        if (not isinstance(strains, list) or not strains
            or any(not isinstance(item, str) or not item.strip() for item in strains)
            or len(strains) != len(set(strains))):
            raise ValueError("At least one exact strain_profile_id is required")
        if (not isinstance(sexes, list) or not sexes
            or any(not isinstance(item, str) or item not in {"male", "female", "as_hatched", "mixed", "any"} for item in sexes)
            or len(sexes) != len(set(sexes))):
            raise ValueError("sex_basis must contain supported sex categories")
        age_min, age_max = self.scope.get("age_day_min"), self.scope.get("age_day_max")
        if (not isinstance(age_min, int) or isinstance(age_min, bool)
            or not isinstance(age_max, int) or isinstance(age_max, bool)
            or age_min < 0 or age_max < age_min):
            raise ValueError("A valid inclusive age_day_min/age_day_max range is required")
        weight_min = self.scope.get("target_market_weight_min_g")
        weight_max = self.scope.get("target_market_weight_max_g")
        for weight in (weight_min, weight_max):
            if weight is not None and (
                not isinstance(weight, (int, float)) or isinstance(weight, bool)
                or not math.isfinite(float(weight)) or weight <= 0
            ):
                raise ValueError("Market-weight scope bounds must be finite positive numbers")
        if weight_min is not None and weight_max is not None and weight_min > weight_max:
            raise ValueError("Market-weight scope minimum cannot exceed maximum")
        market_class = self.scope.get("market_class")
        if market_class is not None and (not isinstance(market_class, str) or not market_class.strip()):
            raise ValueError("market_class must be a non-empty string when supplied")
        return self


class IngredientVariantCreateRequest(StrictModel):
    operation_id: UUID = Field(strict=False)
    ingredient_id: str = Field(min_length=1, max_length=100)
    variant_code: str = Field(pattern=r"^[A-Z0-9][A-Z0-9._-]{0,63}$")
    variant_name: str = Field(min_length=2, max_length=160)
    specification: dict[str, Any] = Field(default_factory=dict)
    source_provenance: SourceProvenance


class IngredientVariantReviewRequest(StrictModel):
    variant_id: UUID = Field(strict=False)
    operation_id: UUID = Field(strict=False)
    decision: Literal["approve", "block", "supersede"]
    review_note: str = Field(min_length=8, max_length=2000)


class IngredientLotVariantBindRequest(StrictModel):
    lot_id: UUID = Field(strict=False)
    variant_id: UUID = Field(strict=False)
    operation_id: UUID = Field(strict=False)
    binding_provenance: SourceProvenance


class IngredientVariantDraftUpdateRequest(StrictModel):
    variant_id: UUID = Field(strict=False)
    operation_id: UUID = Field(strict=False)
    variant_name: str = Field(min_length=2, max_length=160)
    specification: dict[str, Any] = Field(default_factory=dict)
    source_provenance: SourceProvenance


class IngredientVariantReviewerAssignRequest(StrictModel):
    variant_id: UUID = Field(strict=False)
    reviewer_user_id: UUID = Field(strict=False)
    operation_id: UUID = Field(strict=False)
    assignment_note: str = Field(min_length=8, max_length=2000)


class AutoFormulationRequest(StrictModel):
    """Minimal flock-first input for server-side automatic broiler formulation.

    Ingredient preferences are hints, never an allow-list. Price inputs are
    optional and must never replace verified lot pricing or scientific gates.
    """
    strain_profile_id: str = Field(min_length=1, max_length=100)
    age_day: int = Field(ge=0, le=365)
    live_weight_g: float = Field(gt=0, allow_inf_nan=False)
    sex_basis: Literal["male", "female", "as_hatched", "mixed"] = "as_hatched"
    target_market_weight_g: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    market_class: str | None = Field(default=None, max_length=80)
    early_developing: bool = False
    digestibility_preference: Literal["SID", "digestible", "total"] | None = None
    bird_count: int | None = Field(default=None, gt=0)
    target_price_per_kg: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    currency: str = Field(default="IRR", min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    preferred_ingredient_ids: list[str] = Field(default_factory=list, max_length=100)
    ingredient_price_hints_per_kg: dict[str, float] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_optional_hints(self):
        if len(set(self.preferred_ingredient_ids)) != len(self.preferred_ingredient_ids):
            raise ValueError("preferred_ingredient_ids must be unique")
        if any(not key.strip() for key in self.ingredient_price_hints_per_kg):
            raise ValueError("Ingredient price hint keys must be non-empty ingredient IDs")
        if any(
            isinstance(value, bool) or not math.isfinite(value) or value <= 0
            for value in self.ingredient_price_hints_per_kg.values()
        ):
            raise ValueError("Ingredient price hints must be finite positive values")
        return self
