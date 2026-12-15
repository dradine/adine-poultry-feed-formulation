from __future__ import annotations

import math
from typing import Any

from fastapi import HTTPException


def validate_reoptimization_parent(
    parent: dict[str, Any] | None,
    *,
    tenant_id: str,
    draft_id: str,
    ingredient_lots: dict[str, str],
    request_context: dict[str, Any],
) -> dict[str, Any]:
    """Verify an immutable, tenant-scoped manual formula snapshot before LP re-optimization."""
    if not isinstance(parent, dict):
        raise HTTPException(status_code=422, detail={"code": "MANUAL_DRAFT_PARENT_NOT_FOUND"})
    if str(parent.get("tenant_id") or "") != tenant_id or str(parent.get("draft_id") or "") != draft_id:
        raise HTTPException(status_code=422, detail={"code": "MANUAL_DRAFT_PARENT_SCOPE_MISMATCH"})
    if parent.get("deleted_at") is not None:
        raise HTTPException(status_code=422, detail={"code": "MANUAL_DRAFT_PARENT_DELETED"})
    payload = parent.get("payload")
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail={"code": "MANUAL_DRAFT_SNAPSHOT_MISSING"})
    def same_number(left: Any, right: Any) -> bool:
        if left is None or right is None:
            return left is None and right is None
        try:
            return math.isclose(float(left), float(right), rel_tol=0.0, abs_tol=1e-8)
        except (TypeError, ValueError):
            return False

    expected_context = {
        "strain_profile_id": parent.get("strain_profile_id"),
        "age_day": parent.get("age_day"),
        "sex_basis": parent.get("sex_basis"),
        "phase_code": str(parent.get("phase_code") or "").upper(),
        "target_market_weight_g": parent.get("target_market_weight_g"),
        "market_class": payload.get("market_class"),
        "live_weight_g": payload.get("live_weight_g"),
        "early_developing": payload.get("early_developing") is True,
        "proxy_acknowledged": payload.get("proxy_acknowledged") is True,
    }
    for key, expected in expected_context.items():
        actual = request_context.get(key)
        if key in {"target_market_weight_g", "live_weight_g"}:
            matches = same_number(expected, actual)
        elif key == "phase_code":
            matches = str(actual or "").upper() == expected
        else:
            matches = actual == expected
        if not matches:
            raise HTTPException(
                status_code=422,
                detail={"code": "MANUAL_DRAFT_CONTEXT_MISMATCH", "field": key},
            )

    fractions = payload.get("manual_inclusions")
    lot_ids = payload.get("manual_lot_ids")
    revision = payload.get("formula_revision")
    if not isinstance(fractions, dict) or not isinstance(lot_ids, dict) or not fractions:
        raise HTTPException(status_code=422, detail={"code": "MANUAL_DRAFT_FORMULA_SNAPSHOT_MISSING"})
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        raise HTTPException(status_code=422, detail={"code": "MANUAL_DRAFT_REVISION_INVALID"})
    if set(fractions) != set(lot_ids) or set(fractions) != set(ingredient_lots):
        raise HTTPException(status_code=422, detail={"code": "MANUAL_DRAFT_INGREDIENT_SET_MISMATCH"})
    total = 0.0
    for ingredient_id, raw_fraction in fractions.items():
        if not isinstance(ingredient_id, str) or not ingredient_id.strip():
            raise HTTPException(status_code=422, detail={"code": "MANUAL_DRAFT_INGREDIENT_ID_INVALID"})
        if not isinstance(raw_fraction, (int, float)) or isinstance(raw_fraction, bool) or not math.isfinite(float(raw_fraction)) or not 0 <= raw_fraction <= 1:
            raise HTTPException(status_code=422, detail={"code": "MANUAL_DRAFT_INCLUSION_INVALID", "ingredient_id": ingredient_id})
        if str(lot_ids.get(ingredient_id) or "") != ingredient_lots[ingredient_id]:
            raise HTTPException(status_code=422, detail={"code": "MANUAL_DRAFT_LOT_IDENTITY_MISMATCH", "ingredient_id": ingredient_id})
        total += float(raw_fraction)
    if not math.isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-8):
        raise HTTPException(status_code=422, detail={"code": "MANUAL_DRAFT_MASS_BALANCE_INVALID", "mass_balance": total})
    return {
        "draft_id": draft_id,
        "formula_revision": revision,
        "manual_inclusions": {key: float(value) for key, value in fractions.items()},
        "manual_lot_ids": {key: str(value) for key, value in lot_ids.items()},
    }
