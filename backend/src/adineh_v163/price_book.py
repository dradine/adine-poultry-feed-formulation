"""Versioned manual/market price book with explicit units, freshness and provenance.

All solver prices are normalized to integer IRR/kg. Display in toman is a UI concern.
ITPNews values are market references, not supplier contracts or proof of stock.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Mapping, Sequence
import math

from .formulation import Ingredient


PRICE_UNITS = {
    "IRR_PER_KG": (Decimal("1"), "IRR"),
    "TOMAN_PER_KG": (Decimal("10"), "IRR"),
    "IRR_PER_TONNE": (Decimal("0.001"), "IRR"),
    "TOMAN_PER_TONNE": (Decimal("0.01"), "IRR"),
    "IRR_PER_BAG": (None, "IRR"),
    "TOMAN_PER_BAG": (None, "IRR"),
}
QUOTE_KINDS = {"MANUAL_OVERRIDE", "SUPPLIER_OFFER", "MARKET_REFERENCE", "INVOICE_HISTORY"}
QUOTE_STATUSES = {"PENDING_REVIEW", "APPROVED", "REJECTED", "EXPIRED"}
DEFAULT_OPTIONAL_ADDON_IDS = {"PHYTASE", "XYLANASE", "PROTEASE", "TOXIN_BINDER", "BETAINE"}
DEFAULT_PHASE_CONTROLLED_IDS = {"VITAMIN_PREMIX", "MINERAL_PREMIX"}


@dataclass(frozen=True)
class PriceQuote:
    quote_id: str
    ingredient_id: str
    price_value: float
    price_unit: str
    quote_date: date
    quote_kind: str
    source_name: str
    status: str = "PENDING_REVIEW"
    variant_id: str | None = None
    supplier: str | None = None
    origin: str | None = None
    region: str | None = None
    pack_weight_kg: float | None = None
    landed_adjustment_irr_per_kg: float = 0.0
    market_min_irr_per_kg: float | None = None
    market_max_irr_per_kg: float | None = None
    source_id: str | None = None
    source_url: str | None = None
    source_locator: str | None = None
    source_lineage: str | None = None
    approved_by: str | None = None
    approved_date: date | None = None
    notes: str | None = None
    unit_status: str = "EXPLICIT"
    delivery_cost_included: bool = False
    valid_until: date | None = None
    site_id: str | None = None
    lot_id: str | None = None
    observed_at: datetime | None = None

    def validate(self) -> None:
        if not self.quote_id or not self.ingredient_id or not self.source_name:
            raise ValueError("quote_id, ingredient_id and source_name are required")
        if self.price_unit not in PRICE_UNITS:
            raise ValueError(f"unsupported price_unit: {self.price_unit}")
        if self.quote_kind not in QUOTE_KINDS:
            raise ValueError(f"unsupported quote_kind: {self.quote_kind}")
        if self.status not in QUOTE_STATUSES:
            raise ValueError(f"unsupported quote status: {self.status}")
        if self.unit_status not in {"EXPLICIT", "USER_CONFIRMED", "PORTAL_UNIT_NOT_EXPLICIT", "CROSS_CHECKED_ASSUMPTION_REQUIRES_REVIEW"}:
            raise ValueError("unsupported unit_status")
        if not isinstance(self.delivery_cost_included, bool):
            raise ValueError("delivery_cost_included must be boolean")
        if not isinstance(self.quote_date, date):
            raise ValueError("quote_date must be a date")
        if self.valid_until is not None and (not isinstance(self.valid_until, date) or self.valid_until < self.quote_date):
            raise ValueError("valid_until must be a date on or after quote_date")
        if isinstance(self.price_value, bool) or not isinstance(self.price_value, (int, float)) or not math.isfinite(self.price_value) or self.price_value <= 0:
            raise ValueError("price_value must be finite and >0")
        if isinstance(self.landed_adjustment_irr_per_kg, bool) or not isinstance(self.landed_adjustment_irr_per_kg, (int, float)) or not math.isfinite(self.landed_adjustment_irr_per_kg):
            raise ValueError("landed_adjustment_irr_per_kg must be finite")
        if self.price_unit.endswith("PER_BAG") and (
            self.pack_weight_kg is None or isinstance(self.pack_weight_kg, bool)
            or not isinstance(self.pack_weight_kg, (int, float)) or not math.isfinite(self.pack_weight_kg)
            or self.pack_weight_kg <= 0
        ):
            raise ValueError("bag prices require a positive pack_weight_kg")
        for name, value in (("market_min_irr_per_kg", self.market_min_irr_per_kg),
                            ("market_max_irr_per_kg", self.market_max_irr_per_kg)):
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
                raise ValueError(f"{name} must be finite and >=0")
        if self.market_min_irr_per_kg is not None and self.market_max_irr_per_kg is not None and self.market_min_irr_per_kg > self.market_max_irr_per_kg:
            raise ValueError("market minimum cannot exceed market maximum")
        if self.status == "APPROVED" and (not self.approved_by or not isinstance(self.approved_date, date)):
            raise ValueError("approved quotes require approved_by and approved_date")
        if self.status == "APPROVED" and self.unit_status in {"PORTAL_UNIT_NOT_EXPLICIT", "CROSS_CHECKED_ASSUMPTION_REQUIRES_REVIEW"}:
            raise ValueError("approved quote cannot retain an unconfirmed unit assumption")


def normalize_price_to_irr_per_kg(
    price_value: float | int | str,
    price_unit: str,
    pack_weight_kg: float | None = None,
) -> int:
    """Normalize IRR/toman per kg, tonne or bag to rounded integer IRR/kg."""
    if price_unit not in PRICE_UNITS:
        raise ValueError(f"unsupported price_unit: {price_unit}")
    try:
        value = Decimal(str(price_value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("price_value is not a valid decimal") from exc
    if not value.is_finite() or value <= 0:
        raise ValueError("price_value must be finite and >0")
    factor, _ = PRICE_UNITS[price_unit]
    if factor is None:
        if pack_weight_kg is None:
            raise ValueError("pack_weight_kg is required for bag pricing")
        pack = Decimal(str(pack_weight_kg))
        if not pack.is_finite() or pack <= 0:
            raise ValueError("pack_weight_kg must be finite and >0")
        factor = (Decimal("10") if price_unit.startswith("TOMAN") else Decimal("1")) / pack
    normalized = value * factor
    return int(normalized.quantize(Decimal("1")))


def normalize_price_to_toman_per_kg(price_value: float | int | str, price_unit: str,
                                    pack_weight_kg: float | None = None) -> float:
    return normalize_price_to_irr_per_kg(price_value, price_unit, pack_weight_kg) / 10.0


def build_price_snapshot(
    quotes: Sequence[PriceQuote],
    *,
    as_of_date: date,
    max_age_days: int = 7,
    requested_variants: Mapping[str, str | None] | None = None,
    selected_quote_ids: Mapping[str, str] | None = None,
    allow_generic_variant_quote: bool = False,
    allow_stale: bool = False,
    site_id: str | None = None,
    allow_global_quotes: bool = False,
) -> dict:
    if not isinstance(as_of_date, date):
        raise ValueError("as_of_date must be a date")
    if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or max_age_days < 0:
        raise ValueError("max_age_days must be a non-negative integer")
    if requested_variants is not None and not isinstance(requested_variants, Mapping):
        raise ValueError("requested_variants must be a mapping")
    if selected_quote_ids is not None and not isinstance(selected_quote_ids, Mapping):
        raise ValueError("selected_quote_ids must be a mapping")
    if not isinstance(allow_generic_variant_quote, bool) or not isinstance(allow_stale, bool) or not isinstance(allow_global_quotes, bool):
        raise ValueError("allow_generic_variant_quote, allow_stale and allow_global_quotes must be boolean")
    if site_id is not None and (not isinstance(site_id, str) or not site_id.strip()):
        raise ValueError("site_id must be a non-empty string when supplied")
    requested_variants = requested_variants or {}
    selected_quote_ids = selected_quote_ids or {}
    if any(v is not None and (not isinstance(v, str) or not v.strip()) for v in requested_variants.values()):
        raise ValueError("requested variant IDs must be non-empty strings or None")
    if any(not isinstance(v, str) or not v.strip() for v in selected_quote_ids.values()):
        raise ValueError("selected quote IDs must be non-empty strings")
    grouped: dict[str, list[tuple[PriceQuote, int, int]]] = {}
    rejected = []
    stale = []
    for q in quotes:
        q.validate()
        if q.status != "APPROVED":
            rejected.append({"quote_id": q.quote_id, "reason": "NOT_APPROVED"})
            continue
        if q.site_id is not None and q.site_id != site_id:
            rejected.append({"quote_id": q.quote_id, "reason": "SITE_ID_MISMATCH"})
            continue
        if q.site_id is None and site_id is not None and not allow_global_quotes:
            rejected.append({"quote_id": q.quote_id, "reason": "GLOBAL_QUOTE_NOT_ALLOWED_FOR_SITE"})
            continue
        if q.valid_until is not None and as_of_date > q.valid_until:
            rejected.append({"quote_id": q.quote_id, "reason": "CONTRACT_OR_OFFER_EXPIRED",
                             "valid_until": q.valid_until.isoformat()})
            continue
        if q.quote_date > as_of_date:
            rejected.append({"quote_id": q.quote_id, "reason": "FUTURE_DATED"})
            continue
        age = (as_of_date - q.quote_date).days
        if age > max_age_days and not allow_stale:
            stale.append({"quote_id": q.quote_id, "ingredient_id": q.ingredient_id, "age_days": age})
            continue
        base = normalize_price_to_irr_per_kg(q.price_value, q.price_unit, q.pack_weight_kg)
        landed = base + int(round(q.landed_adjustment_irr_per_kg))
        if landed <= 0:
            rejected.append({"quote_id": q.quote_id, "reason": "NON_POSITIVE_LANDED_PRICE"})
            continue
        grouped.setdefault(q.ingredient_id, []).append((q, landed, age))

    priority = {"MANUAL_OVERRIDE": 0, "SUPPLIER_OFFER": 1, "MARKET_REFERENCE": 2, "INVOICE_HISTORY": 3}
    selected, provenance, warnings = {}, {}, []
    ambiguous_quotes = []
    all_ids = set(grouped) | set(requested_variants)
    for ingredient_id in sorted(all_ids):
        candidates = grouped.get(ingredient_id, [])
        requested_variant = requested_variants.get(ingredient_id)
        compatible = []
        for q, landed, age in candidates:
            if requested_variant is None:
                if q.variant_id is None:
                    compatible.append((q, landed, age, False))
            elif q.variant_id == requested_variant:
                compatible.append((q, landed, age, False))
            elif q.variant_id is None and allow_generic_variant_quote:
                compatible.append((q, landed, age, True))
        requested_quote_id = selected_quote_ids.get(ingredient_id)
        if requested_quote_id:
            compatible = [x for x in compatible if x[0].quote_id == requested_quote_id]
        if not compatible:
            continue
        compatible.sort(key=lambda x: (priority[x[0].quote_kind], -x[0].quote_date.toordinal(), x[0].quote_id))
        top_priority = priority[compatible[0][0].quote_kind]
        top_date = compatible[0][0].quote_date
        top_group = [x for x in compatible if priority[x[0].quote_kind] == top_priority and x[0].quote_date == top_date]
        if len(top_group) > 1 and not requested_quote_id:
            ambiguous_quotes.append({"ingredient_id": ingredient_id,
                                     "candidate_quote_ids": sorted(x[0].quote_id for x in top_group),
                                     "quote_kind": top_group[0][0].quote_kind,
                                     "quote_date": top_date.isoformat(),
                                     "reason": "MULTIPLE_TOP_PRIORITY_QUOTES_REQUIRE_EXPLICIT_SELECTION"})
            continue
        q, landed, age, generic = top_group[0]
        selected[ingredient_id] = landed
        provenance[ingredient_id] = {
            "quote_id": q.quote_id, "quote_kind": q.quote_kind, "quote_status": q.status,
            "source_name": q.source_name,
            "source_id": q.source_id, "source_url": q.source_url, "source_locator": q.source_locator,
            "source_lineage": q.source_lineage,
            "quote_date": q.quote_date.isoformat(), "age_days": age, "currency": "IRR",
            "price_per_kg_irr": landed, "price_per_kg_toman": landed / 10.0,
            "supplier": q.supplier, "origin": q.origin, "region": q.region,
            "site_id": q.site_id,
            "variant_id": q.variant_id,
            "lot_id": q.lot_id, "requested_variant_id": requested_variant,
            "generic_variant_quote": generic, "market_min_irr_per_kg": q.market_min_irr_per_kg,
            "market_max_irr_per_kg": q.market_max_irr_per_kg,
            "unit_status": q.unit_status,
            "delivery_cost_included": q.delivery_cost_included,
            "valid_until": None if q.valid_until is None else q.valid_until.isoformat(),
            "observed_at": None if q.observed_at is None else q.observed_at.isoformat(),
            "notes": q.notes,
        }
        if generic:
            warnings.append(f"{ingredient_id}:GENERIC_VARIANT_MARKET_PRICE_USED")
        if q.quote_kind == "MARKET_REFERENCE":
            warnings.append(f"{ingredient_id}:INDICATIVE_MARKET_REFERENCE_NOT_SUPPLIER_OFFER")
    missing = sorted(set(requested_variants) - set(selected))
    if not requested_variants:
        missing = []
    return {
        "status": "PRICE_SNAPSHOT_READY" if not missing and not ambiguous_quotes else "PRICE_SNAPSHOT_INCOMPLETE",
        "as_of_date": as_of_date.isoformat(), "currency": "IRR", "unit": "per_kg",
        "site_id": site_id, "allow_global_quotes": allow_global_quotes,
        "max_age_days": max_age_days, "allow_stale": allow_stale,
        "selected_prices_irr_per_kg": selected, "provenance": provenance,
        "requested_variants": dict(requested_variants),
        "allow_generic_variant_quote": allow_generic_variant_quote,
        "missing_ingredient_ids": missing, "ambiguous_quotes": ambiguous_quotes,
        "stale_quotes": stale, "rejected_quotes": rejected, "warnings": sorted(set(warnings)),
        "policy": "Approved manual override > supplier offer > indicative market reference > historical invoice; exact variant required by default; generic variant use requires explicit opt-in; tied top-priority quotes require human selection.",
    }


def prepare_priced_ingredients(
    ingredients: Sequence[Ingredient],
    price_snapshot: Mapping,
    *,
    optional_ingredient_enabled: Mapping[str, bool] | None = None,
    required_ingredient_ids: Sequence[str] = (),
    unavailable_ingredient_ids: Sequence[str] = (),
    run_mode: str = "SCENARIO",
    site_id: str | None = None,
    allow_global_quotes: bool = False,
    max_price_age_days: int | None = None,
) -> dict:
    """Attach approved snapshot prices; never treats a missing price as zero."""
    if not isinstance(price_snapshot, Mapping):
        raise ValueError("price_snapshot must be a mapping")
    if run_mode not in {"SCENARIO", "OPERATIONAL"}:
        raise ValueError("run_mode must be SCENARIO or OPERATIONAL")
    if price_snapshot.get("currency") != "IRR" or price_snapshot.get("unit") != "per_kg":
        return {"status": "BLOCKED_PRICE_SNAPSHOT_UNIT_OR_CURRENCY", "ingredients": [],
                "missing_required_price_ids": [], "excluded_optional_ids": [],
                "warnings": ["PRICE_SNAPSHOT_NOT_IRR_PER_KG"], "cost_complete": False}
    if max_price_age_days is not None and (isinstance(max_price_age_days, bool) or not isinstance(max_price_age_days, int) or max_price_age_days < 0):
        raise ValueError("max_price_age_days must be a non-negative integer")
    if not isinstance(allow_global_quotes, bool):
        raise ValueError("allow_global_quotes must be boolean")
    if price_snapshot.get("site_id") != site_id:
        return {"status": "BLOCKED_PRICE_SNAPSHOT_SITE_MISMATCH", "ingredients": [],
                "missing_required_price_ids": [], "excluded_optional_ids": [],
                "warnings": ["PRICE_SNAPSHOT_SITE_MISMATCH"], "cost_complete": False,
                "message": "Price snapshot site_id must match the formulation site_id."}
    if price_snapshot.get("allow_global_quotes", False) != allow_global_quotes:
        return {"status": "BLOCKED_PRICE_SNAPSHOT_SITE_MISMATCH", "ingredients": [],
                "missing_required_price_ids": [], "excluded_optional_ids": [],
                "warnings": ["GLOBAL_QUOTE_POLICY_MISMATCH"], "cost_complete": False,
                "message": "Global quote opt-in must match the price snapshot policy."}
    prices = dict(price_snapshot.get("selected_prices_irr_per_kg", {}))
    provenance = price_snapshot.get("provenance", {})
    if not isinstance(provenance, Mapping):
        raise ValueError("price_snapshot provenance must be a mapping")
    if run_mode == "OPERATIONAL":
        if price_snapshot.get("status") != "PRICE_SNAPSHOT_READY":
            return {"status": "BLOCKED_PRICE_PROVENANCE_MISSING", "ingredients": [],
                    "missing_required_price_ids": [], "excluded_optional_ids": [],
                    "warnings": ["OPERATIONAL_PRICE_SNAPSHOT_NOT_READY"], "cost_complete": False}
        if price_snapshot.get("allow_stale") is True:
            return {"status": "BLOCKED_PRICE_PROVENANCE_INVALID", "ingredients": [],
                    "missing_required_price_ids": [], "excluded_optional_ids": [],
                    "warnings": ["STALE_QUOTES_NOT_ALLOWED_OPERATIONALLY"], "cost_complete": False}
        max_price_age_days = max_price_age_days if max_price_age_days is not None else price_snapshot.get("max_age_days")
        if isinstance(max_price_age_days, bool) or not isinstance(max_price_age_days, int) or max_price_age_days < 0:
            return {"status": "BLOCKED_PRICE_PROVENANCE_MISSING", "ingredients": [],
                    "missing_required_price_ids": [], "excluded_optional_ids": [],
                    "warnings": ["OPERATIONAL_MAX_PRICE_AGE_POLICY_MISSING"], "cost_complete": False}
    optional_ingredient_enabled = optional_ingredient_enabled or {}
    if not isinstance(optional_ingredient_enabled, Mapping):
        raise ValueError("optional_ingredient_enabled must be a mapping")
    if any(not isinstance(v, bool) for v in optional_ingredient_enabled.values()):
        raise ValueError("optional ingredient settings must be boolean")
    if isinstance(required_ingredient_ids, str) or isinstance(unavailable_ingredient_ids, str):
        raise ValueError("required/unavailable ingredient IDs must be sequences, not strings")
    required = set(required_ingredient_ids or ())
    unavailable = set(unavailable_ingredient_ids or ())
    known = {i.ingredient_id for i in ingredients}
    if (required | unavailable | set(optional_ingredient_enabled)) - known:
        raise ValueError("required, unavailable or optional ingredient settings contain unknown IDs")
    priced, excluded, missing_required, missing_optional, variant_mismatches = [], [], [], [], []
    warnings = list(price_snapshot.get("warnings", []))
    allow_generic = price_snapshot.get("allow_generic_variant_quote", False)
    if not isinstance(allow_generic, bool):
        raise ValueError("price_snapshot allow_generic_variant_quote must be boolean")
    for ing in ingredients:
        setting_present = ing.ingredient_id in optional_ingredient_enabled
        if setting_present:
            enabled = optional_ingredient_enabled[ing.ingredient_id]
        elif ing.ingredient_id in required or ing.min_inclusion > 0:
            enabled = True
        elif ing.ingredient_id in DEFAULT_OPTIONAL_ADDON_IDS or ing.ingredient_id in DEFAULT_PHASE_CONTROLLED_IDS:
            enabled = False
        else:
            enabled = True
        if not isinstance(enabled, bool):
            raise ValueError(f"{ing.ingredient_id}: optional setting must be boolean")
        is_required = ing.ingredient_id in required or ing.min_inclusion > 0
        if ing.ingredient_id in unavailable:
            if is_required or (setting_present and enabled):
                return {
                    "status": "BLOCKED_REQUIRED_INGREDIENT_UNAVAILABLE", "ingredients": [],
                    "missing_required_price_ids": [], "excluded_optional_ids": sorted(excluded),
                    "warnings": warnings + [f"{ing.ingredient_id}:MARKED_UNAVAILABLE"],
                    "cost_complete": False,
                    "message": f"Required or explicitly enabled ingredient {ing.ingredient_id} is unavailable.",
                }
            excluded.append(ing.ingredient_id)
            warnings.append(f"{ing.ingredient_id}:UNAVAILABLE_EXCLUDED_BEFORE_PRICE_CHECK")
            continue
        if not enabled:
            if ing.ingredient_id in required or ing.min_inclusion > 0:
                return {
                    "status": "BLOCKED_REQUIRED_INGREDIENT_DISABLED", "ingredients": [],
                    "missing_required_price_ids": [], "excluded_optional_ids": sorted(excluded),
                    "warnings": warnings,
                    "message": f"Required ingredient {ing.ingredient_id} cannot be disabled in this formulation profile.",
                    "cost_complete": False,
                }
            excluded.append(ing.ingredient_id)
            continue
        price = prices.get(ing.ingredient_id)
        if price is None:
            if is_required or (setting_present and enabled):
                missing_required.append(ing.ingredient_id)
            else:
                missing_optional.append(ing.ingredient_id)
            continue
        if isinstance(price, bool) or not isinstance(price, (int, float)) or not math.isfinite(price) or price <= 0:
            raise ValueError(f"{ing.ingredient_id}: snapshot price must be finite and >0")
        price_provenance = provenance.get(ing.ingredient_id)
        if run_mode == "OPERATIONAL":
            if not isinstance(price_provenance, Mapping):
                return {"status": "BLOCKED_PRICE_PROVENANCE_MISSING", "ingredients": [],
                        "missing_required_price_ids": sorted(missing_required),
                        "excluded_optional_ids": sorted(excluded), "warnings": warnings,
                        "cost_complete": False,
                        "message": f"{ing.ingredient_id}: operational cost requires an approved quote with provenance."}
            quote_kind = price_provenance.get("quote_kind")
            if quote_kind == "MARKET_REFERENCE":
                return {"status": "BLOCKED_MARKET_REFERENCE_FOR_OPERATIONAL_COST", "ingredients": [],
                        "missing_required_price_ids": sorted(missing_required),
                        "excluded_optional_ids": sorted(excluded), "warnings": warnings,
                        "cost_complete": False,
                        "message": f"{ing.ingredient_id}: public market reference is not an operational supplier price."}
            if quote_kind not in {"SUPPLIER_OFFER", "MANUAL_OVERRIDE", "INVOICE_HISTORY"}:
                return {"status": "BLOCKED_PRICE_PROVENANCE_INVALID", "ingredients": [],
                        "missing_required_price_ids": sorted(missing_required),
                        "excluded_optional_ids": sorted(excluded), "warnings": warnings,
                        "cost_complete": False,
                        "message": f"{ing.ingredient_id}: unsupported operational quote kind."}
            age_days = price_provenance.get("age_days")
            if isinstance(age_days, bool) or not isinstance(age_days, int) or age_days < 0 or age_days > max_price_age_days:
                return {"status": "BLOCKED_PRICE_PROVENANCE_INVALID", "ingredients": [],
                        "missing_required_price_ids": sorted(missing_required),
                        "excluded_optional_ids": sorted(excluded), "warnings": warnings,
                        "cost_complete": False,
                        "message": f"{ing.ingredient_id}: quote is stale or lacks age provenance."}
            valid_until = price_provenance.get("valid_until")
            as_of = price_snapshot.get("as_of_date")
            if valid_until is not None and as_of is not None and as_of > valid_until:
                return {"status": "BLOCKED_PRICE_PROVENANCE_INVALID", "ingredients": [],
                        "missing_required_price_ids": sorted(missing_required),
                        "excluded_optional_ids": sorted(excluded), "warnings": warnings,
                        "cost_complete": False,
                        "message": f"{ing.ingredient_id}: quote expired before the snapshot date."}
            if price_provenance.get("quote_status") != "APPROVED" or price_provenance.get("unit_status") not in {"EXPLICIT", "USER_CONFIRMED"}:
                return {"status": "BLOCKED_PRICE_PROVENANCE_INVALID", "ingredients": [],
                        "missing_required_price_ids": sorted(missing_required),
                        "excluded_optional_ids": sorted(excluded), "warnings": warnings,
                        "cost_complete": False,
                        "message": f"{ing.ingredient_id}: operational quote must be approved and have confirmed units."}
            quote_site = price_provenance.get("site_id")
            if quote_site != site_id:
                global_ok = quote_site is None and site_id is not None and allow_global_quotes
                if not global_ok:
                    return {"status": "BLOCKED_PRICE_SNAPSHOT_SITE_MISMATCH", "ingredients": [],
                            "missing_required_price_ids": sorted(missing_required),
                            "excluded_optional_ids": sorted(excluded), "warnings": warnings,
                            "cost_complete": False,
                            "message": f"{ing.ingredient_id}: quote site does not match the selected site."}
            if quote_kind == "INVOICE_HISTORY" and (not ing.lot_id or price_provenance.get("lot_id") != ing.lot_id):
                return {"status": "BLOCKED_PRICE_PROVENANCE_INVALID", "ingredients": [],
                        "missing_required_price_ids": sorted(missing_required),
                        "excluded_optional_ids": sorted(excluded), "warnings": warnings,
                        "cost_complete": False,
                        "message": f"{ing.ingredient_id}: historical invoice must match the exact ingredient lot."}
            if ing.lot_id and quote_kind == "MANUAL_OVERRIDE" and price_provenance.get("lot_id") != ing.lot_id:
                return {"status": "BLOCKED_PRICE_PROVENANCE_INVALID", "ingredients": [],
                        "missing_required_price_ids": sorted(missing_required),
                        "excluded_optional_ids": sorted(excluded), "warnings": warnings,
                        "cost_complete": False,
                        "message": f"{ing.ingredient_id}: operational manual price must match the exact ingredient lot."}
        actual_variant = price_provenance.get("variant_id") if isinstance(price_provenance, Mapping) else None
        if ing.variant_id is not None and actual_variant != ing.variant_id:
            generic_ok = (actual_variant is None and allow_generic and isinstance(price_provenance, Mapping)
                          and price_provenance.get("generic_variant_quote") is True)
            if not generic_ok:
                if is_required or (setting_present and enabled):
                    variant_mismatches.append(ing.ingredient_id)
                else:
                    missing_optional.append(ing.ingredient_id)
                    warnings.append(f"{ing.ingredient_id}:OPTIONAL_VARIANT_PRICE_MISMATCH_EXCLUDED")
                continue
            warnings.append(f"{ing.ingredient_id}:GENERIC_VARIANT_PRICE_EXPLICITLY_ALLOWED")
        elif ing.variant_id is None and actual_variant is not None:
            if is_required or (setting_present and enabled):
                variant_mismatches.append(ing.ingredient_id)
            else:
                missing_optional.append(ing.ingredient_id)
                warnings.append(f"{ing.ingredient_id}:OPTIONAL_VARIANT_PRICE_MISMATCH_EXCLUDED")
            continue
        priced.append(replace(ing, cost_per_kg=float(price), cost_currency="IRR"))
    if variant_mismatches:
        return {
            "status": "BLOCKED_PRICE_VARIANT_MISMATCH", "ingredients": [],
            "variant_mismatch_ingredient_ids": sorted(variant_mismatches),
            "missing_required_price_ids": sorted(missing_required),
            "excluded_optional_ids": sorted(excluded), "warnings": warnings,
            "cost_complete": False,
            "message": "Selected quote variant does not match the exact ingredient variant.",
        }
    if missing_optional:
        warnings.append("UNPRICED_OR_VARIANT_MISMATCH_OPTIONAL_INGREDIENTS_EXCLUDED:" + ",".join(sorted(missing_optional)))
    if missing_required:
        return {
            "status": "BLOCKED_MISSING_REQUIRED_PRICES", "ingredients": [],
            "missing_required_price_ids": sorted(missing_required),
            "excluded_optional_ids": sorted(excluded), "warnings": warnings,
            "cost_complete": False,
            "message": "A required or explicitly enabled ingredient has no approved price. No zero price was imputed.",
        }
    if not priced:
        return {"status": "BLOCKED_NO_PRICED_INGREDIENTS", "ingredients": [],
                "missing_required_price_ids": [], "excluded_optional_ids": sorted(excluded),
                "warnings": warnings, "cost_complete": False}
    return {
        "status": "PRICED_CANDIDATES_READY", "ingredients": priced,
        "missing_required_price_ids": [], "unpriced_optional_excluded_ids": sorted(missing_optional),
        "excluded_optional_ids": sorted(excluded), "warnings": warnings,
        "cost_complete": True,
        "currency": "IRR", "unit": "per_kg",
    }
