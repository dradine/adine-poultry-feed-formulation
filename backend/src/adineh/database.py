from __future__ import annotations

import asyncio
import hashlib
import json
import math
import os
import re
from datetime import date, datetime, timezone
from typing import Any
from uuid import UUID
from urllib.parse import quote
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx
from fastapi import HTTPException

from .provenance import sha256_snapshot
from .schemas import Ingredient, NutrientValue, SourceProvenance
from .engine_v1_1_adapter import V11AdapterError, validate_approved_lot_assay_cohort


def _admin_config() -> tuple[str, str]:
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    if not url or not key:
        raise HTTPException(
            status_code=503,
            detail="Backend persistence is not configured; SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required.",
        )
    return url, key


def _immutable_assay_snapshot(row: dict[str, Any]) -> dict[str, Any]:
    """Hash assay identity and approved measurement metadata, excluding mutable lifecycle state."""
    fields = (
        "analysis_id", "tenant_id", "lot_id", "nutrient_id", "value", "unit", "basis",
        "digestibility_system", "energy_system", "method", "lab_name", "uncertainty",
        "sample_date", "source_version_id", "reviewed_by", "reviewed_at", "created_at",
    )
    return {field: row.get(field) for field in fields}


def _validated_price_per_kg(value: Any, lot_id: str) -> float:
    try:
        price = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "BLOCKED_INVALID_PRICE", "lot_id": lot_id},
        ) from exc
    if not math.isfinite(price) or price <= 0:
        raise HTTPException(
            status_code=422,
            detail={"code": "BLOCKED_NONPOSITIVE_PRICE", "lot_id": lot_id},
        )
    return price


def _admin_headers(key: str) -> dict[str, str]:
    return {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }


async def _rpc(function_name: str, payload: dict[str, Any]) -> Any:
    url, key = _admin_config()
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(
            f"{url}/rest/v1/rpc/{function_name}",
            json=payload,
            headers=_admin_headers(key),
        )
    if response.status_code >= 400:
        raise HTTPException(
            status_code=503,
            detail=f"Supabase operation {function_name} failed ({response.status_code}).",
        )
    return response.json()


async def record_ingredient_lot_price(
    *, tenant_id: str, actor_user_id: str, lot_id: str, operation_id: str,
    price_per_kg_as_fed: float, currency: str,
) -> dict[str, Any]:
    price = _validated_price_per_kg(price_per_kg_as_fed, lot_id)
    if currency not in {"IRR", "USD", "EUR"}:
        raise HTTPException(status_code=422, detail={"code": "BLOCKED_INVALID_CURRENCY", "lot_id": lot_id})
    result = await _rpc("adineh_record_lot_price", {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_lot_id": str(UUID(lot_id)),
        "p_operation_id": str(UUID(operation_id)),
        "p_price_per_kg_as_fed": price,
        "p_currency": currency,
    })
    if not isinstance(result, dict) or result.get("price_id") is None:
        raise HTTPException(status_code=503, detail="Lot price was not durably recorded.")
    return result


async def fetch_ingredient_lot_price_history(*, tenant_id: str, lot_id: str) -> list[dict[str, Any]]:
    url, key = _admin_config()
    params = {
        "select": "price_id,tenant_id,lot_id,price_per_kg_as_fed,currency,valid_from,valid_until,price_source,created_at",
        "tenant_id": f"eq.{str(UUID(tenant_id))}",
        "lot_id": f"eq.{str(UUID(lot_id))}",
        "order": "valid_from.desc,created_at.desc",
        "limit": "200",
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(f"{url}/rest/v1/ingredient_lot_prices", params=params, headers=_admin_headers(key))
    if response.status_code >= 400:
        raise HTTPException(status_code=503, detail="Ingredient lot price history could not be loaded.")
    return response.json()


async def create_tenant_for_user(user_id: str, tenant_name: str) -> str:
    try:
        user_uuid = str(UUID(user_id))
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Invalid authenticated user id") from exc
    result = await _rpc(
        "adineh_create_tenant",
        {"p_user_id": user_uuid, "p_tenant_name": tenant_name},
    )
    if not result:
        raise HTTPException(status_code=503, detail="Workspace creation did not return an id")
    return str(result)


async def apply_sync_batch(tenant_id: str, actor_user_id: str, operations: list[dict[str, Any]]) -> Any:
    return await _rpc(
        "adineh_apply_sync_batch",
        {
            "p_tenant_id": str(UUID(tenant_id)),
            "p_actor_user_id": str(UUID(actor_user_id)),
            "p_operations": operations,
        },
    )


async def fetch_requirement_profiles(*, include_draft: bool = False, include_blocked: bool = False) -> list[dict[str, Any]]:
    url, key = _admin_config()
    params = {
        "select": (
            "requirement_profile_id,evidence_class,policy_label,source_selection_note,approval_status,scope,priority,market_weight_min_g,market_weight_max_g,market_class,"
            "strain_profile_versions!inner(strain_profile_id,version_label,sex_basis,start_day,end_day,approval_status),"
            "source_versions!inner(version_label,sha256,locator,approval_status,"
            "source_documents!inner(source_id,title,publication_year,license_status,canonical_url)),"
            "requirement_values(nutrient_id,age_day_min,age_day_max,bw_g_min,bw_g_max,"
            "lower_value,target_value,upper_value,unit,basis,digestibility_system,energy_system,"
            "source_locator,phase_code,constraint_role,ratio_energy_nutrient_id,ratio_numerator_unit,ratio_denominator_unit)"
        ),
        "approval_status": "in.(approved,draft,reviewed,blocked,superseded)" if include_blocked else "in.(approved,draft,reviewed)" if include_draft else "eq.approved",
        "source_versions.approval_status": "in.(approved,draft,reviewed,blocked,superseded)" if include_blocked else "in.(approved,draft,reviewed)" if include_draft else "eq.approved",
        "strain_profile_versions.approval_status": "in.(approved,draft,reviewed,blocked,superseded)" if include_blocked else "in.(approved,draft,reviewed)" if include_draft else "eq.approved",
        "order": "priority.asc,requirement_profile_id.asc",
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(
            f"{url}/rest/v1/requirement_profiles",
            params=params,
            headers=_admin_headers(key),
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=503, detail="Approved requirement profiles could not be loaded")
    rows = response.json()
    profiles: list[dict[str, Any]] = []
    for row in rows:
        strain = row.get("strain_profile_versions") or {}
        version = row.get("source_versions") or {}
        source = version.get("source_documents") or {}
        scope = dict(row.get("scope") or {})
        scope.setdefault("sex_basis", strain.get("sex_basis", "unknown"))
        scope.setdefault("age_day_min", strain.get("start_day"))
        scope.setdefault("age_day_max", strain.get("end_day"))
        scope.setdefault("market_weight_min_g", row.get("market_weight_min_g"))
        scope.setdefault("market_weight_max_g", row.get("market_weight_max_g"))
        if row.get("market_class"):
            scope.setdefault("market_class", row.get("market_class"))
        profiles.append({
            "requirement_profile_id": row["requirement_profile_id"],
            "evidence_class": row["evidence_class"],
            "policy_label": row["policy_label"],
            "source_selection_note": row.get("source_selection_note"),
            "approval_status": row["approval_status"],
            "priority": row.get("priority", 100),
            "strain_profile_id": strain.get("strain_profile_id"),
            "scope": scope,
            "source_id": source.get("source_id", "UNKNOWN_SOURCE"),
            "source_version": version.get("version_label", "UNKNOWN_VERSION"),
            "source_version_approval_status": version.get("approval_status", "unknown"),
            "strain_profile_approval_status": strain.get("approval_status", "unknown"),
            "license_status": source.get("license_status", "unknown"),
            "source_document_title": source.get("title"),
            "source_document_publication_year": source.get("publication_year"),
            "source_document_url": source.get("canonical_url"),
            "source_version_locator": version.get("locator"),
            "strain_profile_version_label": strain.get("version_label"),
            "strain_profile_versions": strain,
            "source_versions": {**version, "source_documents": source},
            "source_hash": version.get("sha256", ""),
            "values": row.get("requirement_values") or [],
        })
    return profiles


async def persist_engine_run(
    *,
    tenant_id: str,
    actor_user_id: str,
    engine_id: str,
    semantic_version: str,
    source_snapshot_hash: str,
    input_snapshot: dict[str, Any],
    output_snapshot: dict[str, Any],
    result_class: str,
    source_manifest: list[dict[str, Any]],
    validation_snapshot: dict[str, Any],
    solver_name: str | None = None,
    solver_version: str | None = None,
    candidate: dict[str, Any] | None = None,
) -> dict[str, Any]:
    output_hash = sha256_snapshot(output_snapshot)
    payload = {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_engine_id": engine_id,
        "p_semantic_version": semantic_version,
        "p_source_snapshot_hash": source_snapshot_hash,
        "p_output_snapshot_hash": output_hash,
        "p_input_snapshot": input_snapshot,
        "p_output_snapshot": output_snapshot,
        "p_source_manifest": source_manifest,
        "p_validation_snapshot": validation_snapshot,
        "p_result_class": result_class,
        "p_solver_name": solver_name,
        "p_solver_version": solver_version,
        "p_candidate": candidate,
    }
    result = await _rpc("adineh_persist_engine_run", payload)
    if not isinstance(result, dict) or not result.get("engine_run_id"):
        raise HTTPException(status_code=503, detail="Engine result was not durably persisted")
    return result


async def list_engine_runs(tenant_id: str) -> list[dict[str, Any]]:
    url, key = _admin_config()
    params = {
        "select": "engine_run_id,engine_version_id,source_snapshot_hash,output_snapshot_hash,status,result_class,created_at,completed_at,output_snapshot,validation_snapshot,source_manifest",
        "tenant_id": f"eq.{str(UUID(tenant_id))}",
        "order": "created_at.desc",
        "limit": "100",
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(
            f"{url}/rest/v1/engine_runs",
            params=params,
            headers=_admin_headers(key),
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=503, detail="Saved reports could not be loaded")
    return response.json()


async def attach_coa_metadata(
    tenant_id: str,
    actor_user_id: str,
    lot_id: str,
    object_path: str,
    sha256: str,
    file_name: str,
    mime_type: str,
) -> dict[str, Any]:
    url, key = _admin_config()
    encoded_path = quote(object_path, safe="/")
    async with httpx.AsyncClient(timeout=30.0) as client:
        stored_file = await client.get(
            f"{url}/storage/v1/object/ingredient-coa/{encoded_path}",
            headers=_admin_headers(key),
        )
        if stored_file.status_code == 404:
            raise HTTPException(status_code=422, detail="COA object was not found in the private storage bucket")
        if stored_file.status_code >= 400:
            raise HTTPException(status_code=503, detail="COA object could not be verified in storage")
        if len(stored_file.content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="COA file exceeds the 10 MiB storage limit")
        actual_sha256 = hashlib.sha256(stored_file.content).hexdigest()
        if actual_sha256 != sha256.lower():
            raise HTTPException(status_code=422, detail="COA content hash does not match the uploaded file")
        stored_mime = stored_file.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        if stored_mime != mime_type.lower():
            raise HTTPException(status_code=422, detail="COA MIME type does not match the stored object")
        signatures = {
            "application/pdf": stored_file.content.startswith(b"%PDF-"),
            "image/jpeg": stored_file.content.startswith(b"\xff\xd8\xff"),
            "image/png": stored_file.content.startswith(b"\x89PNG\r\n\x1a\n"),
        }
        if not signatures.get(mime_type.lower(), False):
            raise HTTPException(status_code=422, detail="COA file signature does not match the declared PDF/JPEG/PNG type")
    return await _rpc("adineh_attach_coa_metadata", {
        "p_tenant_id": tenant_id,
        "p_actor_user_id": actor_user_id,
        "p_lot_id": lot_id,
        "p_object_path": object_path,
        "p_sha256": sha256.lower(),
        "p_file_name": file_name,
        "p_mime_type": mime_type.lower(),
    })

async def apply_ingredient_analysis_operation(
    *, tenant_id: str, actor_user_id: str, operation_id: str, analysis_id: str,
    base_version: int, payload: dict[str, Any],
) -> dict[str, Any]:
    return await _rpc("adineh_apply_ingredient_analysis_operation", {
        "p_tenant_id": tenant_id, "p_actor_user_id": actor_user_id,
        "p_operation_id": operation_id, "p_analysis_id": analysis_id,
        "p_base_version": base_version, "p_payload": payload,
    })


async def review_ingredient_analysis(
    *, tenant_id: str, actor_user_id: str, lot_id: str, analysis_id: str,
    decision: str, replace_existing: bool, review_note: str | None,
) -> dict[str, Any]:
    return await _rpc("adineh_review_ingredient_analysis", {
        "p_tenant_id": tenant_id, "p_actor_user_id": actor_user_id,
        "p_lot_id": lot_id, "p_analysis_id": analysis_id,
        "p_decision": decision, "p_replace_existing": replace_existing,
        "p_review_note": review_note,
    })


async def review_lot_coa(
    *, tenant_id: str, actor_user_id: str, lot_id: str,
    decision: str, review_note: str | None,
) -> dict[str, Any]:
    return await _rpc("adineh_review_lot_coa", {
        "p_tenant_id": tenant_id, "p_actor_user_id": actor_user_id,
        "p_lot_id": lot_id, "p_decision": decision, "p_review_note": review_note,
    })


async def review_ingredient_lot(
    *, tenant_id: str, actor_user_id: str, lot_id: str,
    decision: str, review_note: str | None,
) -> dict[str, Any]:
    return await _rpc("adineh_review_ingredient_lot", {
        "p_tenant_id": tenant_id, "p_actor_user_id": actor_user_id,
        "p_lot_id": lot_id, "p_decision": decision, "p_review_note": review_note,
    })


async def fetch_approved_lot_inputs(
    *, tenant_id: str, supplied_ingredients: list[Ingredient], currency: str | None = None,
) -> list[Ingredient]:
    if not supplied_ingredients:
        raise HTTPException(status_code=422, detail="At least one ingredient lot is required.")
    lot_ids = [str(item.lot_id) if item.lot_id else "" for item in supplied_ingredients]
    if any(not item for item in lot_ids) or len(set(lot_ids)) != len(lot_ids):
        raise HTTPException(status_code=422, detail="Every ingredient must reference a unique ingredient lot.")
    url, key = _admin_config()
    headers = _admin_headers(key)
    in_filter = "in.(" + ",".join(lot_ids) + ")"
    async with httpx.AsyncClient(timeout=30.0) as client:
        lot_response = await client.get(
            f"{url}/rest/v1/ingredient_lots",
            headers=headers,
            params={"select":"lot_id,tenant_id,ingredient_id,status,deleted_at,coa_document_ref,coa_review_status", "tenant_id":f"eq.{tenant_id}", "lot_id":in_filter},
        )
        lot_response.raise_for_status()
        lots = lot_response.json()
        if len(lots) != len(lot_ids):
            raise HTTPException(status_code=422, detail="One or more ingredient lots are missing or belong to another workspace.")
        for lot in lots:
            if lot.get("status") != "verified" or lot.get("deleted_at") is not None:
                raise HTTPException(status_code=422, detail={"code":"BLOCKED_UNVERIFIED_LOT","lot_id":lot["lot_id"]})
            if lot.get("coa_document_ref") and lot.get("coa_review_status") not in {"approved", "accepted"}:
                raise HTTPException(status_code=422, detail={"code":"BLOCKED_UNREVIEWED_COA","lot_id":lot["lot_id"]})

        analysis_response = await client.get(
            f"{url}/rest/v1/ingredient_analyses",
            headers=headers,
            params={
                "select":"analysis_id,tenant_id,lot_id,nutrient_id,value,unit,basis,digestibility_system,energy_system,method,lab_name,uncertainty,sample_date,source_version_id,review_status,reviewed_by,reviewed_at,superseded_at,created_at",
                "tenant_id":f"eq.{tenant_id}", "lot_id":in_filter,
                "review_status":"eq.approved", "superseded_at":"is.null",
                "order":"sample_date.desc,created_at.desc",
            },
        )
        analysis_response.raise_for_status()
        analyses = analysis_response.json()

        price_response = await client.get(
            f"{url}/rest/v1/ingredient_lot_prices",
            headers=headers,
            params={"select":"price_id,tenant_id,lot_id,price_per_kg_as_fed,currency,valid_from,valid_until,price_source", "tenant_id":f"eq.{tenant_id}", "lot_id":in_filter, "order":"valid_from.desc"},
        )
        price_response.raise_for_status()
        prices = price_response.json()

        catalog_ids = list({lot["ingredient_id"] for lot in lots})
        catalog_response = await client.get(
            f"{url}/rest/v1/ingredient_catalog",
            headers=headers,
            params={"select":"ingredient_id,canonical_name,is_active", "ingredient_id":"in.("+",".join(catalog_ids)+")", "is_active":"eq.true"},
        )
        catalog_response.raise_for_status()
        catalog = {row["ingredient_id"]: row["canonical_name"] for row in catalog_response.json()}

    lots_by_id = {row["lot_id"]: row for row in lots}
    analyses_by_lot: dict[str, list[dict[str, Any]]] = {}
    for row in analyses:
        analyses_by_lot.setdefault(row["lot_id"], []).append(row)
    prices_by_lot: dict[str, list[dict[str, Any]]] = {}
    for row in prices:
        prices_by_lot.setdefault(row["lot_id"], []).append(row)

    now = datetime.now(timezone.utc)
    result: list[Ingredient] = []
    for supplied in supplied_ingredients:
        lot_id = str(supplied.lot_id)
        lot = lots_by_id[lot_id]
        if supplied.ingredient_id != lot["ingredient_id"]:
            raise HTTPException(status_code=422, detail={"code":"LOT_INGREDIENT_MISMATCH","lot_id":lot_id})
        rows = analyses_by_lot.get(lot_id, [])
        if not rows:
            raise HTTPException(status_code=422, detail={"code":"BLOCKED_NO_APPROVED_ANALYSES","lot_id":lot_id})
        try:
            validate_approved_lot_assay_cohort(lot, rows, tenant_id=tenant_id)
        except V11AdapterError as exc:
            raise HTTPException(
                status_code=422,
                detail={"code": exc.code, "message": str(exc), "lot_id": lot_id},
            ) from exc
        by_nutrient: dict[str, dict[str, Any]] = {}
        for row in rows:
            if row["nutrient_id"] in by_nutrient:
                raise HTTPException(status_code=409, detail={"code":"DUPLICATE_ACTIVE_ANALYSIS","lot_id":lot_id,"nutrient_id":row["nutrient_id"]})
            by_nutrient[row["nutrient_id"]] = row

        valid_prices = []
        for price in prices_by_lot.get(lot_id, []):
            valid_from = datetime.fromisoformat(price["valid_from"].replace("Z","+00:00"))
            valid_until = datetime.fromisoformat(price["valid_until"].replace("Z","+00:00")) if price.get("valid_until") else None
            if valid_from <= now and (valid_until is None or valid_until > now):
                valid_prices.append(price)
        if not valid_prices:
            raise HTTPException(status_code=422, detail={"code":"BLOCKED_NO_VALID_PRICE","lot_id":lot_id})
        if len(valid_prices) != 1:
            raise HTTPException(status_code=409, detail={"code":"AMBIGUOUS_ACTIVE_PRICE","lot_id":lot_id,"active_price_count":len(valid_prices)})
        price = valid_prices[0]
        price_per_kg = _validated_price_per_kg(price.get("price_per_kg_as_fed"), lot_id)
        effective_currency = currency or (result[0].cost_currency if result else price["currency"])
        if price["currency"] != effective_currency:
            raise HTTPException(status_code=422, detail={"code":"PRICE_CURRENCY_MISMATCH","lot_id":lot_id,"expected":effective_currency,"actual":price["currency"]})

        nutrient_values: dict[str, NutrientValue] = {}
        matrix_hash = sha256_snapshot(sorted((_immutable_assay_snapshot(row) for row in rows), key=lambda x: (x["nutrient_id"], x["analysis_id"])))
        for row in rows:
            if row.get("value") is None:
                raise HTTPException(status_code=422, detail={"code":"NULL_ANALYSIS_VALUE","lot_id":lot_id,"nutrient_id":row["nutrient_id"]})
            row_hash = sha256_snapshot(_immutable_assay_snapshot(row))
            provenance = SourceProvenance(
                source_id=row.get("lab_name") or "APPROVED_LAB_ANALYSIS",
                source_version=str(row.get("sample_date") or row.get("created_at")),
                source_hash=row_hash,
                locator=f"ingredient_analyses/{row['analysis_id']}",
                evidence_class="laboratory",
                license_status="unknown",
            )
            nutrient_values[row["nutrient_id"]] = NutrientValue(
                value=float(row["value"]), unit=row["unit"], basis=row["basis"],
                digestibility_system=row["digestibility_system"], energy_system=row.get("energy_system"),
                provenance=provenance,
            )
        lot_provenance = SourceProvenance(
            source_id="APPROVED_LOT_ANALYSIS_SET",
            source_version=max(str(r.get("sample_date") or r.get("created_at")) for r in rows),
            source_hash=matrix_hash,
            locator=f"ingredient_lots/{lot_id}/approved-analyses",
            evidence_class="laboratory",
            license_status="unknown",
        )
        # valid_until closes the price window later; it is not part of the immutable quote identity.
        # Excluding it keeps historical formulation provenance stable when a newer price is recorded.
        price_snapshot = {
            key: price.get(key) for key in (
                "price_id", "tenant_id", "lot_id", "price_per_kg_as_fed",
                "currency", "valid_from", "price_source", "created_at"
            )
        }
        price_provenance = SourceProvenance(
            source_id=str(price.get("price_source") or "INGREDIENT_LOT_PRICE"),
            source_version=str(price["valid_from"]),
            source_hash=sha256_snapshot(price_snapshot),
            locator=f"ingredient_lot_prices/{price['price_id']}",
            evidence_class="price_quote",
            license_status="unknown",
        )
        canonical_name = catalog.get(lot["ingredient_id"])
        if not canonical_name:
            raise HTTPException(status_code=422, detail={"code":"MISSING_INGREDIENT_CATALOG","ingredient_id":lot["ingredient_id"]})
        result.append(Ingredient(
            ingredient_id=lot["ingredient_id"], lot_id=lot_id, canonical_name=canonical_name,
            nutrients=nutrient_values, cost_per_kg=price_per_kg,
            cost_currency=price["currency"], cost_basis="per_kg_as_fed",
            min_inclusion=supplied.min_inclusion, max_inclusion=supplied.max_inclusion,
            provenance=lot_provenance, cost_provenance=price_provenance,
        ))
    return result


async def is_platform_source_reviewer(actor_user_id: str) -> bool:
    return bool(await _rpc("adineh_is_platform_source_reviewer", {
        "p_actor_user_id": str(UUID(actor_user_id)),
    }))


async def review_requirement_profile(
    *, tenant_id: str, actor_user_id: str, requirement_profile_id: str,
    decision: str, license_status: str | None, review_note: str | None,
) -> dict[str, Any]:
    return await _rpc("adineh_review_requirement_profile", {
        "p_tenant_id": tenant_id, "p_actor_user_id": actor_user_id,
        "p_requirement_profile_id": requirement_profile_id, "p_decision": decision,
        "p_license_status": license_status, "p_review_note": review_note,
    })



async def create_ingredient_use_policy(
    *, tenant_id: str, actor_user_id: str, ingredient_id: str, policy_version: str,
    source_version_id: str, scope: dict[str, Any], min_inclusion: float,
    max_inclusion: float, evidence_locator: str, policy_label: str,
    creation_note: str, supersedes_policy_id: str | None,
) -> dict[str, Any]:
    return await _rpc("adineh_create_ingredient_use_policy", {
        "p_tenant_id": tenant_id,
        "p_actor_user_id": actor_user_id,
        "p_ingredient_id": ingredient_id,
        "p_policy_version": policy_version,
        "p_source_version_id": source_version_id,
        "p_scope": scope,
        "p_scope_fingerprint": sha256_snapshot(scope),
        "p_min_inclusion": min_inclusion,
        "p_max_inclusion": max_inclusion,
        "p_evidence_locator": evidence_locator,
        "p_policy_label": policy_label,
        "p_creation_note": creation_note,
        "p_supersedes_policy_id": supersedes_policy_id,
    })


async def review_ingredient_use_policy(
    *, tenant_id: str, actor_user_id: str, policy_id: str, decision: str, review_note: str
) -> dict[str, Any]:
    return await _rpc("adineh_review_ingredient_use_policy", {
        "p_tenant_id": tenant_id,
        "p_actor_user_id": actor_user_id,
        "p_policy_id": policy_id,
        "p_decision": decision,
        "p_review_note": review_note,
    })


async def fetch_ingredient_use_policy_review_queue() -> list[dict[str, Any]]:
    """Return draft/reviewed policies and their source/license metadata for platform reviewers."""
    url, key = _admin_config()
    params = {
        "select": (
            "policy_id,ingredient_id,policy_version,source_version_id,approval_status,scope,"
            "scope_fingerprint,min_inclusion,max_inclusion,evidence_locator,policy_label,created_by,creation_note,"
            "source_versions!inner(version_label,sha256,approval_status,"
            "source_documents!inner(source_id,license_status))"
        ),
        "approval_status": "in.(draft,reviewed)",
        "order": "created_at.asc,policy_id.asc",
        "limit": "1000",
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(
            f"{url}/rest/v1/ingredient_use_policies",
            params=params,
            headers=_admin_headers(key),
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=503, detail="Ingredient-use policy review queue is unavailable.")
    result = []
    for row in response.json():
        version = row.get("source_versions") or {}
        source = version.get("source_documents") or {}
        result.append({
            **{key: row.get(key) for key in (
                "policy_id", "ingredient_id", "policy_version", "source_version_id",
                "approval_status", "scope", "scope_fingerprint", "min_inclusion",
                "max_inclusion", "evidence_locator", "policy_label", "created_by", "creation_note"
            )},
            "source_id": source.get("source_id", ""),
            "source_version": version.get("version_label", ""),
            "source_hash": version.get("sha256", ""),
            "source_version_approval_status": version.get("approval_status", "unknown"),
            "license_status": source.get("license_status", "unknown"),
        })
    return result


async def fetch_ingredient_reference_library(ingredient_id: str | None = None) -> dict[str, Any]:
    """Return scientific ingredient reference profiles and trial-based inclusion evidence.

    These are literature/database priors, never substitutes for lot-specific laboratory
    analyses, verified product identity, or an approved formulation matrix.
    """
    url, key = _admin_config()
    headers = _admin_headers(key)
    profile_params: dict[str, str] = {
        "select": "profile_id,ingredient_id,profile_code,display_name,product_form,processing,species_scope,production_scope,region_scope,basis,evidence_type,profile_status,observation_count,antinutritional_factors,notes,source_version_id,source_versions(version_label,sha256,locator,approval_status,source_documents(source_id,title,publication_year,canonical_url,license_status))",
        "order": "ingredient_id.asc,profile_code.asc",
    }
    guidance_params: dict[str, str] = {
        "select": "guidance_id,ingredient_id,product_form,processing,phase_code,strain_profile_ids,sex_basis,age_day_min,age_day_max,tested_inclusion_fraction,interpretation,evidence_grade,source_locator,evidence_summary,limitations,source_versions(version_label,sha256,locator,approval_status,source_documents(source_id,title,publication_year,canonical_url,license_status))",
        "order": "ingredient_id.asc,phase_code.asc,tested_inclusion_fraction.asc",
    }
    if ingredient_id:
        profile_params["ingredient_id"] = f"eq.{ingredient_id}"
        guidance_params["ingredient_id"] = f"eq.{ingredient_id}"
    async with httpx.AsyncClient(timeout=20.0) as client:
        profiles_response = await client.get(f"{url}/rest/v1/ingredient_reference_profiles", params=profile_params, headers=headers)
        profiles_response.raise_for_status()
        profiles = profiles_response.json()
        profile_ids = [str(row["profile_id"]) for row in profiles]
        values: list[dict[str, Any]] = []
        if profile_ids:
            values_response = await client.get(
                f"{url}/rest/v1/ingredient_reference_values",
                params={
                    "select": "reference_value_id,profile_id,nutrient_id,mean_value,sd,min_value,max_value,unit,basis,sample_count,method,source_locator,notes",
                    "profile_id": "in.(" + ",".join(profile_ids) + ")",
                    "order": "profile_id.asc,nutrient_id.asc",
                },
                headers=headers,
            )
            values_response.raise_for_status()
            values = values_response.json()
        guidance_response = await client.get(f"{url}/rest/v1/ingredient_inclusion_guidance", params=guidance_params, headers=headers)
        guidance_response.raise_for_status()
        guidance = guidance_response.json()
        digestibility_response = await client.get(
            f"{url}/rest/v1/ingredient_digestibility_summaries",
            params={
                "select": "summary_id,ingredient_id,profile_code,digestibility_system,minimum_pct,minimum_amino_acid_id,maximum_pct,maximum_amino_acid_id,age_day,strain_profile_id,sex_basis,sample_size,replicate_count,method,notes,source_versions(version_label,sha256,locator,approval_status,source_documents(source_id,title,publication_year,canonical_url,license_status))",
                **({"ingredient_id": f"eq.{ingredient_id}"} if ingredient_id else {}),
                "order": "ingredient_id.asc,digestibility_system.asc",
            },
            headers=headers,
        )
        digestibility_response.raise_for_status()
        digestibility = digestibility_response.json()
        aa_digestibility_response = await client.get(
            f"{url}/rest/v1/ingredient_aa_digestibility",
            params={
                "select": "digestibility_id,ingredient_id,profile_code,amino_acid_id,digestibility_system,species_scope,production_scope,digestible_content_g_kg,digestibility_pct,range_min_pct,range_max_pct,sample_count,sd_pct,source_locator,method,notes,source_versions(version_label,sha256,locator,approval_status,source_documents(source_id,title,publication_year,canonical_url,license_status))",
                **({"ingredient_id": f"eq.{ingredient_id}"} if ingredient_id else {}),
                "order": "ingredient_id.asc,profile_code.asc,amino_acid_id.asc",
            },
            headers=headers,
        )
        aa_digestibility_response.raise_for_status()
        aa_digestibility = aa_digestibility_response.json()
        quality_markers_response = await client.get(
            f"{url}/rest/v1/ingredient_quality_markers",
            params={
                "select": "marker_id,ingredient_id,product_form,marker_code,marker_name,marker_category,unit,test_priority,recommended_method,purpose,acceptance_min,acceptance_max,threshold_status,source_locator,notes,source_versions(version_label,sha256,locator,approval_status,source_documents(source_id,title,publication_year,canonical_url,license_status))",
                **({"ingredient_id": f"eq.{ingredient_id}"} if ingredient_id else {}),
                "order": "ingredient_id.asc,test_priority.asc,marker_category.asc",
            },
            headers=headers,
        )
        quality_markers_response.raise_for_status()
        quality_markers = quality_markers_response.json()
        quality_marker_reference_values_response = await client.get(
            f"{url}/rest/v1/ingredient_quality_marker_reference_values",
            params={
                "select": "quality_reference_id,marker_id,mean_value,sd,min_value,max_value,unit,basis,sample_count,geography,source_locator,evidence_class,solver_eligible,notes,ingredient_quality_markers!inner(marker_id,ingredient_id,product_form,marker_code,marker_name,marker_category),source_versions(version_label,sha256,locator,approval_status,source_documents(source_id,title,publication_year,canonical_url,license_status))",
                **({"ingredient_quality_markers.ingredient_id": f"eq.{ingredient_id}"} if ingredient_id else {}),
                "order": "marker_id.asc",
            },
            headers=headers,
        )
        quality_marker_reference_values_response.raise_for_status()
        quality_marker_reference_values = quality_marker_reference_values_response.json()
    by_profile: dict[str, list[dict[str, Any]]] = {}
    for value in values:
        by_profile.setdefault(str(value["profile_id"]), []).append(value)
    for profile in profiles:
        profile["values"] = by_profile.get(str(profile["profile_id"]), [])
        profile["is_formulation_prior_only"] = True
    return {"profiles": profiles, "inclusion_guidance": guidance, "digestibility_summaries": digestibility, "aa_digestibility": aa_digestibility, "quality_markers": quality_markers, "quality_marker_reference_values": quality_marker_reference_values,
            "notice": "Reference literature values are not lot assays. Inclusion levels are study-tested context values, not universal safe maxima. SID ranges are summaries across amino acids, not per-AA coefficients."}


async def fetch_ingredient_use_policies(
    ingredient_ids: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Load scientifically approved global ingredient-use policies; license status is provenance only."""
    if ingredient_ids is not None and not ingredient_ids:
        return []
    url, key = _admin_config()
    params: dict[str, str] = {
        "select": (
            "policy_id,ingredient_id,policy_version,source_version_id,approval_status,scope,"
            "scope_fingerprint,min_inclusion,max_inclusion,evidence_locator,policy_label,"
            "source_versions!inner(version_label,sha256,approval_status,"
            "source_documents!inner(source_id,license_status))"
        ),
        "approval_status": "eq.approved",
        "source_versions.approval_status": "eq.approved",
        "order": "ingredient_id.asc,policy_version.desc,policy_id.asc",
    }
    if ingredient_ids is not None:
        params["ingredient_id"] = "in.(" + ",".join(sorted(set(ingredient_ids))) + ")"
    rows: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=20.0) as client:
        offset = 0
        page_size = 1000
        while True:
            page_params = {**params, "limit": str(page_size), "offset": str(offset)}
            response = await client.get(
                f"{url}/rest/v1/ingredient_use_policies",
                params=page_params,
                headers=_admin_headers(key),
            )
            if response.status_code >= 400:
                raise HTTPException(
                    status_code=503,
                    detail="Approved ingredient-use policies could not be loaded from the source registry.",
                )
            page = response.json()
            rows.extend(page)
            if len(page) < page_size:
                break
            offset += len(page)
    result: list[dict[str, Any]] = []
    for row in rows:
        version = row.get("source_versions") or {}
        source = version.get("source_documents") or {}
        result.append({
            "policy_id": str(row["policy_id"]),
            "ingredient_id": row["ingredient_id"],
            "policy_version": row["policy_version"],
            "source_version_id": str(row["source_version_id"]),
            "approval_status": row["approval_status"],
            "scope": row.get("scope") or {},
            "scope_fingerprint": row["scope_fingerprint"],
            "min_inclusion": float(row["min_inclusion"]),
            "max_inclusion": float(row["max_inclusion"]),
            "evidence_locator": row["evidence_locator"],
            "policy_label": row["policy_label"],
            "source_id": source.get("source_id", ""),
            "source_version": version.get("version_label", ""),
            "source_hash": version.get("sha256", ""),
            "source_version_approval_status": version.get("approval_status", "unknown"),
            "license_status": source.get("license_status", "unknown"),
        })
    return result


async def fetch_v1_1_lot_matrix_snapshot(*, tenant_id: str, lot_id: str) -> dict[str, Any]:
    """Fetch one tenant-scoped lot, active approved assays and its unique current positive price."""
    if not tenant_id or not lot_id:
        raise HTTPException(status_code=400, detail="Tenant and lot IDs are required.")
    url, key = _admin_config()
    headers = _admin_headers(key)
    async with httpx.AsyncClient(timeout=30.0) as client:
        lot_response = await client.get(
            f"{url}/rest/v1/ingredient_lots",
            headers=headers,
            params={
                "select": "lot_id,tenant_id,ingredient_id,status,deleted_at,coa_document_ref,coa_review_status",
                "tenant_id": f"eq.{tenant_id}",
                "lot_id": f"eq.{lot_id}",
            },
        )
        lot_response.raise_for_status()
        lots = lot_response.json()
        if len(lots) != 1:
            raise HTTPException(status_code=404, detail="Ingredient lot not found in this workspace.")
        lot = lots[0]

        analysis_response = await client.get(
            f"{url}/rest/v1/ingredient_analyses",
            headers=headers,
            params={
                "select": (
                    "analysis_id,tenant_id,lot_id,nutrient_id,value,unit,basis,digestibility_system,"
                    "energy_system,method,lab_name,uncertainty,sample_date,source_version_id,"
                    "review_status,reviewed_by,reviewed_at,superseded_at,created_at"
                ),
                "tenant_id": f"eq.{tenant_id}",
                "lot_id": f"eq.{lot_id}",
                "review_status": "eq.approved",
                "superseded_at": "is.null",
                "order": "sample_date.desc,created_at.desc",
            },
        )
        analysis_response.raise_for_status()
        analyses = analysis_response.json()

        price_response = await client.get(
            f"{url}/rest/v1/ingredient_lot_prices",
            headers=headers,
            params={
                "select": (
                    "price_id,tenant_id,lot_id,price_per_kg_as_fed,currency,valid_from,"
                    "valid_until,price_source"
                ),
                "tenant_id": f"eq.{tenant_id}",
                "lot_id": f"eq.{lot_id}",
                "order": "valid_from.desc",
            },
        )
        price_response.raise_for_status()
        prices = price_response.json()

    now = datetime.now(timezone.utc)
    active_prices = []
    for row in prices:
        try:
            valid_from = datetime.fromisoformat(str(row["valid_from"]).replace("Z", "+00:00"))
            valid_until = (
                datetime.fromisoformat(str(row["valid_until"]).replace("Z", "+00:00"))
                if row.get("valid_until") else None
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(
                status_code=422,
                detail={"code": "BLOCKED_INVALID_PRICE_WINDOW", "lot_id": lot_id},
            ) from exc
        if valid_from.tzinfo is None:
            valid_from = valid_from.replace(tzinfo=timezone.utc)
        if valid_until is not None and valid_until.tzinfo is None:
            valid_until = valid_until.replace(tzinfo=timezone.utc)
        if valid_from <= now and (valid_until is None or valid_until > now):
            active_prices.append(row)

    if not active_prices:
        raise HTTPException(
            status_code=422,
            detail={"code": "BLOCKED_NO_VALID_PRICE", "lot_id": lot_id},
        )
    if len(active_prices) != 1:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "AMBIGUOUS_ACTIVE_PRICE",
                "lot_id": lot_id,
                "active_price_count": len(active_prices),
            },
        )
    price = active_prices[0]
    cost_per_kg = _validated_price_per_kg(price.get("price_per_kg_as_fed"), lot_id)
    currency = price.get("currency")
    if not isinstance(currency, str) or not currency.strip():
        raise HTTPException(
            status_code=422,
            detail={"code": "BLOCKED_PRICE_CURRENCY_MISSING", "lot_id": lot_id},
        )
    return {
        "lot": lot,
        "analyses": analyses,
        "cost_per_kg": cost_per_kg,
        "cost_currency": currency,
        "price": price,
    }


async def fetch_workspace_sync_snapshot(*, tenant_id: str) -> dict[str, Any]:
    """Fetch a bounded, tenant-scoped cloud snapshot for offline-first client hydration."""
    tenant = str(UUID(tenant_id))
    url, key = _admin_config()
    headers = _admin_headers(key)
    page_size = 500
    max_rows_per_table = 10000

    async def fetch_pages(client: httpx.AsyncClient, table: str, select: str, order: str) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        offset = 0
        while True:
            params = {
                "select": select,
                "tenant_id": f"eq.{tenant}",
                "order": order,
                "limit": str(page_size),
                "offset": str(offset),
            }
            response = await client.get(f"{url}/rest/v1/{table}", params=params, headers=headers)
            if response.status_code >= 400:
                raise HTTPException(
                    status_code=503,
                    detail=f"Workspace sync snapshot could not read {table}.",
                )
            page = response.json()
            if not isinstance(page, list):
                raise HTTPException(status_code=503, detail=f"Workspace sync snapshot returned invalid {table} data.")
            if len(rows) + len(page) > max_rows_per_table:
                raise HTTPException(
                    status_code=413,
                    detail=f"Workspace sync snapshot exceeds the {max_rows_per_table}-row safety limit for {table}.",
                )
            rows.extend(page)
            if len(page) < page_size:
                return rows
            offset += len(page)

    async with httpx.AsyncClient(timeout=30.0) as client:
        lots, analyses, prices, drafts = await asyncio.gather(
            fetch_pages(
                client,
                "ingredient_lots",
                "lot_id,tenant_id,ingredient_id,supplier_name,lot_code,origin_country,sample_id,dry_matter_fraction,coa_document_ref,status,record_version,created_at,updated_at,deleted_at,coa_review_status",
                "lot_id.asc",
            ),
            fetch_pages(
                client,
                "ingredient_analyses",
                "analysis_id,tenant_id,lot_id,nutrient_id,value,unit,basis,digestibility_system,energy_system,method,lab_name,uncertainty,sample_date,created_at,review_status,reviewed_by,reviewed_at,superseded_at",
                "analysis_id.asc",
            ),
            fetch_pages(
                client,
                "ingredient_lot_prices",
                "price_id,tenant_id,lot_id,operation_id,price_per_kg_as_fed,currency,valid_from,valid_until,price_source,created_at",
                "price_id.asc",
            ),
            fetch_pages(
                client,
                "ration_drafts",
                "draft_id,tenant_id,draft_name,strain_profile_id,profile_version_id,age_day,sex_basis,phase_code,target_market_weight_g,payload,record_version,created_at,updated_at,deleted_at",
                "draft_id.asc",
            ),
        )
        catalog_response = await client.get(
            f"{url}/rest/v1/ingredient_catalog",
            params={"select": "ingredient_id,canonical_name", "order": "ingredient_id.asc"},
            headers=headers,
        )
        if catalog_response.status_code >= 400:
            raise HTTPException(status_code=503, detail="Ingredient catalogue could not be loaded for workspace sync.")
        catalog = catalog_response.json()
        if not isinstance(catalog, list):
            raise HTTPException(status_code=503, detail="Ingredient catalogue response is invalid.")

    return {
        "tenant_id": tenant,
        "lots": lots,
        "analyses": analyses,
        "prices": prices,
        "drafts": drafts,
        "catalog": catalog,
    }


async def create_feed_mill_site(
    *, tenant_id: str, actor_user_id: str, site_code: str, site_name: str,
    operation_id: str, timezone_name: str = "Asia/Tehran",
) -> dict[str, Any]:
    code = site_code.strip()
    name = site_name.strip()
    if not re.fullmatch(r"[A-Z0-9_-]{1,32}", code):
        raise HTTPException(status_code=422, detail="Site code must use 1-32 uppercase letters, digits, underscore or hyphen.")
    if not 2 <= len(name) <= 120:
        raise HTTPException(status_code=422, detail="Site name must contain 2-120 characters.")
    result = await _rpc("adineh_create_inventory_site", {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_site_code": code,
        "p_site_name": name,
        "p_operation_id": str(UUID(operation_id)),
        "p_timezone": timezone_name,
    })
    if not isinstance(result, dict) or not result.get("site_id"):
        raise HTTPException(status_code=503, detail="Inventory site creation returned an invalid response.")
    return result

async def fetch_feed_mill_sites(*, tenant_id: str) -> list[dict[str, Any]]:
    tenant = str(UUID(tenant_id))
    url, key = _admin_config()
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(
            f"{url}/rest/v1/inventory_sites",
            params={
                "select": "site_id,tenant_id,site_code,site_name,timezone,status,created_at,record_version",
                "tenant_id": f"eq.{tenant}",
                "status": "eq.active",
                "deleted_at": "is.null",
                "order": "site_name.asc,site_id.asc",
            },
            headers=_admin_headers(key),
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=503, detail="Inventory sites could not be loaded.")
    rows = response.json()
    if not isinstance(rows, list):
        raise HTTPException(status_code=503, detail="Inventory site response is invalid.")
    return rows


async def fetch_inventory_lots(
    *, tenant_id: str, ingredient_id: str | None = None, limit: int = 200,
) -> list[dict[str, Any]]:
    """List tenant-owned inventory lots without inferring stock balances or variant identity."""
    tenant = str(UUID(tenant_id))
    if not 1 <= int(limit) <= 500:
        raise HTTPException(status_code=422, detail="Inventory lot page size must be between 1 and 500.")
    params: dict[str, str] = {
        "select": "lot_id,tenant_id,ingredient_id,lot_code,status,coa_review_status,received_date,expiry_date,variant_id,deleted_at",
        "tenant_id": f"eq.{tenant}",
        "deleted_at": "is.null",
        "order": "expiry_date.asc.nullslast,received_date.asc.nullslast,lot_id.asc",
        "limit": str(int(limit)),
    }
    if ingredient_id is not None:
        normalized = ingredient_id.strip()
        if not normalized or len(normalized) > 100:
            raise HTTPException(status_code=422, detail="Ingredient ID filter is invalid.")
        params["ingredient_id"] = f"eq.{normalized}"
    url, key = _admin_config()
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(
            f"{url}/rest/v1/ingredient_lots",
            params=params,
            headers=_admin_headers(key),
        )
    if response.status_code >= 400:
        body = response.text.lower()
        if "variant_id" in body and ("does not exist" in body or "schema cache" in body):
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "LIVE_DATABASE_VARIANT_MIGRATION_REQUIRED",
                    "message": "Inventory lot listing with variant identity is unavailable until the reviewed variant-registry migration is applied.",
                    "production_eligible": False,
                },
            )
        raise HTTPException(status_code=503, detail="Inventory lots could not be loaded.")
    rows = response.json()
    if not isinstance(rows, list):
        raise HTTPException(status_code=503, detail="Inventory lot response is invalid.")
    for row in rows:
        if not isinstance(row, dict) or row.get("tenant_id") != tenant:
            raise HTTPException(status_code=503, detail="Inventory lot response violated tenant scoping.")
    return rows


async def record_inventory_movement(
    *, tenant_id: str, actor_user_id: str, site_id: str, lot_id: str,
    movement_type: str, quantity_kg: float, operation_id: str,
    reference_type: str | None = None, reference_id: str | None = None,
    occurred_at: str | None = None, metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if movement_type not in {"RECEIPT", "ADJUSTMENT_IN", "ADJUSTMENT_OUT"}:
        raise HTTPException(status_code=422, detail="Unsupported inventory movement type.")
    if isinstance(quantity_kg, bool) or not isinstance(quantity_kg, (int, float)) or not math.isfinite(quantity_kg) or quantity_kg <= 0:
        raise HTTPException(status_code=422, detail="Inventory quantity must be finite and positive.")
    if metadata:
        raise HTTPException(status_code=422, detail="The live inventory RPC does not accept structured metadata; refusing to discard it.")
    result = await _rpc("adineh_record_inventory_movement", {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_site_id": str(UUID(site_id)),
        "p_lot_id": str(UUID(lot_id)),
        "p_movement_type": movement_type.lower(),
        "p_quantity_kg": float(quantity_kg),
        "p_operation_id": str(UUID(operation_id)),
        "p_reference_type": reference_type,
        "p_reference_id": None if reference_id is None else str(UUID(reference_id)),
        "p_notes": None,
        "p_occurred_at": occurred_at,
    })
    if not isinstance(result, dict) or not result.get("movement_id"):
        raise HTTPException(status_code=503, detail="Inventory movement was not durably recorded.")
    return {"status": "RECORDED", **result}

async def reserve_inventory_lot(
    *, tenant_id: str, actor_user_id: str, site_id: str, lot_id: str,
    quantity_kg: float, operation_id: str, reference_type: str = "manual",
    reference_id: str | None = None, expires_at: str | None = None,
) -> dict[str, Any]:
    if isinstance(quantity_kg, bool) or not isinstance(quantity_kg, (int, float)) or not math.isfinite(quantity_kg) or quantity_kg <= 0:
        raise HTTPException(status_code=422, detail="Reservation quantity must be finite and positive.")
    result = await _rpc("adineh_reserve_inventory_stock", {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_site_id": str(UUID(site_id)),
        "p_lot_id": str(UUID(lot_id)),
        "p_quantity_kg": float(quantity_kg),
        "p_operation_id": str(UUID(operation_id)),
        "p_reference_type": reference_type,
        "p_reference_id": None if reference_id is None else str(UUID(reference_id)),
        "p_expires_at": expires_at,
    })
    if not isinstance(result, dict) or not result.get("reservation_id"):
        raise HTTPException(status_code=503, detail="Single-lot inventory reservation returned an invalid response.")
    return {"status": "RESERVED", **result}

async def reserve_inventory_fefo(
    *, tenant_id: str, actor_user_id: str, site_id: str, ingredient_id: str,
    variant_id: str | None, quantity_kg: float, operation_id: str,
    reference_type: str = "manual", reference_id: str | None = None,
    expires_at: str | None = None,
) -> dict[str, Any]:
    if not variant_id:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "VARIANT_ID_REQUIRED",
                "message": "FEFO reservation requires an explicitly verified ingredient variant.",
                "production_eligible": False,
            },
        )
    if isinstance(quantity_kg, bool) or not isinstance(quantity_kg, (int, float)) or not math.isfinite(quantity_kg) or quantity_kg <= 0:
        raise HTTPException(status_code=422, detail="Reservation quantity must be finite and positive.")
    try:
        variant_uuid = str(UUID(variant_id))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="A valid ingredient variant UUID is required.") from exc
    if expires_at is not None:
        try:
            expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Reservation expiry timestamp is invalid.") from exc
        if expiry.tzinfo is None or expiry <= datetime.now(timezone.utc):
            raise HTTPException(status_code=422, detail="Reservation expiry must be timezone-aware and in the future.")
    result = await _rpc("adineh_reserve_inventory_fefo_batch", {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_site_id": str(UUID(site_id)),
        "p_ingredient_id": ingredient_id,
        "p_variant_id": variant_uuid,
        "p_quantity_kg": float(quantity_kg),
        "p_operation_id": str(UUID(operation_id)),
        "p_reference_type": reference_type,
        "p_reference_id": None if reference_id is None else str(UUID(reference_id)),
        "p_expires_at": expires_at,
    })
    if (
        not isinstance(result, dict)
        or not isinstance(result.get("batch"), dict)
        or not result.get("batch", {}).get("batch_id")
        or not isinstance(result.get("allocations"), list)
        or not result["allocations"]
    ):
        raise HTTPException(status_code=503, detail="Atomic FEFO batch reservation returned an invalid response.")
    allocated = sum(float(row.get("quantity_kg", 0)) for row in result["allocations"])
    if not math.isfinite(allocated) or abs(allocated - float(quantity_kg)) > 0.000001:
        raise HTTPException(status_code=503, detail="Atomic FEFO batch allocation does not reconcile to the requested quantity.")
    return {
        "status": "RESERVED",
        "batch": result["batch"],
        "allocations": result["allocations"],
        "allocation_count": len(result["allocations"]),
        "idempotent_replay": bool(result.get("idempotent_replay", False)),
        "production_eligible": False,
    }

async def release_inventory_reservation(
    *, tenant_id: str, actor_user_id: str, reservation_id: str, operation_id: str,
) -> dict[str, Any]:
    result = await _rpc("adineh_release_inventory_reservation", {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_reservation_id": str(UUID(reservation_id)),
        "p_operation_id": str(UUID(operation_id)),
    })
    if not isinstance(result, dict) or not result.get("reservation_id"):
        raise HTTPException(status_code=503, detail="Inventory reservation release returned an invalid response.")
    return {"status": "RELEASED", **result}


async def consume_inventory_reservation(
    *, tenant_id: str, actor_user_id: str, reservation_id: str,
    consume_operation_id: str, occurred_at: str | None = None,
) -> dict[str, Any]:
    result = await _rpc("adineh_consume_inventory_reservation", {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_reservation_id": str(UUID(reservation_id)),
        "p_operation_id": str(UUID(consume_operation_id)),
        "p_occurred_at": occurred_at or datetime.now(timezone.utc).isoformat(),
    })
    if not isinstance(result, dict) or not isinstance(result.get("reservation"), dict) or not isinstance(result.get("movement"), dict):
        raise HTTPException(status_code=503, detail="Inventory consumption returned an invalid response.")
    return {"status": "CONSUMED", **result}

async def transition_inventory_reservation_batch(
    *, tenant_id: str, actor_user_id: str, batch_id: str, operation_id: str,
    action: str, occurred_at: str | None = None,
) -> dict[str, Any]:
    if action not in {"release", "consume"}:
        raise HTTPException(status_code=422, detail="Batch action must be release or consume.")
    result = await _rpc("adineh_transition_inventory_reservation_batch", {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_batch_id": str(UUID(batch_id)),
        "p_operation_id": str(UUID(operation_id)),
        "p_action": action,
        "p_occurred_at": occurred_at,
    })
    if (
        not isinstance(result, dict)
        or result.get("batch_id") != str(UUID(batch_id))
        or result.get("action") != action
        or not isinstance(result.get("transitioned_count"), int)
        or result["transitioned_count"] < 1
    ):
        raise HTTPException(status_code=503, detail="Atomic inventory batch transition returned an invalid response.")
    return {
        "status": "RELEASED" if action == "release" else "CONSUMED",
        **result,
        "production_eligible": False,
    }


async def fetch_inventory_stock_snapshot(
    *, tenant_id: str, site_id: str, ingredient_ids: list[str],
    variant_ids: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Build a tenant/site/variant-bound stock snapshot from the immutable inventory ledger.

    Only verified, COA-approved, non-expired lots are counted. The function never
    fabricates supplier lead time, safety stock, MOQ, pack size or supplier pricing.
    """
    tenant = str(UUID(tenant_id))
    site = str(UUID(site_id))
    if not ingredient_ids:
        raise HTTPException(status_code=422, detail="Tenant, site and ingredient IDs are required.")
    if len(ingredient_ids) != len(set(ingredient_ids)):
        raise HTTPException(status_code=422, detail="Unique ingredient IDs are required for an inventory snapshot.")
    if len(ingredient_ids) > 500 or any(
        not isinstance(item, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", item)
        for item in ingredient_ids
    ):
        raise HTTPException(status_code=422, detail="Ingredient IDs are invalid or exceed the snapshot limit.")
    requested_variants = variant_ids or {}
    if not isinstance(requested_variants, dict) or set(requested_variants) - set(ingredient_ids):
        raise HTTPException(status_code=422, detail="Variant selection contains an ingredient outside the production plan.")
    try:
        normalized_variants = {key: str(UUID(value)) for key, value in requested_variants.items()}
    except (ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(status_code=422, detail="Every selected ingredient variant must be a valid UUID.") from exc

    url, key = _admin_config()
    headers = {**_admin_headers(key), "Prefer": "count=exact"}
    now_utc = datetime.now(timezone.utc)
    now_text = now_utc.isoformat()
    in_ingredients = "in.(" + ",".join(ingredient_ids) + ")"

    def require_complete(response: Any, rows: Any, label: str) -> list[dict[str, Any]]:
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise HTTPException(status_code=503, detail=f"{label} response is invalid.")
        content_range = getattr(response, "headers", {}).get("content-range")
        if isinstance(content_range, str) and "/" in content_range:
            total_text = content_range.rsplit("/", 1)[1]
            if total_text.isdigit() and int(total_text) > len(rows):
                raise HTTPException(
                    status_code=409,
                    detail={
                        "code": "INVENTORY_SNAPSHOT_PAGE_TRUNCATED",
                        "table": label,
                        "returned_rows": len(rows),
                        "total_rows": int(total_text),
                        "production_eligible": False,
                    },
                )
        return rows

    async with httpx.AsyncClient(timeout=25.0) as client:
        site_response = await client.get(
            f"{url}/rest/v1/inventory_sites",
            params={
                "select": "site_id,tenant_id,status,timezone,deleted_at",
                "tenant_id": f"eq.{tenant}",
                "site_id": f"eq.{site}",
                "status": "eq.active",
                "deleted_at": "is.null",
                "limit": "1",
            },
            headers=headers,
        )
        if site_response.status_code >= 400:
            raise HTTPException(status_code=503, detail="Inventory site could not be verified.")
        site_rows = require_complete(site_response, site_response.json(), "inventory_sites")
        if len(site_rows) != 1 or site_rows[0].get("tenant_id") != tenant:
            raise HTTPException(status_code=409, detail={"code": "INVENTORY_SITE_NOT_VERIFIED", "production_eligible": False})
        try:
            site_today = now_utc.astimezone(ZoneInfo(site_rows[0]["timezone"])).date()
        except (KeyError, TypeError, ValueError, ZoneInfoNotFoundError) as exc:
            raise HTTPException(status_code=409, detail={"code": "INVENTORY_SITE_TIMEZONE_INVALID"}) from exc

        variant_response = await client.get(
            f"{url}/rest/v1/ingredient_variants",
            params={
                "select": "variant_id,tenant_id,ingredient_id,approval_status,is_active",
                "tenant_id": f"eq.{tenant}",
                "ingredient_id": in_ingredients,
                "approval_status": "eq.approved",
                "is_active": "eq.true",
                "limit": "1000",
            },
            headers=headers,
        )
        if variant_response.status_code >= 400:
            body = variant_response.text.lower()
            if "ingredient_variants" in body and ("does not exist" in body or "schema cache" in body):
                raise HTTPException(status_code=409, detail={"code": "LIVE_DATABASE_VARIANT_MIGRATION_REQUIRED", "production_eligible": False})
            raise HTTPException(status_code=503, detail="Approved ingredient variants could not be loaded.")
        variant_rows = require_complete(variant_response, variant_response.json(), "ingredient_variants")
        variant_identity_values = []
        for row in variant_rows:
            try:
                variant_identity_values.append(str(UUID(row["variant_id"])))
            except (KeyError, ValueError, TypeError, AttributeError) as exc:
                raise HTTPException(status_code=503, detail="Ingredient variant identity is invalid.") from exc
        if len(variant_identity_values) != len(set(variant_identity_values)):
            raise HTTPException(status_code=503, detail="Ingredient variant response contains duplicate identities.")

        selected: dict[str, str] = {}
        for ingredient_id in ingredient_ids:
            matches = [
                row for row in variant_rows
                if row.get("tenant_id") == tenant
                and row.get("ingredient_id") == ingredient_id
                and row.get("approval_status") == "approved"
                and row.get("is_active") is True
            ]
            explicit = normalized_variants.get(ingredient_id)
            if explicit is not None:
                matches = [row for row in matches if row.get("variant_id") == explicit]
            if len(matches) != 1:
                code = "APPROVED_VARIANT_REQUIRED" if not matches else "VARIANT_SELECTION_REQUIRED"
                raise HTTPException(
                    status_code=409,
                    detail={
                        "code": code,
                        "ingredient_id": ingredient_id,
                        "approved_variant_count": len(matches),
                        "message": "Select exactly one active, independently approved ingredient variant.",
                        "production_eligible": False,
                    },
                )
            selected[ingredient_id] = str(UUID(matches[0]["variant_id"]))

        in_variants = "in.(" + ",".join(sorted(set(selected.values()))) + ")"
        lot_response = await client.get(
            f"{url}/rest/v1/ingredient_lots",
            params={
                "select": "lot_id,tenant_id,ingredient_id,lot_code,status,coa_review_status,received_date,expiry_date,variant_id,deleted_at",
                "tenant_id": f"eq.{tenant}",
                "ingredient_id": in_ingredients,
                "variant_id": in_variants,
                "status": "eq.verified",
                "coa_review_status": "eq.approved",
                "deleted_at": "is.null",
                "order": "expiry_date.asc.nullslast,received_date.asc.nullslast,lot_id.asc",
                "limit": "5000",
            },
            headers=headers,
        )
        if lot_response.status_code >= 400:
            raise HTTPException(status_code=503, detail="Verified ingredient lots could not be loaded.")
        lot_rows = require_complete(lot_response, lot_response.json(), "ingredient_lots")
        lot_ids = []
        for row in lot_rows:
            try:
                lot_ids.append(str(UUID(row["lot_id"])))
            except (KeyError, ValueError, TypeError, AttributeError) as exc:
                raise HTTPException(status_code=503, detail="Inventory lot identity is invalid.") from exc
        if len(lot_ids) != len(set(lot_ids)):
            raise HTTPException(status_code=503, detail="Inventory lot snapshot contains duplicate lot identities.")

        movement_rows: list[dict[str, Any]] = []
        reservation_rows: list[dict[str, Any]] = []
        if lot_ids:
            in_lots = "in.(" + ",".join(lot_ids) + ")"
            movement_response = await client.get(
                f"{url}/rest/v1/inventory_movements",
                params={
                    "select": "movement_id,tenant_id,site_id,lot_id,movement_type,quantity_kg,occurred_at",
                    "tenant_id": f"eq.{tenant}",
                    "site_id": f"eq.{site}",
                    "lot_id": in_lots,
                    "occurred_at": f"lte.{now_text}",
                    "order": "occurred_at.asc,movement_id.asc",
                    "limit": "10000",
                },
                headers=headers,
            )
            if movement_response.status_code >= 400:
                raise HTTPException(status_code=503, detail="Inventory movements could not be loaded.")
            movement_rows = require_complete(movement_response, movement_response.json(), "inventory_movements")
            movement_ids = []
            for row in movement_rows:
                try:
                    movement_ids.append(str(UUID(row["movement_id"])))
                except (KeyError, ValueError, TypeError, AttributeError) as exc:
                    raise HTTPException(status_code=503, detail="Inventory movement identity is invalid.") from exc
            if len(movement_ids) != len(set(movement_ids)):
                raise HTTPException(status_code=503, detail="Inventory movement response contains duplicate identities.")
            reservation_response = await client.get(
                f"{url}/rest/v1/inventory_reservations",
                params={
                    "select": "reservation_id,tenant_id,site_id,lot_id,quantity_kg,status,expires_at",
                    "tenant_id": f"eq.{tenant}",
                    "site_id": f"eq.{site}",
                    "lot_id": in_lots,
                    "status": "eq.reserved",
                    "or": f"(expires_at.is.null,expires_at.gt.{now_text})",
                    "limit": "10000",
                },
                headers=headers,
            )
            if reservation_response.status_code >= 400:
                raise HTTPException(status_code=503, detail="Active inventory reservations could not be loaded.")
            reservation_rows = require_complete(reservation_response, reservation_response.json(), "inventory_reservations")
            reservation_ids = []
            for row in reservation_rows:
                try:
                    reservation_ids.append(str(UUID(row["reservation_id"])))
                except (KeyError, ValueError, TypeError, AttributeError) as exc:
                    raise HTTPException(status_code=503, detail="Inventory reservation identity is invalid.") from exc
            if len(reservation_ids) != len(set(reservation_ids)):
                raise HTTPException(status_code=503, detail="Inventory reservation response contains duplicate identities.")

    inbound_types = {"receipt", "adjustment_in", "return"}
    outbound_types = {"adjustment_out", "consumption"}
    on_hand: dict[str, float] = {lot_id: 0.0 for lot_id in lot_ids}
    reserved: dict[str, float] = {lot_id: 0.0 for lot_id in lot_ids}
    for movement in movement_rows:
        if movement.get("tenant_id") != tenant or movement.get("site_id") != site or movement.get("lot_id") not in on_hand:
            raise HTTPException(status_code=503, detail="Inventory movement snapshot violated tenant/site/lot identity.")
        kind = movement.get("movement_type")
        if kind not in inbound_types | outbound_types:
            raise HTTPException(status_code=409, detail={"code": "UNSUPPORTED_INVENTORY_MOVEMENT", "movement_type": kind})
        try:
            quantity = float(movement.get("quantity_kg"))
        except (TypeError, ValueError, OverflowError) as exc:
            raise HTTPException(status_code=503, detail="Inventory movement quantity is invalid.") from exc
        if not math.isfinite(quantity) or quantity <= 0:
            raise HTTPException(status_code=503, detail="Inventory movement quantity is invalid.")
        on_hand[movement["lot_id"]] += quantity if kind in inbound_types else -quantity

    for reservation in reservation_rows:
        lot_id = reservation.get("lot_id")
        if reservation.get("tenant_id") != tenant or reservation.get("site_id") != site or lot_id not in reserved:
            raise HTTPException(status_code=503, detail="Reservation snapshot violated tenant/site/lot identity.")
        try:
            quantity = float(reservation.get("quantity_kg"))
        except (TypeError, ValueError, OverflowError) as exc:
            raise HTTPException(status_code=503, detail="Reservation quantity is invalid.") from exc
        if not math.isfinite(quantity) or quantity <= 0:
            raise HTTPException(status_code=503, detail="Reservation quantity is invalid.")
        reserved[lot_id] += quantity

    lots_by_ingredient: dict[str, list[dict[str, Any]]] = {item: [] for item in ingredient_ids}
    for lot in lot_rows:
        if (
            lot.get("tenant_id") != tenant
            or lot.get("ingredient_id") not in selected
            or lot.get("variant_id") != selected.get(lot.get("ingredient_id"))
            or lot.get("status") != "verified"
            or lot.get("coa_review_status") != "approved"
        ):
            raise HTTPException(status_code=503, detail="Verified lot snapshot violated approved variant identity.")
        lot_id = str(lot["lot_id"])
        try:
            received = date.fromisoformat(str(lot.get("received_date")))
            expires = date.fromisoformat(str(lot.get("expiry_date")))
        except (TypeError, ValueError) as exc:
            raise HTTPException(
                status_code=409,
                detail={"code": "LOT_DATE_EVIDENCE_REQUIRED", "lot_id": lot_id, "production_eligible": False},
            ) from exc
        if received > site_today or expires < received:
            raise HTTPException(status_code=409, detail={"code": "LOT_DATE_EVIDENCE_INVALID", "lot_id": lot_id})
        physical = on_hand.get(lot_id, 0.0)
        active_reserved = reserved.get(lot_id, 0.0)
        if physical < -1e-6 or active_reserved > physical + 1e-6:
            raise HTTPException(
                status_code=409,
                detail={"code": "INVENTORY_LEDGER_INCONSISTENT", "lot_id": lot_id, "production_eligible": False},
            )
        if expires < site_today:
            if active_reserved > 1e-6:
                raise HTTPException(status_code=409, detail={"code": "EXPIRED_LOT_HAS_ACTIVE_RESERVATION", "lot_id": lot_id})
            continue
        available = max(physical - active_reserved, 0.0)
        lots_by_ingredient[lot["ingredient_id"]].append({
            "lot_id": lot_id,
            "variant_id": selected[lot["ingredient_id"]],
            "quantity_kg": round(available, 6),
            "expires_on": expires.isoformat(),
            "received_on": received.isoformat(),
            "status": "verified",
        })

    snapshot_material: dict[str, Any] = {
        "tenant_id": tenant,
        "site_id": site,
        "checked_date": site_today.isoformat(),
        "variant_ids": selected,
        "lot_balances": lots_by_ingredient,
        "movements": movement_rows,
        "active_reservations": reservation_rows,
    }
    snapshot_hash = hashlib.sha256(
        json.dumps(snapshot_material, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    snapshot_version = int(now_utc.timestamp() * 1000)
    records: dict[str, dict[str, Any]] = {}
    for ingredient_id in ingredient_ids:
        lot_balances = lots_by_ingredient[ingredient_id]
        stock = round(sum(item["quantity_kg"] for item in lot_balances), 6)
        records[ingredient_id] = {
            "tenant_id": tenant,
            "site_id": site,
            "variant_id": selected[ingredient_id],
            "stock_kg": stock,
            "checked_date": site_today.isoformat(),
            "availability_status": "IN_STOCK" if stock > 1e-9 else "OUT_OF_STOCK",
            "snapshot_verified": True,
            "snapshot_hash": snapshot_hash,
            "snapshot_version": snapshot_version,
            "lot_balances": lot_balances,
            "procurement_settings_status": "MISSING",
        }
    return {
        "status": "STOCK_SNAPSHOT_VERIFIED",
        "tenant_id": tenant,
        "site_id": site,
        "checked_date": site_today.isoformat(),
        "snapshot_generated_at": now_text,
        "snapshot_hash": snapshot_hash,
        "snapshot_version": snapshot_version,
        "records": records,
        "purchase_recommendations_eligible": False,
        "production_eligible": False,
        "warnings": ["PROCUREMENT_SETTINGS_REQUIRED", "APPROVED_SUPPLIER_PRICE_REQUIRED"],
    }


async def fetch_ingredient_variants(*, tenant_id: str, ingredient_id: str | None = None) -> list[dict[str, Any]]:
    tenant = str(UUID(tenant_id))
    url, key = _admin_config()
    params: dict[str, str] = {
        "select": "variant_id,tenant_id,ingredient_id,variant_code,variant_name,specification,source_provenance,approval_status,is_active,created_by,reviewed_by,reviewed_at,reviewer_assigned_to,reviewer_assigned_by,reviewer_assigned_at,created_at,updated_at",
        "tenant_id": f"eq.{tenant}",
        "order": "ingredient_id.asc,variant_code.asc",
        "limit": "1000",
    }
    if ingredient_id is not None:
        if not ingredient_id.strip():
            raise HTTPException(status_code=422, detail="Ingredient ID cannot be blank.")
        params["ingredient_id"] = f"eq.{ingredient_id.strip()}"
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(
            f"{url}/rest/v1/ingredient_variants",
            params=params,
            headers=_admin_headers(key),
        )
    if response.status_code >= 400:
        body = response.text.lower()
        if "ingredient_variants" in body and ("does not exist" in body or "schema cache" in body):
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "LIVE_DATABASE_VARIANT_MIGRATION_REQUIRED",
                    "message": "Ingredient variant registry is not available until the reviewed variant-registry migration is applied.",
                    "production_eligible": False,
                },
            )
        raise HTTPException(status_code=503, detail="Ingredient variants could not be loaded.")
    rows = response.json()
    if not isinstance(rows, list):
        raise HTTPException(status_code=503, detail="Ingredient variant response is invalid.")
    return rows


async def create_ingredient_variant(
    *, tenant_id: str, actor_user_id: str, operation_id: str, ingredient_id: str,
    variant_code: str, variant_name: str, specification: dict[str, Any],
    source_provenance: dict[str, Any],
) -> dict[str, Any]:
    result = await _rpc("adineh_create_ingredient_variant", {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_operation_id": str(UUID(operation_id)),
        "p_ingredient_id": ingredient_id,
        "p_variant_code": variant_code,
        "p_variant_name": variant_name,
        "p_specification": specification,
        "p_source_provenance": source_provenance,
    })
    if not isinstance(result, dict) or not isinstance(result.get("variant"), dict):
        raise HTTPException(status_code=503, detail="Ingredient variant creation returned an invalid response.")
    return result


async def review_ingredient_variant(
    *, tenant_id: str, actor_user_id: str, variant_id: str, operation_id: str,
    decision: str, review_note: str,
) -> dict[str, Any]:
    result = await _rpc("adineh_review_ingredient_variant", {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_variant_id": str(UUID(variant_id)),
        "p_operation_id": str(UUID(operation_id)),
        "p_decision": decision,
        "p_review_note": review_note,
    })
    if not isinstance(result, dict) or not isinstance(result.get("variant"), dict):
        raise HTTPException(status_code=503, detail="Ingredient variant review returned an invalid response.")
    return result


async def bind_ingredient_lot_variant(
    *, tenant_id: str, actor_user_id: str, lot_id: str, variant_id: str,
    operation_id: str, binding_provenance: dict[str, Any],
) -> dict[str, Any]:
    result = await _rpc("adineh_bind_ingredient_lot_variant", {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_lot_id": str(UUID(lot_id)),
        "p_variant_id": str(UUID(variant_id)),
        "p_operation_id": str(UUID(operation_id)),
        "p_binding_provenance": binding_provenance,
    })
    if not isinstance(result, dict) or result.get("lot_id") != str(UUID(lot_id)) or result.get("variant_id") != str(UUID(variant_id)):
        raise HTTPException(status_code=503, detail="Ingredient lot variant binding returned an invalid response.")
    return result


async def update_ingredient_variant_draft(
    *, tenant_id: str, actor_user_id: str, variant_id: str, operation_id: str,
    variant_name: str, specification: dict[str, Any], source_provenance: dict[str, Any],
) -> dict[str, Any]:
    result = await _rpc("adineh_update_ingredient_variant_draft", {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_variant_id": str(UUID(variant_id)),
        "p_operation_id": str(UUID(operation_id)),
        "p_variant_name": variant_name,
        "p_specification": specification,
        "p_source_provenance": source_provenance,
    })
    if not isinstance(result, dict) or not isinstance(result.get("variant"), dict):
        raise HTTPException(status_code=503, detail="Ingredient variant update returned an invalid response.")
    return result


async def assign_ingredient_variant_reviewer(
    *, tenant_id: str, actor_user_id: str, variant_id: str, reviewer_user_id: str,
    operation_id: str, assignment_note: str,
) -> dict[str, Any]:
    result = await _rpc("adineh_assign_ingredient_variant_reviewer", {
        "p_tenant_id": str(UUID(tenant_id)),
        "p_actor_user_id": str(UUID(actor_user_id)),
        "p_variant_id": str(UUID(variant_id)),
        "p_reviewer_user_id": str(UUID(reviewer_user_id)),
        "p_operation_id": str(UUID(operation_id)),
        "p_assignment_note": assignment_note,
    })
    if not isinstance(result, dict) or not isinstance(result.get("variant"), dict):
        raise HTTPException(status_code=503, detail="Ingredient variant reviewer assignment returned an invalid response.")
    return result
