from __future__ import annotations

import logging
import os
import re
import unicodedata
from dataclasses import asdict, replace
from typing import Any
from pathlib import PurePosixPath
from uuid import UUID

import scipy
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse, Response
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .database import (
    apply_sync_batch,
    attach_coa_metadata,
    apply_ingredient_analysis_operation,
    review_ingredient_analysis,
    review_lot_coa,
    review_ingredient_lot,
    review_requirement_profile,
    review_ingredient_use_policy,
    create_ingredient_use_policy,
    fetch_ingredient_use_policy_review_queue,
    is_platform_source_reviewer,
    create_tenant_for_user,
    fetch_requirement_profiles,
    fetch_ingredient_reference_library,
    list_engine_runs,
    persist_engine_run,
    fetch_v1_1_lot_matrix_snapshot,
    fetch_workspace_sync_snapshot,
    record_ingredient_lot_price,
    fetch_ingredient_lot_price_history,
    fetch_engine_version,
    fetch_manual_ration_draft,
    create_inventory_site,
    record_inventory_movement,
    reserve_inventory_stock,
    release_inventory_reservation,
    consume_inventory_reservation,
    fetch_inventory_snapshot,
)
from .engine import analyze, formulate, request_snapshot_hash
from .engine_guard import preview_ingredient_use_policies, resolve_request_requirements
from .engine_v1_1_adapter import V11AdapterError, build_v1_1_lot_matrix_preview
from .engine_v163_adapter import V163AdapterError, formulate_v163_preview
from .manual_workbench import validate_reoptimization_parent
from .errors import AdinehError
from .provenance import sha256_snapshot
from .requirements import RequirementContext, resolve_requirements
from .nasem2026_preview import (
    preview_table14_1,
    preview_table14_2,
    preview_table14_3,
    preview_table14_5,
)
from .schemas import (
    FormulationRequest,
    RationAnalysisRequest,
    RequirementResolutionRequest,
    SyncBatchRequest,
    WorkspaceCreateRequest,
    CoaMetadataRequest,
    IngredientAnalysisSyncRequest,
    ReviewDecisionRequest,
    LotReviewRequest,
    CoaReviewRequest,
    SourceProfileReviewRequest,
    IngredientUsePolicyReviewRequest,
    IngredientUsePolicyCreateRequest,
    IngredientLotPriceCreateRequest,
    InventorySiteCreateRequest,
    InventoryMovementCreateRequest,
    InventoryReservationCreateRequest,
    InventoryReservationActionRequest,
)
from .security import (
    TenantPrincipal,
    require_tenant_context,
    verify_supabase_access_token,
)

async def _ensure_engine_version_registered(engine_id: str, semantic_version: str) -> dict[str, Any]:
    record = await fetch_engine_version(engine_id, semantic_version)
    if record is None:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "ENGINE_VERSION_NOT_REGISTERED",
                "engine_id": engine_id,
                "semantic_version": semantic_version,
                "message": "Engine version is not registered; apply the version-registry migration before enabling this route.",
            },
        )
    status = record.get("approval_status")
    if status not in {"test_passed", "approved"}:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "ENGINE_VERSION_NOT_RUNNABLE",
                "engine_id": engine_id,
                "semantic_version": semantic_version,
                "approval_status": status or "unknown",
                "message": "Engine version is blocked, retired, or has not passed its required test gate.",
            },
        )
    if not re.fullmatch(r"[0-9a-f]{40}", str(record.get("code_commit") or "").lower()):
        raise HTTPException(
            status_code=503,
            detail={
                "code": "ENGINE_VERSION_EVIDENCE_INCOMPLETE",
                "field": "code_commit",
                "message": "Engine registry entry lacks a valid immutable code commit.",
            },
        )
    if not re.fullmatch(r"[0-9a-f]{64}", str(record.get("test_report_hash") or "").lower()):
        raise HTTPException(
            status_code=503,
            detail={
                "code": "ENGINE_VERSION_EVIDENCE_INCOMPLETE",
                "field": "test_report_hash",
                "message": "Engine registry entry lacks a valid SHA-256 test-report hash.",
            },
        )
    return record


def _safe_coa_file_name(name: str) -> str:
    normalized = unicodedata.normalize("NFKD", name)
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", normalized)[-120:] or "coa.pdf"


logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("adineh.api")

app = FastAPI(
    title="Adineh Broiler Ration API",
    version=__version__,
    description=(
        "Source-aware ration analysis and continuous LP candidate generation. "
        "All saved runs are immutable; formula outputs remain candidate-only."
    ),
)

_allowed_origins = [
    item.strip() for item in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    if item.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Tenant-ID", "X-API-Key", "apikey"],
)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "service": "adineh-ration-api", "version": __version__}


@app.get("/v1/session/context", tags=["session"])
def session_context(principal: TenantPrincipal = Depends(require_tenant_context)):
    return {
        "user_id": principal.user_id,
        "tenant_id": principal.tenant_id,
        "role": principal.role,
        "auth_mode": principal.auth_mode,
    }


@app.post("/v1/workspaces", tags=["workspace"])
async def create_workspace(
    payload: WorkspaceCreateRequest,
    authorization: str | None = Header(default=None, alias="Authorization"),
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer access token is required")
    claims = verify_supabase_access_token(authorization[7:].strip())
    tenant_id = await create_tenant_for_user(str(claims["sub"]), payload.name)
    return {"tenant_id": tenant_id, "tenant_name": payload.name, "role": "owner"}


@app.get("/v1/requirements/profiles/review", tags=["requirements"])
async def list_source_profiles_for_review(
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if principal.role != "owner":
        raise HTTPException(status_code=403, detail="Only workspace owners may inspect the source review queue")
    profiles = await fetch_requirement_profiles(include_draft=True, include_blocked=True)
    visible = []
    for profile in profiles:
        visible.append({
            key: value for key, value in profile.items()
            if key != "values"
        })
    return {"profiles": visible, "can_review": await is_platform_source_reviewer(principal.user_id)}


@app.post("/v1/requirements/resolve", tags=["requirements"])
async def resolve_requirement_set(
    payload: RequirementResolutionRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    try:
        context = RequirementContext(
            strain_profile_id=payload.strain_profile_id,
            sex_basis=payload.sex_basis,
            age_day=payload.age_day,
            target_market_weight_g=payload.target_market_weight_g,
            live_weight_g=payload.live_weight_g,
            market_class=payload.market_class,
            early_developing=payload.early_developing,
            allow_nasem_fallback=payload.allow_nasem_fallback,
            proxy_acknowledged=payload.proxy_acknowledged,
            digestibility_preference=payload.digestibility_preference or (
                "SID" if payload.strain_profile_id in {"ROSS_308", "ROSS_308_AP", "ARBOR_ACRES_PLUS"}
                else "digestible" if payload.strain_profile_id in {"COBB500", "HUBBARD_EFFICIENCY_PLUS"}
                else None
            ),
            phase_code=payload.phase_code,
        )
        proxy_warning = None
        if payload.strain_profile_id == "ARIAN" and payload.proxy_acknowledged:
            context = replace(context, strain_profile_id="ROSS_308", allow_nasem_fallback=False)
            proxy_warning = (
                "ARIAN_PROXY_WARNING: no approved Arian-specific numeric profile was selected; "
                "the result uses an explicitly acknowledged Ross 308 proxy, not Arian-specific evidence."
            )

        profiles = await fetch_requirement_profiles(include_draft=True)
        breeder_profiles = [p for p in profiles if p["evidence_class"] == "breeder_recommendation"]
        nasem_profiles = [] if payload.strain_profile_id == "ARIAN" else [p for p in profiles if p["evidence_class"] == "NASEM_minimum"]
        result = resolve_requirements(
            context=context,
            required_nutrients=payload.required_nutrients,
            breeder_profiles=breeder_profiles,
            nasem_profiles=nasem_profiles,
        )
        warnings = list(result.warnings)
        if proxy_warning:
            warnings.append(proxy_warning)
        preview_pending = any(d.approval_status != "approved" or d.source_version_approval_status != "approved" or d.strain_profile_approval_status != "approved" for d in result.decisions)
        incomplete_coverage = any(d.coverage_status != "complete" for d in result.decisions)
        resolved_status = result.status
        if result.status.startswith("READY") and preview_pending:
            resolved_status = "DRAFT_SOURCE_MATCH"
        elif result.status.startswith("READY") and incomplete_coverage:
            resolved_status = "PARTIAL_PROFILE_NOT_RUNNABLE"
        source_gates_passed = (
            result.status.startswith("READY")
            and not preview_pending
            and not incomplete_coverage
        )
        ingredient_use_policies = await preview_ingredient_use_policies(context)
        decision_payloads = []
        for item in result.decisions:
            decision = asdict(item)
            decision["value_redacted"] = not source_gates_passed
            if not source_gates_passed:
                for numeric_field in ("value", "lower_value", "target_value", "upper_value"):
                    decision[numeric_field] = None
            decision_payloads.append(decision)
        return {
            "status": resolved_status,
            "preview_only": True,
            "source_gates_passed": source_gates_passed,
            "server_enforced_inclusion_policy": True,
            "ingredient_use_policies": ingredient_use_policies,
            "requested_strain_profile_id": payload.strain_profile_id,
            "resolved_strain_profile_id": context.strain_profile_id,
            "selection_policy": "breeder_first_then_scoped_nasem",
            "decisions": decision_payloads,
            "missing_nutrients": list(result.missing_nutrients),
            "ambiguous_nutrients": list(result.ambiguous_nutrients),
            "warnings": warnings,
            "profile_id": result.profile_id,
        }
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Requirement resolution failed")
        raise HTTPException(status_code=422, detail="Requirement profile resolution failed safely") from exc


def _run_nasem_preview(principal: TenantPrincipal, preview_fn, *args, **kwargs):
    if principal.role not in {"owner", "nutritionist"} and principal.auth_mode != "development_api_key":
        raise HTTPException(
            status_code=403,
            detail="NASEM source previews are restricted to workspace owners and nutritionists.",
        )
    try:
        return preview_fn(*args, **kwargs)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        logger.exception("NASEM 2026 research preview engine unavailable")
        raise HTTPException(
            status_code=503,
            detail="NASEM 2026 research preview is unavailable; no optimizer action was performed.",
        ) from exc


@app.get("/v1/research/nasem2026/table14-1", tags=["research"])
def nasem2026_table14_1_preview(
    age_day: int,
    sex: str,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """Cobb 500 early-developing daily source record; research preview only."""
    return _run_nasem_preview(principal, preview_table14_1, age_day, sex)


@app.get("/v1/research/nasem2026/table14-2", tags=["research"])
def nasem2026_table14_2_preview(
    amino_acid: str,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """Source-reported SID amino-acid ratio; research preview only."""
    return _run_nasem_preview(principal, preview_table14_2, amino_acid)


@app.get("/v1/research/nasem2026/table14-3", tags=["research"])
def nasem2026_table14_3_preview(
    amino_acid: str,
    body_weight_g: float,
    sex: str = "male",
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """Male Ross/Cobb research-dataset amino-acid value; no interpolation."""
    return _run_nasem_preview(principal, preview_table14_3, amino_acid, body_weight_g, sex)


@app.get("/v1/research/v1-1/lot-matrix-preview", tags=["research"])
async def v1_1_lot_matrix_preview(
    lot_id: UUID,
    strain_product_id: str,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """Tenant-scoped v1.1 lot-matrix preview; never invokes the optimizer."""
    if principal.role not in {"owner", "nutritionist"} and principal.auth_mode != "development_api_key":
        raise HTTPException(
            status_code=403,
            detail="v1.1 lot-matrix previews are restricted to workspace owners and nutritionists.",
        )
    if not principal.tenant_id:
        raise HTTPException(status_code=400, detail="A verified workspace is required.")
    snapshot = await fetch_v1_1_lot_matrix_snapshot(
        tenant_id=principal.tenant_id,
        lot_id=str(lot_id),
    )
    try:
        result = build_v1_1_lot_matrix_preview(
            snapshot["lot"],
            snapshot["analyses"],
            tenant_id=principal.tenant_id,
            strain_product_id=strain_product_id,
            cost_per_kg=snapshot["cost_per_kg"],
            cost_currency=snapshot["cost_currency"],
        )
    except V11AdapterError as exc:
        status_code = 503 if exc.code == "BLOCKED_V11_RUNTIME_UNAVAILABLE" else 422
        raise HTTPException(status_code=status_code, detail={"code": exc.code, "message": str(exc)}) from exc
    return {
        **result,
        "price": {
            "price_id": snapshot["price"].get("price_id"),
            "currency": snapshot["cost_currency"],
            "valid_from": snapshot["price"].get("valid_from"),
            "valid_until": snapshot["price"].get("valid_until"),
            "price_source": snapshot["price"].get("price_source"),
        },
        "policy_evaluation": "NOT_PERFORMED",
        "optimizer_connected": False,
        "production_eligible": False,
    }


@app.get("/v1/research/nasem2026/table14-5", tags=["research"])
def nasem2026_table14_5_preview(
    nutrient: str,
    body_weight_g: int,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """Empirical-minimum vitamin/mineral cells only; NRC guidance excluded."""
    return _run_nasem_preview(principal, preview_table14_5, nutrient, body_weight_g)


_ROLE_MATRIX = {
    "ingredient_lot": {"owner", "nutritionist", "lab_technician"},
    "flock": {"owner", "nutritionist", "farm_manager"},
    "feed_mill_constraint": {"owner", "nutritionist", "farm_manager"},
    "ration_draft": {"owner", "nutritionist"},
}
_ALLOWED_SYNC_FIELDS = {
    "ingredient_lot": {
        "ingredient_id", "supplier_name", "supplier_item_code", "lot_code",
        "origin_country", "sample_id", "dry_matter_fraction", "coa_document_ref",
    },
    "flock": {
        "profile_version_id", "flock_name", "placement_date", "sex_basis",
        "target_market_weight_g", "status",
    },
    "feed_mill_constraint": {
        "mill_name", "batch_size_kg", "min_inclusion_pct", "max_inclusion_pct",
        "max_ingredients", "constraint_version",
    },
    "ration_draft": {
        "draft_name", "strain_profile_id", "profile_version_id", "age_day",
        "sex_basis", "phase_code", "target_market_weight_g", "payload",
    },
}



@app.post("/v1/ingredients/lots/{lot_id}/price", tags=["ingredients"])
async def create_lot_price(
    lot_id: UUID,
    payload: IngredientLotPriceCreateRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if not principal.user_id or principal.role not in {"owner", "nutritionist", "farm_manager"}:
        raise HTTPException(status_code=403, detail="Role cannot record ingredient lot prices")
    return await record_ingredient_lot_price(
        tenant_id=principal.tenant_id,
        actor_user_id=principal.user_id,
        lot_id=str(lot_id),
        operation_id=str(payload.operation_id),
        price_per_kg_as_fed=payload.price_per_kg_as_fed,
        currency=payload.currency,
    )


@app.get("/v1/ingredients/lots/{lot_id}/price-history", tags=["ingredients"])
async def lot_price_history(
    lot_id: UUID,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    return {
        "tenant_id": principal.tenant_id,
        "lot_id": str(lot_id),
        "prices": await fetch_ingredient_lot_price_history(
            tenant_id=principal.tenant_id, lot_id=str(lot_id)
        ),
    }


@app.post("/v1/ingredients/lots/{lot_id}/coa", tags=["ingredients"])
async def register_lot_coa(
    lot_id: UUID,
    payload: CoaMetadataRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if not principal.tenant_id or not principal.user_id:
        raise HTTPException(status_code=401, detail="A verified workspace is required")
    if principal.role not in {"owner", "nutritionist", "lab_technician"}:
        raise HTTPException(status_code=403, detail="Role cannot register a COA")
    file_name = PurePosixPath(payload.file_name).name
    expected_path = f"{principal.tenant_id}/{lot_id}/{payload.sha256.lower()}_{_safe_coa_file_name(file_name)}"
    if (
        file_name != payload.file_name
        or "\\" in payload.file_name
        or payload.object_path != expected_path
    ):
        raise HTTPException(status_code=422, detail="COA object path must match tenant/lot/content-hash/file scope")
    row = await attach_coa_metadata(
        principal.tenant_id, principal.user_id, str(lot_id), payload.object_path,
        payload.sha256, payload.file_name, payload.mime_type,
    )
    return {
        "lot_id": str(lot_id),
        "coa_document_ref": row["coa_document_ref"],
        "sha256": row["coa_sha256"],
        "review_status": row["coa_review_status"],
        "status": "uploaded_pending_review",
    }




@app.get("/v1/ingredients/reference-library", tags=["ingredients"])
async def ingredient_reference_library(
    ingredient_id: str | None = None,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """Authenticated read access to global ingredient composition and literature inclusion data."""
    if ingredient_id is not None and not re.fullmatch(r"[A-Z0-9_]{2,64}", ingredient_id):
        raise HTTPException(status_code=422, detail="Invalid ingredient_id.")
    return await fetch_ingredient_reference_library(ingredient_id)


@app.post("/v1/ingredients/use-policies", tags=["ingredients"])
async def create_ingredient_use_policy_route(
    payload: IngredientUsePolicyCreateRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if not principal.user_id or principal.role != "owner" or not await is_platform_source_reviewer(principal.user_id):
        raise HTTPException(status_code=403, detail="Platform source reviewer with active owner membership is required.")
    return await create_ingredient_use_policy(
        tenant_id=principal.tenant_id,
        actor_user_id=principal.user_id,
        ingredient_id=payload.ingredient_id,
        policy_version=payload.policy_version,
        source_version_id=str(payload.source_version_id),
        scope=payload.scope,
        min_inclusion=payload.min_inclusion,
        max_inclusion=payload.max_inclusion,
        evidence_locator=payload.evidence_locator,
        policy_label=payload.policy_label,
        creation_note=payload.creation_note,
        supersedes_policy_id=str(payload.supersedes_policy_id) if payload.supersedes_policy_id else None,
    )


@app.get("/v1/ingredients/use-policies/review-queue", tags=["ingredients"])
async def ingredient_use_policy_review_queue(
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if not principal.user_id or principal.role != "owner" or not await is_platform_source_reviewer(principal.user_id):
        raise HTTPException(status_code=403, detail="Platform source reviewer with active owner membership is required.")
    return {"items": await fetch_ingredient_use_policy_review_queue()}


@app.post("/v1/ingredients/use-policies/{policy_id}/review", tags=["ingredients"])
async def review_ingredient_use_policy_route(
    policy_id: UUID,
    payload: IngredientUsePolicyReviewRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if not principal.user_id or principal.role != "owner" or not await is_platform_source_reviewer(principal.user_id):
        raise HTTPException(status_code=403, detail="Platform source reviewer with active owner membership is required.")
    return await review_ingredient_use_policy(
        tenant_id=principal.tenant_id,
        actor_user_id=principal.user_id,
        policy_id=str(policy_id),
        decision=payload.decision,
        review_note=payload.review_note,
    )


@app.post("/v1/requirements/profiles/{requirement_profile_id}/review", tags=["requirements"])
async def review_source_profile(
    requirement_profile_id: UUID,
    payload: SourceProfileReviewRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    return await review_requirement_profile(
        tenant_id=principal.tenant_id, actor_user_id=principal.user_id,
        requirement_profile_id=str(requirement_profile_id), decision=payload.decision,
        license_status=payload.license_status, review_note=payload.review_note,
    )


@app.post("/v1/sync/ingredient-analysis", tags=["sync"])
async def sync_ingredient_analysis(
    payload: IngredientAnalysisSyncRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    return await apply_ingredient_analysis_operation(
        tenant_id=principal.tenant_id,
        actor_user_id=principal.user_id,
        operation_id=str(payload.operation_id),
        analysis_id=str(payload.analysis_id),
        base_version=payload.base_version,
        payload=payload.payload.model_dump(mode="json"),
    )


@app.post("/v1/ingredients/lots/{lot_id}/analyses/{analysis_id}/review", tags=["ingredients"])
async def review_analysis(
    lot_id: UUID,
    analysis_id: UUID,
    payload: ReviewDecisionRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    return await review_ingredient_analysis(
        tenant_id=principal.tenant_id, actor_user_id=principal.user_id,
        lot_id=str(lot_id), analysis_id=str(analysis_id), decision=payload.decision,
        replace_existing=payload.replace_existing, review_note=payload.review_note,
    )


@app.post("/v1/ingredients/lots/{lot_id}/coa/review", tags=["ingredients"])
async def review_coa(
    lot_id: UUID,
    payload: CoaReviewRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    return await review_lot_coa(
        tenant_id=principal.tenant_id, actor_user_id=principal.user_id,
        lot_id=str(lot_id), decision=payload.decision, review_note=payload.review_note,
    )


@app.post("/v1/ingredients/lots/{lot_id}/review", tags=["ingredients"])
async def review_lot(
    lot_id: UUID,
    payload: LotReviewRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    return await review_ingredient_lot(
        tenant_id=principal.tenant_id, actor_user_id=principal.user_id,
        lot_id=str(lot_id), decision=payload.decision, review_note=payload.review_note,
    )


@app.get("/v1/sync/snapshot", tags=["sync"])
async def sync_snapshot(
    response: Response,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """Return a verified tenant-scoped cloud snapshot for offline client hydration."""
    if not principal.user_id or not principal.tenant_id:
        raise HTTPException(status_code=401, detail="A verified user and workspace are required for cloud sync")
    response.headers["Cache-Control"] = "no-store, private"
    return await fetch_workspace_sync_snapshot(tenant_id=principal.tenant_id)


@app.post("/v1/sync/batch", tags=["sync"])
async def sync_batch(
    payload: SyncBatchRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if not principal.user_id or not principal.tenant_id:
        raise HTTPException(status_code=401, detail="A verified user and workspace are required for cloud sync")
    prepared: list[dict[str, Any]] = []
    for operation in payload.operations:
        if operation.entity_type not in _ROLE_MATRIX or principal.role not in _ROLE_MATRIX[operation.entity_type]:
            raise HTTPException(status_code=403, detail=f"Role cannot write {operation.entity_type}")
        fields = set(operation.payload)
        unknown = fields - _ALLOWED_SYNC_FIELDS[operation.entity_type]
        if unknown:
            raise HTTPException(status_code=422, detail=f"Unsupported sync fields: {sorted(unknown)}")
        if operation.action == "delete":
            if operation.base_version < 1 or fields:
                raise HTTPException(status_code=422, detail="Delete requires a positive base_version and an empty payload")
        elif operation.base_version == 0:
            required = {
                "ingredient_lot": {"ingredient_id", "lot_code"},
                "flock": {"profile_version_id", "flock_name", "sex_basis"},
                "feed_mill_constraint": {"mill_name", "constraint_version"},
                "ration_draft": {"draft_name", "strain_profile_id", "age_day", "sex_basis", "phase_code"},
            }[operation.entity_type]
            if not required.issubset(fields):
                raise HTTPException(status_code=422, detail=f"Missing required fields: {sorted(required - fields)}")
        if operation.entity_type == "ingredient_lot" and "coa_document_ref" in operation.payload:
            ref = str(operation.payload["coa_document_ref"])
            if not ref.startswith(f"{principal.tenant_id}/"):
                raise HTTPException(status_code=422, detail="COA object path must be scoped to this workspace")
        prepared.append(operation.model_dump(mode="json"))
    try:
        result = await apply_sync_batch(principal.tenant_id, principal.user_id, prepared)
        return {"tenant_id": principal.tenant_id, "results": result}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Sync batch failed")
        raise HTTPException(status_code=503, detail="Sync batch failed; local operations remain pending") from exc


def _source_manifest(request: Any) -> list[dict[str, Any]]:
    sources: dict[tuple[str, str, str, str], dict[str, Any]] = {}

    def add(source: Any):
        if source is None:
            return
        item = source.model_dump(mode="json") if hasattr(source, "model_dump") else source
        key = (
            str(item.get("source_id", "")),
            str(item.get("source_version", "")),
            str(item.get("source_hash", "")),
            str(item.get("locator", "")),
        )
        sources[key] = item

    add(request.profile_provenance)
    for requirement in request.requirements:
        add(requirement.provenance)
    for ingredient in request.ingredients:
        add(ingredient.provenance)
        add(ingredient.cost_provenance)
        for nutrient in ingredient.nutrients.values():
            add(nutrient.provenance)
    return list(sources.values())


async def _persist_response(
    request: Any,
    result: dict[str, Any],
    principal: TenantPrincipal,
    *,
    engine_id: str,
    result_class: str,
    semantic_version: str | None = None,
):
    if not principal.user_id or not principal.tenant_id:
        result["persistence"] = {"persisted": False, "reason": "development_or_local_only"}
        return result

    candidate_payload = None
    if (
        result_class == "candidate_only"
        and result.get("status") == "CANDIDATE_NOT_APPROVED"
        and result.get("independent_validation", {}).get("valid") is True
        and result.get("rounded_validation", {}).get("valid") is True
        and all(ingredient.lot_id for ingredient in request.ingredients)
    ):
        final_inclusions = result.get("final_inclusions") or result.get("rounded_inclusions") or result["inclusions"]
        lines = []
        for ingredient in request.ingredients:
            fraction = final_inclusions.get(ingredient.ingredient_id)
            if fraction is None:
                continue
            lines.append({
                "ingredient_id": ingredient.ingredient_id,
                "lot_id": ingredient.lot_id,
                "inclusion_fraction": fraction,
            })
        candidate_core = {
            "source_snapshot_hash": request_snapshot_hash(request),
            "inclusions": final_inclusions,
            "lines": lines,
        }
        candidate_payload = {
            "formula_name": f"{request.strain_profile_id} / {request.phase_code} / {request.age_day}d",
            "cost_currency": result["currency"],
            "cost_per_kg_as_fed": result.get(
                "rounded_cost_per_kg_as_fed", result["cost_per_kg_as_fed"]
            ),
            "candidate_hash": sha256_snapshot(candidate_core),
            "validation_status": "valid",
            "final_inclusions": final_inclusions,
            "rounding_policy": result.get("rounding_policy"),
            "validation_report": {
                "independent": result.get("independent_validation"),
                "rounded": result.get("rounded_validation"),
                "warnings": result.get("warnings", []),
            },
            "release_blockers": [
                "Nutritionist approval is required.",
                "Feed-mill feasibility is not assessed.",
                "Local regulations and ingredient-lot verification must be checked.",
            ],
            "lines": lines,
        }


    if (
        result_class == "candidate_only"
        and result.get("status") == "CANDIDATE_NOT_APPROVED"
        and result.get("independent_validation", {}).get("valid") is True
        and result.get("rounded_validation", {}).get("valid") is True
        and not all(ingredient.lot_id for ingredient in request.ingredients)
    ):
        result["candidate_persistence_blocked_reason"] = (
            "Tenant-scoped verified ingredient lots are required to persist a formulation candidate."
        )
        result.setdefault("warnings", []).append(
            "فرمول از نظر محاسباتی معتبر است، اما تا اتصال محموله‌های تأییدشده مواد اولیه، به‌عنوان کاندیدای عملیاتی ذخیره نمی‌شود."
        )

    validation_snapshot = {
        "independent": result.get("independent_validation"),
        "rounded": result.get("rounded_validation"),
        "warnings": result.get("warnings", []),
        "status": result.get("status"),
    }
    try:
        persisted = await persist_engine_run(
            tenant_id=principal.tenant_id,
            actor_user_id=principal.user_id,
            engine_id=engine_id,
            semantic_version=semantic_version or __version__,
            source_snapshot_hash=request_snapshot_hash(request),
            input_snapshot=request.model_dump(mode="json"),
            output_snapshot=result,
            result_class=result_class,
            source_manifest=_source_manifest(request),
            validation_snapshot=validation_snapshot,
            solver_name=result.get("solver"),
            solver_version=scipy.__version__ if result.get("solver") else None,
            candidate=candidate_payload,
        )
        result["persistence"] = persisted
        return result
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Engine run persistence failed")
        raise HTTPException(status_code=503, detail="Engine result was not saved; no durable result was released") from exc


@app.post("/v1/rations/analyze", tags=["ration"])
async def analyze_ration(
    payload: RationAnalysisRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    try:
        engine_registry = await _ensure_engine_version_registered("ration_analysis", __version__)
        requirement_resolution = await resolve_request_requirements(payload, principal.tenant_id)
        result = analyze(payload)
        result["requirement_resolution"] = requirement_resolution
        result.update({
            "source_snapshot_hash": request_snapshot_hash(payload),
            "engine_version": __version__,
            "engine_registry": {
                "approval_status": engine_registry["approval_status"],
                "code_commit": engine_registry["code_commit"],
                "test_report_hash": engine_registry["test_report_hash"],
            },
            "tenant_id": principal.tenant_id,
        })
        return await _persist_response(payload, result, principal, engine_id="ration_analysis", result_class="analysis")
    except AdinehError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected analysis error")
        raise HTTPException(status_code=500, detail="Internal engine error") from exc


@app.post("/v1/rations/formulate", tags=["ration"])
async def formulate_ration(
    payload: FormulationRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    try:
        can_formulate = principal.role in {"owner", "nutritionist"} or (
            principal.role == "developer" and principal.auth_mode == "development_api_key"
            and os.getenv("APP_ENV", "production").lower() in {"development", "test"}
        )
        if not can_formulate:
            raise HTTPException(status_code=403, detail="Only owners and nutritionists may formulate rations.")
        reoptimization_parent = None
        if payload.source_manual_draft_id is not None:
            parent = await fetch_manual_ration_draft(
                tenant_id=principal.tenant_id,
                draft_id=str(payload.source_manual_draft_id),
            )
            reoptimization_parent = validate_reoptimization_parent(
                parent,
                tenant_id=principal.tenant_id,
                draft_id=str(payload.source_manual_draft_id),
                ingredient_lots={
                    ingredient.ingredient_id: str(ingredient.lot_id or "")
                    for ingredient in payload.ingredients
                },
                request_context={
                    "strain_profile_id": payload.strain_profile_id,
                    "age_day": payload.age_day,
                    "sex_basis": payload.sex_basis,
                    "phase_code": payload.phase_code,
                    "target_market_weight_g": payload.target_market_weight_g,
                    "market_class": payload.market_class,
                    "live_weight_g": payload.live_weight_g,
                    "early_developing": payload.early_developing,
                    "proxy_acknowledged": bool(payload.proxy_declaration and payload.proxy_declaration.user_acknowledgement),
                },
            )
        engine_registry = await _ensure_engine_version_registered("ration_lp", __version__)
        requirement_resolution = await resolve_request_requirements(payload, principal.tenant_id)
        result = formulate(payload)
        result["requirement_resolution"] = requirement_resolution
        result.update({
            "source_snapshot_hash": request_snapshot_hash(payload),
            "engine_version": __version__,
            "engine_registry": {
                "approval_status": engine_registry["approval_status"],
                "code_commit": engine_registry["code_commit"],
                "test_report_hash": engine_registry["test_report_hash"],
            },
            "tenant_id": principal.tenant_id,
            "reoptimization_parent": reoptimization_parent,
        })
        return await _persist_response(payload, result, principal, engine_id="ration_lp", result_class="candidate_only")
    except AdinehError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected formulation error")
        raise HTTPException(status_code=500, detail="Internal engine error") from exc


@app.post("/v1/rations/formulate/v1.6.3-preview", tags=["ration"])
async def formulate_ration_v163_preview(
    payload: FormulationRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """Isolated v1.6.3 candidate preview; never a production-release endpoint."""
    try:
        can_formulate = principal.role in {"owner", "nutritionist"} or (
            principal.role == "developer" and principal.auth_mode == "development_api_key"
            and os.getenv("APP_ENV", "production").lower() in {"development", "test"}
        )
        if not can_formulate:
            raise HTTPException(status_code=403, detail="Only owners and nutritionists may formulate rations.")
        engine_registry = await _ensure_engine_version_registered(
            "ration_lp_v163_preview",
            "1.6.3+adapter.1",
        )
        requirement_resolution = await resolve_request_requirements(payload, principal.tenant_id)
        result = formulate_v163_preview(payload)
        result["requirement_resolution"] = requirement_resolution
        result.update({
            "source_snapshot_hash": request_snapshot_hash(payload),
            "application_version": __version__,
            "engine_version": "1.6.3+adapter.1",
            "tenant_id": principal.tenant_id,
            "engine_id": "ration_lp_v163_preview",
            "engine_registry": {
                "approval_status": engine_registry["approval_status"],
                "code_commit": engine_registry["code_commit"],
                "test_report_hash": engine_registry["test_report_hash"],
            },
        })
        return await _persist_response(
            payload,
            result,
            principal,
            engine_id="ration_lp_v163_preview",
            result_class="candidate_only",
            semantic_version=result["engine_version"],
        )
    except V163AdapterError as exc:
        status_code = 503 if exc.code == "V163_RUNTIME_UNAVAILABLE" else 422
        raise HTTPException(
            status_code=status_code,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc
    except AdinehError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected v1.6.3 preview formulation error")
        raise HTTPException(status_code=500, detail="Internal v1.6.3 preview engine error") from exc




def _require_inventory_writer(principal: TenantPrincipal) -> tuple[str, str]:
    if principal.role not in {"owner", "nutritionist", "farm_manager"}:
        raise HTTPException(status_code=403, detail="Workspace role cannot write inventory.")
    if not principal.tenant_id or not principal.user_id:
        raise HTTPException(status_code=403, detail="A verified tenant user session is required for inventory writes.")
    return principal.tenant_id, principal.user_id


@app.get("/v1/inventory/snapshot", tags=["inventory"])
async def inventory_snapshot(
    site_id: UUID | None = None,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if not principal.tenant_id:
        raise HTTPException(status_code=400, detail="An active workspace is required.")
    return await fetch_inventory_snapshot(
        tenant_id=principal.tenant_id, site_id=str(site_id) if site_id else None,
    )


@app.post("/v1/inventory/sites", tags=["inventory"])
async def inventory_create_site(
    payload: InventorySiteCreateRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_id = _require_inventory_writer(principal)
    return await create_inventory_site(
        tenant_id=tenant_id, actor_user_id=actor_id, site_code=payload.site_code,
        site_name=payload.site_name, operation_id=str(payload.operation_id),
        timezone_name=payload.timezone,
    )


@app.post("/v1/inventory/movements", tags=["inventory"])
async def inventory_record_movement(
    payload: InventoryMovementCreateRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_id = _require_inventory_writer(principal)
    return await record_inventory_movement(
        tenant_id=tenant_id, actor_user_id=actor_id, site_id=str(payload.site_id),
        lot_id=str(payload.lot_id), movement_type=payload.movement_type,
        quantity_kg=payload.quantity_kg, operation_id=str(payload.operation_id),
        reference_type=payload.reference_type,
        reference_id=str(payload.reference_id) if payload.reference_id else None,
        notes=payload.notes,
        occurred_at=payload.occurred_at.isoformat() if payload.occurred_at else None,
    )


@app.post("/v1/inventory/reservations", tags=["inventory"])
async def inventory_reserve_stock(
    payload: InventoryReservationCreateRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_id = _require_inventory_writer(principal)
    return await reserve_inventory_stock(
        tenant_id=tenant_id, actor_user_id=actor_id, site_id=str(payload.site_id),
        lot_id=str(payload.lot_id), quantity_kg=payload.quantity_kg,
        operation_id=str(payload.operation_id), reference_type=payload.reference_type,
        reference_id=str(payload.reference_id) if payload.reference_id else None,
        expires_at=payload.expires_at.isoformat() if payload.expires_at else None,
    )


@app.post("/v1/inventory/reservations/{reservation_id}/release", tags=["inventory"])
async def inventory_release_reservation(
    reservation_id: UUID,
    payload: InventoryReservationActionRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_id = _require_inventory_writer(principal)
    return await release_inventory_reservation(
        tenant_id=tenant_id, actor_user_id=actor_id, reservation_id=str(reservation_id),
        operation_id=str(payload.operation_id),
    )


@app.post("/v1/inventory/reservations/{reservation_id}/consume", tags=["inventory"])
async def inventory_consume_reservation(
    reservation_id: UUID,
    payload: InventoryReservationActionRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_id = _require_inventory_writer(principal)
    return await consume_inventory_reservation(
        tenant_id=tenant_id, actor_user_id=actor_id, reservation_id=str(reservation_id),
        operation_id=str(payload.operation_id),
        occurred_at=payload.occurred_at.isoformat() if payload.occurred_at else None,
    )


@app.get("/v1/reports", tags=["reports"])
async def get_reports(principal: TenantPrincipal = Depends(require_tenant_context)):
    if not principal.tenant_id:
        return {"reports": [], "persistence": "local_only"}
    return {"reports": await list_engine_runs(principal.tenant_id)}


@app.exception_handler(Exception)
async def unexpected_exception_handler(request, exc):
    logger.exception("Unhandled request exception", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
