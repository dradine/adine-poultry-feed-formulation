"""Deterministic multi-formula stock, supplier capacity and purchase accounting."""
from __future__ import annotations

from datetime import date
import math


def plan_procurement(
    formulas: dict[str, dict[str, float]],
    batch_kg: dict[str, float],
    batches: dict[str, int],
    stock_kg: dict[str, float],
    purchase_min_kg: dict[str, float] | None = None,
    *,
    max_purchase_kg: dict[str, float] | None = None,
    pack_size_kg: dict[str, float] | None = None,
    prices_per_kg: dict[str, float] | None = None,
    price_currency: str | None = None,
) -> dict:
    if not formulas:
        raise ValueError("at least one formula is required")
    if set(formulas) != set(batch_kg) or set(formulas) != set(batches):
        raise ValueError("formula, batch_kg and batches must have identical formula keys")
    ingredients = set(stock_kg)
    for formula_id, inclusion in formulas.items():
        if not formula_id or not inclusion:
            raise ValueError("formula IDs and inclusion maps must be non-empty")
        if any(
            not isinstance(i, str) or not i
            or isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0
            for i, v in inclusion.items()
        ):
            raise ValueError(f"{formula_id}: invalid inclusion")
        if abs(sum(inclusion.values()) - 1.0) > 1e-8:
            raise ValueError(f"{formula_id} mass fraction must equal 1")
        ingredients.update(inclusion)
        bkg = batch_kg[formula_id]
        count = batches[formula_id]
        if isinstance(bkg, bool) or not isinstance(bkg, (int, float)) or not math.isfinite(bkg) or bkg <= 0:
            raise ValueError(f"{formula_id}: batch_kg must be finite and >0")
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError(f"{formula_id}: batch count must be a non-negative integer")

    required = {i: 0.0 for i in ingredients}
    for formula_id, inclusion in formulas.items():
        for ingredient, fraction in inclusion.items():
            required[ingredient] += fraction * batch_kg[formula_id] * batches[formula_id]

    purchase_min_kg = purchase_min_kg or {}
    max_purchase_kg = max_purchase_kg or {}
    pack_size_kg = pack_size_kg or {}
    prices_per_kg = prices_per_kg or {}
    for label, mapping in (("purchase_min_kg", purchase_min_kg), ("max_purchase_kg", max_purchase_kg),
                           ("pack_size_kg", pack_size_kg), ("prices_per_kg", prices_per_kg)):
        if not isinstance(mapping, dict) or set(mapping) - ingredients:
            raise ValueError(f"{label} must be a mapping containing only known ingredient IDs")

    if prices_per_kg and (not price_currency or not isinstance(price_currency, str)):
        raise ValueError("price_currency is required when prices_per_kg is supplied")
    rows = {}
    total_purchase_cost = 0.0
    cost_complete = bool(prices_per_kg)
    all_purchase_feasible = True
    for ingredient, req in required.items():
        stock = stock_kg.get(ingredient, 0.0)
        minimum = purchase_min_kg.get(ingredient, 0.0)
        cap = max_purchase_kg.get(ingredient)
        pack = pack_size_kg.get(ingredient)
        price = prices_per_kg.get(ingredient)
        for name, value in (("stock", stock), ("minimum", minimum), ("max_purchase", cap),
                            ("pack_size", pack), ("price", price)):
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
                raise ValueError(f"{ingredient}: invalid {name}")
        if pack is not None and pack <= 0:
            raise ValueError(f"{ingredient}: pack_size must be >0")
        shortage = max(0.0, req - stock)
        purchase = 0.0
        feasible = True
        if shortage > 0:
            purchase = max(shortage, float(minimum))
            if pack:
                purchase = math.ceil((purchase - 1e-12) / float(pack)) * float(pack)
            if cap is not None and purchase > float(cap) + 1e-9:
                feasible = False
                all_purchase_feasible = False
                purchase = 0.0
        uncovered = max(0.0, shortage - purchase)
        surplus = stock + purchase - req
        purchase_cost = None if price is None or purchase == 0 else purchase * float(price)
        if shortage > 0 and price is None:
            cost_complete = False
        if purchase_cost is not None:
            total_purchase_cost += purchase_cost
        rows[ingredient] = {
            "required_kg": req, "stock_kg": stock, "shortage_kg": shortage,
            "minimum_order_kg": float(minimum), "max_purchase_kg": cap,
            "pack_size_kg": pack, "suggested_purchase_kg": purchase,
            "uncovered_shortage_kg": uncovered,
            "post_purchase_surplus_kg": surplus,
            "purchase_feasible": feasible,
            "price_per_kg": price,
            "purchase_cost": purchase_cost,
            "price_currency": price_currency if price is not None else None,
        }
    shortages_exist = any(x["shortage_kg"] > 1e-9 for x in rows.values())
    status = "PROCUREMENT_INFEASIBLE" if shortages_exist and not all_purchase_feasible else (
        "PURCHASES_REQUIRED" if shortages_exist else "STOCK_SUFFICIENT")
    return {
        "ingredients": rows,
        "status": status,
        "total_required_kg": sum(required.values()),
        "total_purchase_cost": total_purchase_cost if cost_complete else None,
        "price_currency": price_currency if cost_complete else None,
        "purchase_cost_status": "COMPLETE" if cost_complete else "INCOMPLETE",
        "all_purchase_feasible": all_purchase_feasible,
    }


def plan_procurement_from_availability(
    formulas: dict[str, dict[str, float]],
    batch_kg: dict[str, float],
    batches: dict[str, int],
    availability: dict,
    *,
    ingredient_variant_ids: dict[str, str] | None = None,
    allow_generic_variant_availability: bool = False,
    price_snapshot: dict | None = None,
    as_of_date: date | None = None,
    max_availability_age_days: int = 7,
    run_mode: str = "SCENARIO",
    site_id: str | None = None,
    allow_global_availability: bool = False,
    allow_global_quotes: bool = False,
) -> dict:
    """Bridge a selected formulation to exact-variant availability and reviewed prices.

    Public price references do not establish inventory. In OPERATIONAL mode, supplier
    offer/availability identity must be linked to the exact selected quote.
    """
    if run_mode not in {"SCENARIO", "OPERATIONAL"}:
        raise ValueError("run_mode must be SCENARIO or OPERATIONAL")
    if not isinstance(availability, dict):
        raise ValueError("availability must be a mapping")
    if not isinstance(allow_generic_variant_availability, bool) or not isinstance(allow_global_availability, bool) or not isinstance(allow_global_quotes, bool):
        raise ValueError("generic variant/global availability/global quote flags must be boolean")
    if site_id is not None and (not isinstance(site_id, str) or not site_id.strip()):
        raise ValueError("site_id must be a non-empty string when supplied")
    if isinstance(max_availability_age_days, bool) or not isinstance(max_availability_age_days, int) or max_availability_age_days < 0:
        raise ValueError("max_availability_age_days must be a non-negative integer")
    as_of_date = as_of_date or date.today()
    if not isinstance(as_of_date, date):
        raise ValueError("as_of_date must be a date")
    required_ids = set()
    for formula in formulas.values():
        required_ids.update(formula)
    ingredient_variant_ids = ingredient_variant_ids or {}
    if set(ingredient_variant_ids) - required_ids:
        raise ValueError("ingredient_variant_ids contains IDs not present in the procurement formulas")
    if any(not isinstance(v, str) or not v for v in ingredient_variant_ids.values()):
        raise ValueError("ingredient_variant_ids values must be non-empty variant IDs")

    stock, minimum, maximum, pack, warnings = {}, {}, {}, {}, []
    suppliers = {}
    for ingredient_id in sorted(required_ids):
        record = availability.get(ingredient_id)
        if record is None:
            if run_mode == "OPERATIONAL":
                raise ValueError(f"{ingredient_id}: OPERATIONAL procurement requires confirmed availability")
            stock[ingredient_id] = 0.0
            warnings.append(f"{ingredient_id}:AVAILABILITY_UNKNOWN")
            continue
        if hasattr(record, "validate"):
            record.validate()
        get = (lambda key, default=None: getattr(record, key, default)) if not isinstance(record, dict) else record.get
        record_id = get("ingredient_id", ingredient_id)
        if record_id != ingredient_id:
            raise ValueError(f"{ingredient_id}: availability record identity mismatch")
        record_site = get("site_id")
        if record_site != site_id:
            global_ok = record_site is None and site_id is not None and allow_global_availability
            if not global_ok and not (record_site is None and site_id is None):
                if run_mode == "OPERATIONAL":
                    raise ValueError(f"{ingredient_id}: availability site does not match selected feed mill")
                warnings.append(f"{ingredient_id}:AVAILABILITY_SITE_MISMATCH")
                stock[ingredient_id] = 0.0
                maximum[ingredient_id] = 0.0
                continue
            if global_ok:
                warnings.append(f"{ingredient_id}:GLOBAL_AVAILABILITY_EXPLICITLY_ALLOWED")
        expected_variant = ingredient_variant_ids.get(ingredient_id)
        record_variant = get("variant_id")
        if expected_variant is not None and record_variant != expected_variant:
            generic_ok = record_variant is None and allow_generic_variant_availability
            if not generic_ok:
                if run_mode == "OPERATIONAL":
                    raise ValueError(f"{ingredient_id}: availability does not match exact variant")
                stock[ingredient_id] = 0.0
                maximum[ingredient_id] = 0.0
                warnings.append(f"{ingredient_id}:AVAILABILITY_VARIANT_MISMATCH")
                continue
            warnings.append(f"{ingredient_id}:GENERIC_VARIANT_AVAILABILITY_EXPLICITLY_ALLOWED")
        checked = get("checked_date")
        if checked is None:
            if run_mode == "OPERATIONAL":
                raise ValueError(f"{ingredient_id}: availability checked_date is required")
            warnings.append(f"{ingredient_id}:AVAILABILITY_DATE_MISSING")
        else:
            if isinstance(checked, str):
                try:
                    checked_date = date.fromisoformat(checked)
                except ValueError as exc:
                    raise ValueError(f"{ingredient_id}: availability checked_date must be an ISO date") from exc
            elif type(checked) is date:
                checked_date = checked
            else:
                raise ValueError(f"{ingredient_id}: availability checked_date must be a date or ISO date string")
            if checked_date > as_of_date:
                raise ValueError(f"{ingredient_id}: availability checked_date is after as_of_date")
            if (as_of_date - checked_date).days > max_availability_age_days:
                if run_mode == "OPERATIONAL":
                    raise ValueError(f"{ingredient_id}: availability snapshot is stale")
                warnings.append(f"{ingredient_id}:AVAILABILITY_STALE")
        status = get("status", get("availability_status", "UNKNOWN"))
        stock_value = get("stock_kg", 0.0) or 0.0
        max_value = get("max_purchase_kg")
        if status == "UNAVAILABLE":
            stock_value, max_value = 0.0, 0.0
        elif status == "AVAILABLE_FOR_PURCHASE":
            stock_value = 0.0
        elif status == "UNKNOWN":
            if run_mode == "OPERATIONAL":
                raise ValueError(f"{ingredient_id}: availability is UNKNOWN")
            warnings.append(f"{ingredient_id}:AVAILABILITY_UNKNOWN")
            stock_value = 0.0
        elif status not in {"IN_STOCK", "LIMITED"}:
            raise ValueError(f"{ingredient_id}: unsupported availability status {status}")
        stock[ingredient_id] = float(stock_value)
        minimum[ingredient_id] = float(get("minimum_order_kg", 0.0) or 0.0)
        if max_value is not None:
            maximum[ingredient_id] = float(max_value)
        pack_value = get("pack_size_kg")
        if pack_value is not None:
            pack[ingredient_id] = float(pack_value)
        suppliers[ingredient_id] = get("supplier") or get("source")
        if run_mode == "OPERATIONAL" and not (get("stock_source_locator") or get("source")):
            raise ValueError(f"{ingredient_id}: OPERATIONAL availability source locator is required")

    prices, currency = {}, None
    if price_snapshot is not None:
        if price_snapshot.get("currency") != "IRR" or price_snapshot.get("unit") != "per_kg":
            raise ValueError("procurement price snapshot must be normalized to IRR/kg")
        if price_snapshot.get("site_id") != site_id:
            raise ValueError("procurement price snapshot site_id does not match selected feed mill")
        if price_snapshot.get("allow_global_quotes", False) != allow_global_quotes:
            raise ValueError("global quote policy must match price snapshot")
        currency = "IRR"
        prices = dict(price_snapshot.get("selected_prices_irr_per_kg", {}))
        provenance = price_snapshot.get("provenance", {})
        for ingredient_id in required_ids:
            record = availability.get(ingredient_id)
            get = (lambda key, default=None: getattr(record, key, default)) if record is not None and not isinstance(record, dict) else ((record or {}).get if isinstance(record, dict) else (lambda key, default=None: default))
            offer_quote_id = get("supplier_offer_quote_id")
            if offer_quote_id is not None:
                selected_quote_id = provenance.get(ingredient_id, {}).get("quote_id")
                if selected_quote_id != offer_quote_id:
                    if run_mode == "OPERATIONAL":
                        raise ValueError(f"{ingredient_id}: supplier offer price quote mismatch")
                    warnings.append(f"{ingredient_id}:SUPPLIER_OFFER_PRICE_QUOTE_MISMATCH")
        if run_mode == "OPERATIONAL":
            for ingredient_id in required_ids:
                p = provenance.get(ingredient_id, {})
                kind = p.get("quote_kind")
                if kind == "MARKET_REFERENCE":
                    raise ValueError(f"{ingredient_id}: public market reference is not an operational price")
                if kind not in {"SUPPLIER_OFFER", "MANUAL_OVERRIDE", "INVOICE_HISTORY"}:
                    raise ValueError(f"{ingredient_id}: operational procurement requires an approved supplier/invoice/manual quote")
                if p.get("quote_status") != "APPROVED" or p.get("unit_status") not in {"EXPLICIT", "USER_CONFIRMED"}:
                    raise ValueError(f"{ingredient_id}: operational quote must be approved and unit-confirmed")
                quote_site = p.get("site_id")
                global_ok = quote_site is None and site_id is not None and allow_global_quotes
                if quote_site != site_id and not global_ok:
                    raise ValueError(f"{ingredient_id}: operational price quote site mismatch")
                record = availability.get(ingredient_id)
                get = (lambda key, default=None: getattr(record, key, default)) if record is not None and not isinstance(record, dict) else ((record or {}).get if isinstance(record, dict) else (lambda key, default=None: default))
                lot_id = get("lot_id")
                if kind == "INVOICE_HISTORY" and (not lot_id or p.get("lot_id") != lot_id):
                    raise ValueError(f"{ingredient_id}: invoice history must match the exact stock lot")
                if kind == "MANUAL_OVERRIDE" and lot_id is not None and p.get("lot_id") != lot_id:
                    raise ValueError(f"{ingredient_id}: manual price must match the exact stock lot")
                if ingredient_id not in prices:
                    raise ValueError(f"{ingredient_id}: OPERATIONAL procurement price is missing")
    elif run_mode == "OPERATIONAL":
        raise ValueError("OPERATIONAL procurement requires an approved price snapshot")

    plan = plan_procurement(
        formulas, batch_kg, batches, stock,
        purchase_min_kg=minimum, max_purchase_kg=maximum,
        pack_size_kg=pack, prices_per_kg=prices, price_currency=currency,
    )
    if run_mode == "OPERATIONAL":
        for ingredient_id, item in plan["ingredients"].items():
            if item["shortage_kg"] > 1e-9 and ingredient_id not in maximum:
                raise ValueError(f"{ingredient_id}: operational shortage requires a confirmed supplier max_purchase_kg/capacity")
    plan["availability_warnings"] = sorted(set(warnings))
    plan["supplier_by_ingredient"] = suppliers
    plan["price_snapshot_as_of"] = None if price_snapshot is None else price_snapshot.get("as_of_date")
    plan["run_mode"] = run_mode
    plan["site_id"] = site_id
    plan["production_eligible"] = False
    return plan
