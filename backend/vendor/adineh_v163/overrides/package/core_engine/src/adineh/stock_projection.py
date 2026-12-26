"""Site- and variant-aware raw-material stock projection and reorder recommendations."""
from __future__ import annotations

from typing import Mapping, Sequence
from datetime import date
import math


def _num(value, label: str, *, minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < minimum:
        raise ValueError(f"{label} must be finite and >= {minimum}")
    return float(value)


def project_raw_material_stock(
    formula_inclusions: Mapping[str, Mapping[str, float]],
    daily_feed_production_kg: Mapping[str, float],
    stock_records: Mapping[str, Mapping],
    *,
    horizon_days: int,
    target_cover_days: int | None = None,
    expected_site_id: str | None = None,
    expected_variant_ids: Mapping[str, str] | None = None,
    as_of_date: date | None = None,
    max_stock_age_days: int = 7,
    run_mode: str = "SCENARIO",
    expected_tenant_id: str | None = None,
) -> dict:
    if not isinstance(formula_inclusions, Mapping) or not formula_inclusions:
        raise ValueError("formula_inclusions must be a non-empty mapping")
    if not isinstance(daily_feed_production_kg, Mapping) or set(daily_feed_production_kg) != set(formula_inclusions):
        raise ValueError("daily production must specify every formula exactly once")
    if isinstance(horizon_days, bool) or not isinstance(horizon_days, int) or horizon_days < 1:
        raise ValueError("horizon_days must be a positive integer")
    if target_cover_days is None:
        target_cover_days = horizon_days
    if isinstance(target_cover_days, bool) or not isinstance(target_cover_days, int) or target_cover_days < 1:
        raise ValueError("target_cover_days must be a positive integer")
    if not isinstance(stock_records, Mapping):
        raise ValueError("stock_records must be a mapping")
    if run_mode not in {"SCENARIO", "OPERATIONAL"}:
        raise ValueError("run_mode must be SCENARIO or OPERATIONAL")
    expected_variant_ids = expected_variant_ids or {}
    if not isinstance(expected_variant_ids, Mapping):
        raise ValueError("expected_variant_ids must be a mapping")
    if isinstance(max_stock_age_days, bool) or not isinstance(max_stock_age_days, int) or max_stock_age_days < 0:
        raise ValueError("max_stock_age_days must be a non-negative integer")
    as_of_date = as_of_date or date.today()
    if type(as_of_date) is not date:
        raise ValueError("as_of_date must be a date")
    if run_mode == "OPERATIONAL":
        if not isinstance(expected_tenant_id, str) or not expected_tenant_id.strip():
            raise ValueError("OPERATIONAL stock projection requires expected_tenant_id")
        if not isinstance(expected_site_id, str) or not expected_site_id.strip():
            raise ValueError("OPERATIONAL stock projection requires expected_site_id")
        if not isinstance(expected_variant_ids, Mapping):
            raise ValueError("OPERATIONAL stock projection requires exact expected_variant_ids")

    daily_consumption = {}
    for formula_id, ingredients in formula_inclusions.items():
        if not isinstance(ingredients, Mapping) or not ingredients:
            raise ValueError(f"{formula_id}: ingredient inclusions must be a non-empty mapping")
        production = _num(daily_feed_production_kg[formula_id], f"{formula_id}/daily_production", minimum=0)
        total = 0.0
        for ingredient_id, fraction in ingredients.items():
            fraction = _num(fraction, f"{formula_id}/{ingredient_id}/inclusion", minimum=0)
            if fraction > 1:
                raise ValueError(f"{formula_id}/{ingredient_id}: inclusion fraction must be <=1")
            total += fraction
            daily_consumption[ingredient_id] = daily_consumption.get(ingredient_id, 0.0) + fraction * production
        if not math.isclose(total, 1.0, rel_tol=0, abs_tol=1e-6):
            raise ValueError(f"{formula_id}: formula mass balance must equal 1.0")

    if set(expected_variant_ids) - set(daily_consumption):
        raise ValueError("expected_variant_ids contains ingredients not used in the production plan")
    if run_mode == "OPERATIONAL" and set(expected_variant_ids) != set(daily_consumption):
        raise ValueError("OPERATIONAL stock projection requires a variant identity for every used ingredient")

    output = {}
    for ingredient_id, daily_use in sorted(daily_consumption.items()):
        record = stock_records.get(ingredient_id)
        if record is None:
            output[ingredient_id] = {
                "status": "MISSING_STOCK_RECORD",
                "daily_consumption_kg": daily_use,
                "days_of_cover": None,
                "projected_stockout_day": None,
                "purchase_recommendation_kg": None,
            }
            continue
        if not isinstance(record, Mapping):
            raise ValueError(f"{ingredient_id}: stock record must be a mapping")
        if run_mode == "OPERATIONAL" and record.get("tenant_id") != expected_tenant_id:
            output[ingredient_id] = {
                "status": "TENANT_MISMATCH",
                "daily_consumption_kg": daily_use,
                "expected_tenant_id": expected_tenant_id,
                "days_of_cover": None,
                "projected_stockout_day": None,
                "purchase_recommendation_kg": None,
            }
            continue
        if run_mode == "OPERATIONAL":
            snapshot_hash = record.get("snapshot_hash")
            snapshot_version = record.get("snapshot_version")
            if (
                record.get("snapshot_verified") is not True
                or not isinstance(snapshot_hash, str)
                or len(snapshot_hash) != 64
                or any(ch not in "0123456789abcdefABCDEF" for ch in snapshot_hash)
                or isinstance(snapshot_version, bool)
                or not isinstance(snapshot_version, int)
                or snapshot_version < 1
            ):
                output[ingredient_id] = {
                    "status": "UNVERIFIED_STOCK_SNAPSHOT",
                    "daily_consumption_kg": daily_use,
                    "days_of_cover": None,
                    "projected_stockout_day": None,
                    "purchase_recommendation_kg": None,
                }
                continue
        record_site = record.get("site_id")
        if expected_site_id is not None and record_site != expected_site_id:
            output[ingredient_id] = {
                "status": "SITE_MISMATCH",
                "daily_consumption_kg": daily_use,
                "record_site_id": record_site,
                "expected_site_id": expected_site_id,
                "days_of_cover": None,
                "projected_stockout_day": None,
                "purchase_recommendation_kg": None,
            }
            continue
        expected_variant = expected_variant_ids.get(ingredient_id)
        actual_variant = record.get("variant_id")
        if expected_variant is not None and actual_variant != expected_variant:
            output[ingredient_id] = {
                "status": "VARIANT_MISMATCH",
                "daily_consumption_kg": daily_use,
                "record_variant_id": actual_variant,
                "expected_variant_id": expected_variant,
                "days_of_cover": None,
                "projected_stockout_day": None,
                "purchase_recommendation_kg": None,
            }
            continue

        checked_date_text = record.get("checked_date")
        try:
            checked_date = date.fromisoformat(checked_date_text) if isinstance(checked_date_text, str) else None
        except ValueError as exc:
            raise ValueError(f"{ingredient_id}: checked_date must be ISO YYYY-MM-DD") from exc
        if checked_date is None:
            output[ingredient_id] = {
                "status": "STOCK_CHECK_DATE_MISSING",
                "daily_consumption_kg": daily_use,
                "days_of_cover": None,
                "projected_stockout_day": None,
                "purchase_recommendation_kg": None,
            }
            continue
        if checked_date > as_of_date:
            raise ValueError(f"{ingredient_id}: checked_date is after as_of_date")
        stock_age_days = (as_of_date - checked_date).days
        if stock_age_days > max_stock_age_days:
            output[ingredient_id] = {
                "status": "STOCK_CHECK_STALE",
                "daily_consumption_kg": daily_use,
                "checked_date": checked_date.isoformat(),
                "stock_age_days": stock_age_days,
                "max_stock_age_days": max_stock_age_days,
                "days_of_cover": None,
                "projected_stockout_day": None,
                "purchase_recommendation_kg": None,
            }
            continue
        availability_status = record.get("availability_status", "UNKNOWN")
        if availability_status not in {"IN_STOCK", "OUT_OF_STOCK", "AVAILABLE_FOR_PURCHASE", "LIMITED", "UNKNOWN", "UNAVAILABLE"}:
            raise ValueError(f"{ingredient_id}: unsupported availability_status")
        stock = _num(record.get("stock_kg", 0), f"{ingredient_id}/stock_kg")
        fefo_lot_order = []
        if run_mode == "OPERATIONAL":
            lot_balances = record.get("lot_balances")
            if isinstance(lot_balances, (str, bytes)) or not isinstance(lot_balances, Sequence):
                output[ingredient_id] = {
                    "status": "FEFO_LOT_SNAPSHOT_MISSING",
                    "daily_consumption_kg": daily_use,
                    "days_of_cover": None,
                    "projected_stockout_day": None,
                    "purchase_recommendation_kg": None,
                }
                continue
            lot_rows = []
            lot_ids = set()
            invalid_lots = False
            for lot in lot_balances:
                if not isinstance(lot, Mapping):
                    invalid_lots = True
                    break
                lot_id = lot.get("lot_id")
                lot_variant = lot.get("variant_id")
                if (
                    not isinstance(lot_id, str) or not lot_id.strip() or lot_id in lot_ids
                    or lot_variant != expected_variant_ids[ingredient_id]
                    or lot.get("status") != "verified"
                ):
                    invalid_lots = True
                    break
                lot_ids.add(lot_id)
                qty = _num(lot.get("quantity_kg"), f"{ingredient_id}/{lot_id}/quantity_kg")
                try:
                    expires_on = date.fromisoformat(lot.get("expires_on", ""))
                    received_on = date.fromisoformat(lot.get("received_on", ""))
                except (TypeError, ValueError):
                    invalid_lots = True
                    break
                if expires_on < as_of_date:
                    invalid_lots = True
                    break
                if received_on > as_of_date or expires_on < received_on:
                    invalid_lots = True
                    break
                lot_rows.append({
                    "lot_id": lot_id, "quantity_kg": qty,
                    "expires_on": expires_on, "received_on": received_on,
                })
            lot_total = sum(item["quantity_kg"] for item in lot_rows)
            if invalid_lots or not math.isclose(lot_total, stock, rel_tol=0.0, abs_tol=1e-6):
                output[ingredient_id] = {
                    "status": "FEFO_LOT_SNAPSHOT_INVALID",
                    "daily_consumption_kg": daily_use,
                    "reported_stock_kg": stock,
                    "lot_balance_total_kg": lot_total,
                    "days_of_cover": None,
                    "projected_stockout_day": None,
                    "purchase_recommendation_kg": None,
                }
                continue
            lot_rows.sort(key=lambda item: (item["expires_on"], item["received_on"], item["lot_id"]))
            fefo_lot_order = [
                {"lot_id": item["lot_id"], "quantity_kg": item["quantity_kg"],
                 "expires_on": item["expires_on"].isoformat()}
                for item in lot_rows
            ]
        if availability_status in {"UNKNOWN", "UNAVAILABLE", "AVAILABLE_FOR_PURCHASE"} and stock > 0:
            raise ValueError(f"{ingredient_id}: positive physical stock conflicts with availability_status={availability_status}")
        if availability_status == "OUT_OF_STOCK" and stock > 1e-9:
            raise ValueError(f"{ingredient_id}: OUT_OF_STOCK requires zero verified available stock")
        if availability_status in {"UNKNOWN", "UNAVAILABLE"}:
            output[ingredient_id] = {
                "status": "STOCK_STATUS_UNKNOWN" if availability_status == "UNKNOWN" else "UNAVAILABLE",
                "daily_consumption_kg": daily_use,
                "availability_status": availability_status,
                "days_of_cover": None,
                "projected_stockout_day": None,
                "purchase_recommendation_kg": None,
            }
            continue
        lead_days = record.get("lead_time_days", 0)
        safety_days = record.get("safety_stock_days", 0)
        if isinstance(lead_days, bool) or not isinstance(lead_days, int) or lead_days < 0:
            raise ValueError(f"{ingredient_id}: lead_time_days must be a non-negative integer")
        if isinstance(safety_days, bool) or not isinstance(safety_days, int) or safety_days < 0:
            raise ValueError(f"{ingredient_id}: safety_stock_days must be a non-negative integer")
        minimum_order = _num(record.get("minimum_order_kg", 0), f"{ingredient_id}/minimum_order_kg")
        pack_size = _num(record.get("pack_size_kg", 0), f"{ingredient_id}/pack_size_kg")
        max_purchase = record.get("supplier_max_purchase_kg")
        if max_purchase is not None:
            max_purchase = _num(max_purchase, f"{ingredient_id}/supplier_max_purchase_kg")
        deliveries = record.get("inbound_deliveries", ())
        if isinstance(deliveries, (str, bytes)) or not isinstance(deliveries, Sequence):
            raise ValueError(f"{ingredient_id}: inbound_deliveries must be a sequence")
        normalized_deliveries = []
        for delivery in deliveries:
            if not isinstance(delivery, Mapping):
                raise ValueError(f"{ingredient_id}: delivery must be a mapping")
            qty = _num(delivery.get("quantity_kg"), f"{ingredient_id}/delivery/quantity_kg", minimum=1e-12)
            arrival = delivery.get("arrival_day")
            if isinstance(arrival, bool) or not isinstance(arrival, int) or arrival < 1:
                raise ValueError(f"{ingredient_id}: delivery arrival_day must be >=1")
            normalized_deliveries.append({"quantity_kg": qty, "arrival_day": arrival})

        daily_stock = stock
        stockout_day = None
        shortage_total = 0.0
        min_projected_stock = daily_stock
        for day in range(1, horizon_days + 1):
            daily_stock += sum(d["quantity_kg"] for d in normalized_deliveries if d["arrival_day"] == day)
            daily_stock -= daily_use
            min_projected_stock = min(min_projected_stock, daily_stock)
            if daily_stock < -1e-9:
                shortage_total += -daily_stock
                if stockout_day is None:
                    stockout_day = day
                daily_stock = 0.0

        days_cover = None if daily_use <= 0 else stock / daily_use
        inbound_before_reorder = sum(d["quantity_kg"] for d in normalized_deliveries if d["arrival_day"] <= lead_days)
        target_qty = daily_use * (lead_days + safety_days + target_cover_days)
        raw_order = max(0.0, target_qty - stock - inbound_before_reorder)
        recommended = raw_order
        if recommended > 0 and minimum_order > 0:
            recommended = max(recommended, minimum_order)
        if recommended > 0 and pack_size > 0:
            recommended = math.ceil(recommended / pack_size - 1e-12) * pack_size
        cap_shortfall = 0.0
        if max_purchase is not None and recommended > max_purchase:
            cap_shortfall = recommended - max_purchase
            recommended = max_purchase
            if pack_size > 0:
                recommended = math.floor(recommended / pack_size + 1e-12) * pack_size
        if max_purchase is not None and recommended < min(minimum_order, max_purchase) and raw_order > 0:
            cap_shortfall = max(cap_shortfall, minimum_order - recommended)

        status = "PROJECTED_STOCKOUT" if stockout_day is not None else "STOCK_COVERS_HORIZON"
        if cap_shortfall > 1e-9:
            status = "SUPPLIER_CAP_SHORTFALL"
        output[ingredient_id] = {
            "status": status,
            "availability_status": availability_status,
            "checked_date": checked_date.isoformat(),
            "stock_age_days": stock_age_days,
            "daily_consumption_kg": daily_use,
            "current_stock_kg": stock,
            "days_of_cover_current_stock": days_cover,
            "projected_stockout_day": stockout_day,
            "projected_shortage_kg": shortage_total,
            "minimum_projected_stock_kg": min_projected_stock,
            "inbound_deliveries": normalized_deliveries,
            "lead_time_days": lead_days,
            "safety_stock_days": safety_days,
            "reorder_point_kg": daily_use * (lead_days + safety_days),
            "target_stock_kg": target_qty,
            "purchase_recommendation_kg": recommended,
            "raw_purchase_requirement_kg": raw_order,
            "supplier_max_purchase_kg": max_purchase,
            "supplier_cap_shortfall_kg": cap_shortfall,
            "supplier_confirmation_required": recommended > 0,
            "minimum_order_kg": minimum_order,
            "pack_size_kg": pack_size,
            "fefo_lot_order": fefo_lot_order,
        }
    blocker_statuses = {
        "MISSING_STOCK_RECORD", "SITE_MISMATCH", "VARIANT_MISMATCH",
        "TENANT_MISMATCH", "UNVERIFIED_STOCK_SNAPSHOT", "STOCK_CHECK_DATE_MISSING",
        "STOCK_CHECK_STALE", "STOCK_STATUS_UNKNOWN", "UNAVAILABLE",
        "FEFO_LOT_SNAPSHOT_MISSING", "FEFO_LOT_SNAPSHOT_INVALID",
    }
    blocked = any(row.get("status") in blocker_statuses for row in output.values())
    return {
        "status": "STOCK_PROJECTION_BLOCKED" if blocked and run_mode == "OPERATIONAL" else (
            "STOCK_PROJECTION_INCOMPLETE" if blocked else "STOCK_PROJECTION_COMPLETE"
        ),
        "run_mode": run_mode,
        "expected_tenant_id": expected_tenant_id,
        "horizon_days": horizon_days,
        "target_cover_days": target_cover_days,
        "expected_site_id": expected_site_id,
        "as_of_date": as_of_date.isoformat(),
        "max_stock_age_days": max_stock_age_days,
        "daily_ingredient_consumption_kg": daily_consumption,
        "ingredients": output,
        "warnings": [
            "Stock projection uses the supplied production schedule as fixed input; it does not forecast flock demand.",
            "Missing, stale or mismatched stock records are not treated as available stock.",
            "Purchase recommendations are planning estimates, not purchase orders or supplier confirmations.",
        ],
        "production_eligible": False,
    }
