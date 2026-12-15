from __future__ import annotations

import pytest
from fastapi import HTTPException

from adineh.manual_workbench import validate_reoptimization_parent


def _parent():
    return {
        "tenant_id": "tenant-1", "draft_id": "draft-1", "deleted_at": None,
        "payload": {
            "formula_revision": 2,
            "manual_inclusions": {"MAIZE": 0.6, "SOY": 0.4},
            "manual_lot_ids": {"MAIZE": "lot-maize", "SOY": "lot-soy"},
        },
    }


def test_reoptimization_requires_exact_tenant_formula_and_lot_snapshot():
    result = validate_reoptimization_parent(
        _parent(), tenant_id="tenant-1", draft_id="draft-1",
        ingredient_lots={"MAIZE": "lot-maize", "SOY": "lot-soy"},
    )
    assert result["formula_revision"] == 2
    assert result["manual_inclusions"] == {"MAIZE": 0.6, "SOY": 0.4}


@pytest.mark.parametrize(
    ("parent", "tenant", "draft", "lots", "code"),
    [
        (None, "tenant-1", "draft-1", {"MAIZE": "lot-maize", "SOY": "lot-soy"}, "MANUAL_DRAFT_PARENT_NOT_FOUND"),
        (_parent(), "tenant-2", "draft-1", {"MAIZE": "lot-maize", "SOY": "lot-soy"}, "MANUAL_DRAFT_PARENT_SCOPE_MISMATCH"),
        (_parent(), "tenant-1", "draft-2", {"MAIZE": "lot-maize", "SOY": "lot-soy"}, "MANUAL_DRAFT_PARENT_SCOPE_MISMATCH"),
        (_parent(), "tenant-1", "draft-1", {"MAIZE": "different-lot", "SOY": "lot-soy"}, "MANUAL_DRAFT_LOT_IDENTITY_MISMATCH"),
        (_parent(), "tenant-1", "draft-1", {"MAIZE": "lot-maize"}, "MANUAL_DRAFT_INGREDIENT_SET_MISMATCH"),
    ],
)
def test_reoptimization_rejects_untrusted_or_changed_parent(parent, tenant, draft, lots, code):
    with pytest.raises(HTTPException) as exc:
        validate_reoptimization_parent(parent, tenant_id=tenant, draft_id=draft, ingredient_lots=lots)
    assert exc.value.status_code == 422
    assert exc.value.detail["code"] == code


def test_reoptimization_rejects_invalid_mass_balance_and_deleted_draft():
    parent = _parent()
    parent["payload"]["manual_inclusions"] = {"MAIZE": 0.6, "SOY": 0.3}
    with pytest.raises(HTTPException) as exc:
        validate_reoptimization_parent(
            parent, tenant_id="tenant-1", draft_id="draft-1",
            ingredient_lots={"MAIZE": "lot-maize", "SOY": "lot-soy"},
        )
    assert exc.value.detail["code"] == "MANUAL_DRAFT_MASS_BALANCE_INVALID"
    deleted = _parent()
    deleted["deleted_at"] = "2026-12-16T00:00:00Z"
    with pytest.raises(HTTPException) as deleted_exc:
        validate_reoptimization_parent(
            deleted, tenant_id="tenant-1", draft_id="draft-1",
            ingredient_lots={"MAIZE": "lot-maize", "SOY": "lot-soy"},
        )
    assert deleted_exc.value.detail["code"] == "MANUAL_DRAFT_PARENT_DELETED"
