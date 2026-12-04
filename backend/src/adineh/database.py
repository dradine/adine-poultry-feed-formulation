from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

import httpx
from fastapi import HTTPException

from .provenance import sha256_snapshot


def _admin_config() -> tuple[str, str]:
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    if not url or not key:
        raise HTTPException(
            status_code=503,
            detail="Backend persistence is not configured; SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required.",
        )
    return url, key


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


async def fetch_requirement_profiles() -> list[dict[str, Any]]:
    url, key = _admin_config()
    params = {
        "select": (
            "requirement_profile_id,evidence_class,policy_label,approval_status,scope,priority,market_weight_min_g,market_weight_max_g,market_class,"
            "strain_profile_versions!inner(strain_profile_id,sex_basis,start_day,end_day),"
            "source_versions!inner(version_label,sha256,locator,approval_status,"
            "source_documents!inner(source_id)),"
            "requirement_values(nutrient_id,age_day_min,age_day_max,bw_g_min,bw_g_max,"
            "lower_value,target_value,upper_value,unit,basis,digestibility_system,energy_system,"
            "source_locator,phase_code,constraint_role,ratio_energy_nutrient_id,ratio_numerator_unit,ratio_denominator_unit)"
        ),
        "approval_status": "eq.approved",
        "source_versions.approval_status": "eq.approved",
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
            "approval_status": row["approval_status"],
            "priority": row.get("priority", 100),
            "strain_profile_id": strain.get("strain_profile_id"),
            "scope": scope,
            "source_id": source.get("source_id", "UNKNOWN_SOURCE"),
            "source_version": version.get("version_label", "UNKNOWN_VERSION"),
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
    lot_id: str,
    object_path: str,
    sha256: str,
    file_name: str,
    mime_type: str,
) -> dict[str, Any]:
    url, key = _admin_config()
    params = {
        "tenant_id": f"eq.{str(UUID(tenant_id))}",
        "lot_id": f"eq.{str(UUID(lot_id))}",
        "deleted_at": "is.null",
    }
    body = {
        "coa_document_ref": object_path,
        "coa_sha256": sha256.lower(),
        "coa_file_name": file_name,
        "coa_mime_type": mime_type,
        "coa_uploaded_at": datetime.now(timezone.utc).isoformat(),
        "coa_review_status": "pending",
    }
    headers = _admin_headers(key)
    headers["Prefer"] = "return=representation"
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.patch(
            f"{url}/rest/v1/ingredient_lots",
            params=params,
            json=body,
            headers=headers,
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=503, detail="COA metadata could not be attached to the lot")
    rows = response.json()
    if not rows:
        raise HTTPException(status_code=404, detail="Ingredient lot not found in this workspace")
    return rows[0]
