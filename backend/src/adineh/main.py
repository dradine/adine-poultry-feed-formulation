from __future__ import annotations

import csv
import logging
import math
import os
import re
import unicodedata
from datetime import date
from dataclasses import asdict, replace
from typing import Any
from pathlib import Path, PurePosixPath
from uuid import UUID
from types import SimpleNamespace

import scipy
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import JSONResponse, Response
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .database import (
    apply_sync_batch,
    attach_coa_metadata,
    check_database_connection,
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
    fetch_ingredient_use_policies,
    fetch_auto_ingredient_pool,
    list_engine_runs,
    persist_engine_run,
    fetch_v1_1_lot_matrix_snapshot,
    fetch_workspace_sync_snapshot,
    record_ingredient_lot_price,
    fetch_ingredient_lot_price_history,
    create_feed_mill_site,
    fetch_feed_mill_sites,
    fetch_inventory_lots,
    record_inventory_movement,
    reserve_inventory_fefo,
    reserve_inventory_lot,
    release_inventory_reservation,
    consume_inventory_reservation,
    transition_inventory_reservation_batch,
    fetch_ingredient_variants,
    create_ingredient_variant,
    review_ingredient_variant,
    bind_ingredient_lot_variant,
    update_ingredient_variant_draft,
    assign_ingredient_variant_reviewer,
    fetch_inventory_stock_snapshot,
)
from .research_bank import (
    get_iran_bank_summary,
    get_iran_bank_variants,
    get_iran_bank_sources,
    get_iran_bank_observations,
    get_iran_bank_records,
)
from .engine import analyze, formulate, request_snapshot_hash
from .rounding import round_inclusions_with_mass_balance
from .validation import independently_validate
from .engine_guard import (
    OPERATIONAL_STRAIN_PROFILE_IDS,
    preview_ingredient_use_policies,
    resolve_request_requirements,
    resolve_ingredient_use_policy_map,
    validate_formulation_coverage,
)
from .engine_v1_1_adapter import V11AdapterError, build_v1_1_lot_matrix_preview, validate_approved_lot_assay_cohort
from .engine_v163_adapter import (
    V163AdapterError,
    formulate_v163_preview,
    _runtime as _v163_runtime,
    _build_ingredients as _v163_build_ingredients,
    _build_constraints as _v163_build_constraints,
    _validate_active_metadata,
    _v163_validate,
)
from .errors import AdinehError
from .provenance import sha256_snapshot
from .requirements import (
    RequirementContext,
    profiles_for_exact_analysis,
    resolve_requirements,
    eligible_requirement_ids,
    validate_research_omitted_requirement_ids,
)
from .indian_river_analysis import analyze_indian_river_reference_formula
from adineh_v163 import indian_river
from adineh_v163.breeder_specs import BreederSpecError, BreederSpecResolver
from .nasem2026_preview import (
    preview_table14_1,
    preview_table14_2,
    preview_table14_3,
    preview_table14_5,
)
from .schemas import (
    FormulationRequest,
    AutoFormulationRequest,
    RationAnalysisRequest,
    RationAnalysisIngredient,
    NutrientValue,
    SourceProvenance,
    MultiScenarioFormulationRequest,
    ManualWorkbenchRequest,
    RequirementResolutionRequest,
    NativeStrainCataloguePreviewRequest,
    IndianRiverReferenceAnalysisRequest,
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
    FeedMillSiteCreateRequest,
    InventoryMovementRequest,
    InventoryReserveRequest,
    InventoryLotReserveRequest,
    InventoryOperationRequest,
    InventoryConsumeRequest,
    InventoryBatchTransitionRequest,
    InventoryStockProjectionRequest,
    IngredientVariantCreateRequest,
    IngredientVariantReviewRequest,
    IngredientLotVariantBindRequest,
    IngredientVariantDraftUpdateRequest,
    IngredientVariantReviewerAssignRequest,
    MultiBlendScenarioRequest,
    RobustScenarioRequest,
)
from .security import (
    TenantPrincipal,
    require_tenant_context,
    verify_supabase_access_token,
)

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
    """Liveness probe; does not depend on downstream services."""
    return {"status": "ok", "service": "adineh-ration-api", "version": __version__}


@app.get("/ready", tags=["system"])
async def readiness():
    """Readiness probe for the API's configured Supabase service-role connection."""
    await check_database_connection()
    return {
        "status": "ok",
        "service": "adineh-ration-api",
        "version": __version__,
        "dependencies": {"supabase": "ok"},
    }


@app.get("/v1/session/context", tags=["session"])
def session_context(principal: TenantPrincipal = Depends(require_tenant_context)):
    return {
        "user_id": principal.user_id,
        "tenant_id": principal.tenant_id,
        "role": principal.role,
        "auth_mode": principal.auth_mode,
    }


def _require_inventory_operator(principal: TenantPrincipal) -> tuple[str, str]:
    if principal.role not in {"owner", "nutritionist", "farm_manager"}:
        raise HTTPException(status_code=403, detail="Inventory operations require owner, nutritionist or farm-manager role.")
    if not principal.tenant_id or not principal.user_id:
        raise HTTPException(status_code=403, detail="A verified tenant member identity is required for inventory operations.")
    return principal.tenant_id, principal.user_id


@app.post("/v1/inventory/sites", tags=["inventory"])
async def create_inventory_site(
    payload: FeedMillSiteCreateRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_user_id = _require_inventory_operator(principal)
    return await create_feed_mill_site(
        tenant_id=tenant_id, actor_user_id=actor_user_id,
        site_code=payload.site_code, site_name=payload.site_name,
        operation_id=str(payload.operation_id), timezone_name=payload.timezone,
    )


@app.get("/v1/inventory/sites", tags=["inventory"])
async def list_inventory_sites(principal: TenantPrincipal = Depends(require_tenant_context)):
    if not principal.tenant_id:
        raise HTTPException(status_code=403, detail="A tenant context is required.")
    return {"sites": await fetch_feed_mill_sites(tenant_id=principal.tenant_id)}




@app.get("/v1/inventory/lots", tags=["inventory"])
async def list_inventory_lots(
    ingredient_id: str | None = None,
    limit: int = 200,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if not principal.tenant_id or not principal.user_id:
        raise HTTPException(status_code=403, detail="A verified tenant member identity is required.")
    return {"lots": await fetch_inventory_lots(
        tenant_id=principal.tenant_id, ingredient_id=ingredient_id, limit=limit
    )}


@app.get("/v1/inventory/variants", tags=["inventory"])
async def list_inventory_variants(
    ingredient_id: str | None = None,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if not principal.tenant_id or not principal.user_id:
        raise HTTPException(status_code=403, detail="A verified tenant member identity is required.")
    return {"variants": await fetch_ingredient_variants(
        tenant_id=principal.tenant_id, ingredient_id=ingredient_id
    )}


@app.post("/v1/inventory/variants", tags=["inventory"])
async def create_inventory_variant(
    payload: IngredientVariantCreateRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if principal.role not in {"owner", "nutritionist"} or not principal.tenant_id or not principal.user_id:
        raise HTTPException(status_code=403, detail="Variant authoring requires a verified tenant owner or nutritionist.")
    return await create_ingredient_variant(
        tenant_id=principal.tenant_id, actor_user_id=principal.user_id,
        operation_id=str(payload.operation_id), ingredient_id=payload.ingredient_id,
        variant_code=payload.variant_code, variant_name=payload.variant_name,
        specification=payload.specification,
        source_provenance=payload.source_provenance.model_dump(mode="json"),
    )




@app.post("/v1/inventory/variants/update-draft", tags=["inventory"])
async def update_inventory_variant_draft(
    payload: IngredientVariantDraftUpdateRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if principal.role not in {"owner", "nutritionist"} or not principal.tenant_id or not principal.user_id:
        raise HTTPException(status_code=403, detail="Variant draft editing requires a verified tenant owner or nutritionist.")
    return await update_ingredient_variant_draft(
        tenant_id=principal.tenant_id, actor_user_id=principal.user_id,
        variant_id=str(payload.variant_id), operation_id=str(payload.operation_id),
        variant_name=payload.variant_name, specification=payload.specification,
        source_provenance=payload.source_provenance.model_dump(mode="json"),
    )


@app.post("/v1/inventory/variants/assign-reviewer", tags=["inventory"])
async def assign_inventory_variant_reviewer(
    payload: IngredientVariantReviewerAssignRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if principal.role != "owner" or not principal.tenant_id or not principal.user_id:
        raise HTTPException(status_code=403, detail="Only a verified tenant owner may assign a variant reviewer.")
    return await assign_ingredient_variant_reviewer(
        tenant_id=principal.tenant_id, actor_user_id=principal.user_id,
        variant_id=str(payload.variant_id), reviewer_user_id=str(payload.reviewer_user_id),
        operation_id=str(payload.operation_id), assignment_note=payload.assignment_note,
    )


@app.post("/v1/inventory/variants/review", tags=["inventory"])
async def review_inventory_variant(
    payload: IngredientVariantReviewRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if principal.role not in {"owner", "nutritionist"} or not principal.tenant_id or not principal.user_id:
        raise HTTPException(status_code=403, detail="Variant review requires a verified tenant owner or nutritionist.")
    return await review_ingredient_variant(
        tenant_id=principal.tenant_id, actor_user_id=principal.user_id,
        variant_id=str(payload.variant_id), operation_id=str(payload.operation_id),
        decision=payload.decision, review_note=payload.review_note,
    )


@app.post("/v1/inventory/lots/bind-variant", tags=["inventory"])
async def bind_inventory_lot_variant(
    payload: IngredientLotVariantBindRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_user_id = _require_inventory_operator(principal)
    return await bind_ingredient_lot_variant(
        tenant_id=tenant_id, actor_user_id=actor_user_id,
        lot_id=str(payload.lot_id), variant_id=str(payload.variant_id),
        operation_id=str(payload.operation_id),
        binding_provenance=payload.binding_provenance.model_dump(mode="json"),
    )


@app.post("/v1/inventory/movements", tags=["inventory"])
async def create_inventory_movement(
    payload: InventoryMovementRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_user_id = _require_inventory_operator(principal)
    if payload.occurred_at is not None and payload.occurred_at.tzinfo is None:
        raise HTTPException(status_code=422, detail="Inventory movement timestamp must include a timezone.")
    return await record_inventory_movement(
        tenant_id=tenant_id, actor_user_id=actor_user_id,
        site_id=str(payload.site_id), lot_id=str(payload.lot_id),
        movement_type=payload.movement_type, quantity_kg=payload.quantity_kg,
        operation_id=str(payload.operation_id), reference_type=payload.reference_type,
        reference_id=None if payload.reference_id is None else str(payload.reference_id),
        occurred_at=None if payload.occurred_at is None else payload.occurred_at.isoformat(),
        metadata=payload.metadata,
    )


@app.post("/v1/inventory/reservations/lot", tags=["inventory"])
async def reserve_inventory_specific_lot(
    payload: InventoryLotReserveRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_user_id = _require_inventory_operator(principal)
    return await reserve_inventory_lot(
        tenant_id=tenant_id, actor_user_id=actor_user_id,
        site_id=str(payload.site_id), lot_id=str(payload.lot_id),
        quantity_kg=payload.quantity_kg, operation_id=str(payload.operation_id),
        reference_type=payload.reference_type,
        reference_id=None if payload.reference_id is None else str(payload.reference_id),
        expires_at=None if payload.expires_at is None else payload.expires_at.isoformat(),
    )

@app.post("/v1/inventory/reservations/fefo", tags=["inventory"])
async def reserve_inventory(
    payload: InventoryReserveRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_user_id = _require_inventory_operator(principal)
    if payload.variant_id is None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "VARIANT_ID_REQUIRED",
                "message": "رزرو FEFO به شناسه واریانت تأییدشده نیاز دارد؛ انتخاب صرفاً بر اساس شناسه ماده اولیه مجاز نیست.",
                "production_eligible": False,
            },
        )
    return await reserve_inventory_fefo(
        tenant_id=tenant_id, actor_user_id=actor_user_id,
        site_id=str(payload.site_id), ingredient_id=payload.ingredient_id,
        variant_id=str(payload.variant_id), quantity_kg=payload.quantity_kg,
        operation_id=str(payload.operation_id), reference_type=payload.reference_type,
        reference_id=None if payload.reference_id is None else str(payload.reference_id),
        expires_at=None if payload.expires_at is None else payload.expires_at.isoformat(),
    )


@app.post("/v1/inventory/reservations/release", tags=["inventory"])
async def release_inventory(
    payload: InventoryOperationRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_user_id = _require_inventory_operator(principal)
    return await release_inventory_reservation(
        tenant_id=tenant_id, actor_user_id=actor_user_id,
        reservation_id=str(payload.reservation_id), operation_id=str(payload.operation_id),
    )


@app.post("/v1/inventory/reservations/consume", tags=["inventory"])
async def consume_inventory(
    payload: InventoryConsumeRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_user_id = _require_inventory_operator(principal)
    return await consume_inventory_reservation(
        tenant_id=tenant_id, actor_user_id=actor_user_id,
        reservation_id=str(payload.reservation_id),
        consume_operation_id=str(payload.consume_operation_id),
    )


@app.post("/v1/inventory/reservation-batches/transition", tags=["inventory"])
async def transition_inventory_batch(
    payload: InventoryBatchTransitionRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_user_id = _require_inventory_operator(principal)
    return await transition_inventory_reservation_batch(
        tenant_id=tenant_id,
        actor_user_id=actor_user_id,
        batch_id=str(payload.batch_id),
        operation_id=str(payload.operation_id),
        action=payload.action,
    )


@app.post("/v1/inventory/stock-projection", tags=["inventory"])
async def inventory_stock_projection(
    payload: InventoryStockProjectionRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id, actor_user_id = _require_inventory_operator(principal)
    ingredient_ids = sorted({
        ingredient_id
        for formula in payload.formula_inclusions.values()
        for ingredient_id in formula
    })
    snapshot = await fetch_inventory_stock_snapshot(
        tenant_id=tenant_id,
        actor_user_id=actor_user_id,
        site_id=str(payload.site_id),
        ingredient_ids=ingredient_ids,
        variant_ids={key: str(value) for key, value in payload.variant_ids.items()},
    )
    snapshot_date = date.fromisoformat(snapshot["checked_date"])
    if payload.as_of_date is not None and payload.as_of_date != snapshot_date:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "HISTORICAL_STOCK_PROJECTION_UNSUPPORTED",
                "message": "Inventory projection currently uses the live site-local ledger snapshot; historical reservation state is not reconstructed.",
            },
        )
    daily_consumption: dict[str, float] = {ingredient_id: 0.0 for ingredient_id in ingredient_ids}
    for formula_id, inclusion in payload.formula_inclusions.items():
        daily_production = float(payload.daily_feed_production_kg[formula_id])
        for ingredient_id, fraction in inclusion.items():
            daily_consumption[ingredient_id] += float(fraction) * daily_production

    target_cover_days = payload.target_cover_days or payload.horizon_days
    projections: dict[str, dict[str, Any]] = {}
    for ingredient_id in ingredient_ids:
        record = snapshot["records"][ingredient_id]
        daily_use = daily_consumption[ingredient_id]
        available_stock = float(record["stock_kg"])
        days_cover = available_stock / daily_use if daily_use > 0 else None
        target_cover_stock = daily_use * target_cover_days
        target_cover_gap = max(target_cover_stock - available_stock, 0.0)
        if available_stock <= 1e-9:
            status = "OUT_OF_STOCK"
            stockout_day = 0
        elif days_cover is not None and days_cover <= payload.horizon_days:
            status = "STOCKOUT_WITHIN_HORIZON"
            stockout_day = max(1, math.ceil(days_cover))
        else:
            status = "COVERED_HORIZON"
            stockout_day = None
        projections[ingredient_id] = {
            "status": status,
            "variant_id": record["variant_id"],
            "available_stock_kg": available_stock,
            "daily_consumption_kg": daily_use,
            "days_of_cover": days_cover,
            "target_cover_days": target_cover_days,
            "target_cover_stock_kg": target_cover_stock,
            "target_cover_gap_kg": target_cover_gap,
            "projected_stockout_day": stockout_day,
            "purchase_recommendation_kg": None,
            "purchase_recommendation_status": "BLOCKED_PROCUREMENT_SETTINGS_REQUIRED",
            "lot_balances": record["lot_balances"],
        }

    return {
        **snapshot,
        "status": "STOCK_PROJECTION_READY",
        "projection_mode": "VERIFIED_STOCK_COVERAGE_ONLY",
        "as_of_date": snapshot_date.isoformat(),
        "horizon_days": payload.horizon_days,
        "target_cover_days": target_cover_days,
        "daily_consumption_kg": daily_consumption,
        "projections": projections,
        "purchase_recommendations_eligible": False,
        "production_eligible": False,
        "warnings": list(snapshot.get("warnings", [])) + [
            "LEAD_TIME_AND_SAFETY_STOCK_NOT_CONFIGURED",
            "APPROVED_SUPPLIER_PRICE_REQUIRED",
            "STOCK_COVERAGE_IS_NOT_A_PRODUCTION_RELEASE",
        ],
    }


def _require_ration_operator(principal: TenantPrincipal) -> str:
    if principal.role not in {"owner", "nutritionist"}:
        raise HTTPException(status_code=403, detail="Ration scenario operations require owner or nutritionist role.")
    if not principal.tenant_id or not principal.user_id:
        raise HTTPException(status_code=403, detail="A verified tenant member identity is required.")
    return principal.tenant_id


@app.post("/v1/multi-blend/scenario", tags=["formulation"])
async def multi_blend_scenario(
    payload: MultiBlendScenarioRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id = _require_ration_operator(principal)
    if os.getenv("APP_ENV", "").lower() != "development":
        raise HTTPException(status_code=403, detail="Client-supplied multi-blend scenarios are enabled only when APP_ENV=development.")
    try:
        from adineh_v163.multi_blend import BlendFormula, solve_multi_blend

        _formulation_error, VIngredient, NutrientConstraint, NutrientMeta, RatioConstraint, _solve, _validator = _v163_runtime()
        ingredient_models: dict[str, dict[str, Any]] = {}
        ingredient_runtime: dict[str, Any] = {}
        formulas = []
        for item in payload.formulas:
            request = item.formulation
            if request.requirement_policy != "synthetic":
                raise V163AdapterError("V163_SCENARIO_PROVENANCE_REQUIRED", "Multi-blend scenario API accepts only explicitly synthetic development fixtures.")
            built = _v163_build_ingredients(request, "SCENARIO", VIngredient, NutrientMeta)
            for source, runtime_item in zip(request.ingredients, built):
                identity = source.model_dump(mode="json")
                previous = ingredient_models.get(source.ingredient_id)
                if previous is not None and previous != identity:
                    raise V163AdapterError("MULTIBLEND_INGREDIENT_IDENTITY_CONFLICT", f"{source.ingredient_id}: ingredient data differs between formulas.")
                ingredient_models[source.ingredient_id] = identity
                ingredient_runtime[source.ingredient_id] = runtime_item
            constraints, ratios = _v163_build_constraints(request, NutrientConstraint, RatioConstraint)
            if not constraints:
                raise V163AdapterError("MULTIBLEND_NUTRIENT_CONSTRAINT_REQUIRED", f"{item.formula_id}: at least one absolute nutrient constraint is required.")
            formulas.append(BlendFormula(
                formula_id=item.formula_id,
                ingredient_ids=tuple(source.ingredient_id for source in request.ingredients),
                constraints=tuple(constraints),
                ratio_constraints=tuple(ratios),
                batch_kg=item.batch_kg,
                batches=item.batches,
            ))
        result = solve_multi_blend(
            list(ingredient_runtime.values()),
            formulas,
            stock_kg=payload.stock_kg,
            max_purchase_kg=payload.max_purchase_kg,
            max_cost_per_kg_by_formula=payload.max_cost_per_kg_by_formula,
            run_mode="SCENARIO",
        )
        return {
            **result,
            "engine_id": "multi_blend_v163_scenario",
            "tenant_id": tenant_id,
            "preview_only": True,
            "production_eligible": False,
            "warnings": list(result.get("warnings", [])) + ["Client-supplied scenario inputs are not a verified inventory, lot allocation, or production authorization."],
        }
    except HTTPException:
        raise
    except V163AdapterError as exc:
        raise HTTPException(status_code=422, detail={"code": exc.code, "message": str(exc)}) from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail={"code": "MULTIBLEND_SCENARIO_INVALID", "message": str(exc)}) from exc
    except Exception as exc:
        logger.exception("Multi-blend scenario failed safely")
        raise HTTPException(status_code=503, detail="Multi-blend scenario engine is unavailable.") from exc


@app.post("/v1/robust-formulation/scenario", tags=["formulation"])
async def robust_formulation_scenario(
    payload: RobustScenarioRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id = _require_ration_operator(principal)
    if os.getenv("APP_ENV", "").lower() != "development":
        raise HTTPException(status_code=403, detail="Client-supplied robust scenarios are enabled only when APP_ENV=development.")
    try:
        from adineh_v163.robust_formulation import NutrientInterval, solve_interval_robust

        request = payload.formulation
        if request.requirement_policy != "synthetic":
            raise V163AdapterError("V163_SCENARIO_PROVENANCE_REQUIRED", "Robust scenario API accepts only explicitly synthetic development fixtures.")
        _formulation_error, VIngredient, NutrientConstraint, NutrientMeta, RatioConstraint, _solve, _validator = _v163_runtime()
        ingredients = _v163_build_ingredients(request, "SCENARIO", VIngredient, NutrientMeta)
        constraints, ratios = _v163_build_constraints(request, NutrientConstraint, RatioConstraint)
        if not constraints:
            raise V163AdapterError("ROBUST_NUTRIENT_CONSTRAINT_REQUIRED", "At least one absolute nutrient constraint is required for robust formulation.")
        intervals = {}
        for item in payload.intervals:
            interval = NutrientInterval(
                ingredient_id=item.ingredient_id,
                nutrient_id=item.nutrient_id,
                lower_per_kg=item.lower_per_kg,
                upper_per_kg=item.upper_per_kg,
                unit=item.unit,
                basis=item.basis,
                system_id=item.system_id,
                scope_type=item.scope_type,
                interval_semantics=item.interval_semantics,
                method=item.method,
                replicate_n=item.replicate_n,
                sample_date=item.sample_date,
                source_id=item.source_id,
                source_locator=item.source_locator,
                status="SCENARIO",
                variant_id=item.variant_id,
                lot_id=item.lot_id,
            )
            intervals[(item.ingredient_id, item.nutrient_id)] = interval
        result = solve_interval_robust(
            ingredients,
            constraints,
            intervals,
            ratio_constraints=ratios,
            run_mode="SCENARIO",
            as_of_date=payload.as_of_date,
            max_cost_per_kg=payload.max_cost_per_kg,
        )
        return {
            **result,
            "engine_id": "robust_interval_v163_scenario",
            "tenant_id": tenant_id,
            "preview_only": True,
            "production_eligible": False,
            "warnings": list(result.get("warnings", [])) + ["Scenario intervals are user-supplied and are not approved same-lot COA hard bounds."],
        }
    except HTTPException:
        raise
    except V163AdapterError as exc:
        raise HTTPException(status_code=422, detail={"code": exc.code, "message": str(exc)}) from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail={"code": "ROBUST_SCENARIO_INVALID", "message": str(exc)}) from exc
    except Exception as exc:
        logger.exception("Robust formulation scenario failed safely")
        raise HTTPException(status_code=503, detail="Robust formulation scenario engine is unavailable.") from exc


@app.post("/v1/workspaces", tags=["workspace"])
async def create_workspace(
    payload: WorkspaceCreateRequest,
    authorization: str | None = Header(default=None, alias="Authorization"),
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer access token is required")
    claims = verify_supabase_access_token(authorization[7:].strip())
    logger.info("workspace_create_token_verified")
    try:
        logger.info("workspace_create_rpc_start")
        tenant_id = await create_tenant_for_user(str(claims["sub"]), payload.name)
    except HTTPException as exc:
        logger.error(
            "workspace_create_failed stage=tenant_rpc status=%s detail=%s",
            exc.status_code, str(exc.detail)[:240],
        )
        raise
    logger.info("workspace_create_succeeded")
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



@app.post("/v1/strain-catalogue/preview", tags=["requirements"])
async def preview_native_strain_catalogue(
    payload: NativeStrainCataloguePreviewRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """Read-only native breeder source preview. This route never feeds a solver."""
    if principal.role not in {"owner", "nutritionist"}:
        raise HTTPException(status_code=403, detail="Only owner or nutritionist may inspect native breeder source previews.")

    if payload.strain_profile_id == "INDIAN_RIVER":
        try:
            profile_code = indian_river.resolve_profile(
                payload.target_market_weight_kg,
                profile_code=payload.profile_code,
                profile_kind=payload.profile_kind,
            )
            phase = indian_river.resolve_phase(profile_code, payload.age_day)
            all_rows = indian_river.nutrient_rows(profile_code, phase["phase"])
        except (ValueError, KeyError) as exc:
            raise HTTPException(
                status_code=422,
                detail={"code": "INDIAN_RIVER_SOURCE_SCOPE_INVALID", "message": str(exc)},
            ) from exc

        requested = set(payload.nutrient_ids)
        selected_rows = [row for row in all_rows if not requested or row["nutrient_code"] in requested]
        found = {row["nutrient_code"] for row in selected_rows}
        missing = sorted(requested - found)
        ratio_loader = getattr(indian_river, "ideal_aa_ratio_rows", None)
        ratio_rows = ratio_loader(profile_code, payload.age_day) if callable(ratio_loader) else []
        gate = indian_river.release_guard(
            profile_code,
            payload.target_market_weight_kg,
            payload.age_day,
            approved_additional_finisher=False,
        )
        is_all_plant = profile_code == "IR_ALL_PLANT_1_7_TO_3_5KG"
        if is_all_plant:
            # The all-plant guide has its own complete five-phase AA ratio appendix;
            # standard-profile day-52 and Table 2 split blockers do not apply here.
            gate["issues"] = [
                issue for issue in gate["issues"]
                if issue not in {
                    "STANDARD_IDEAL_AA_RATIO_DAY_52_GAP",
                    "TABLE2_FINISHER2_RATIO_SPLIT_REQUIRES_REVIEW",
                }
            ]
            if gate["status"] == "BLOCKED" and not gate["issues"]:
                gate["status"] = "REVIEW_REQUIRED"
        source_id = "IR_NUTR_2022_AP" if is_all_plant else "IR_NUTR_2022_STD"
        source_url = (
            "https://aviagen.com/assets/Tech_Center/LIR_Broiler/IR-PlantProteinBasedBroilerNutritionSpecifications2022-EN.pdf"
            if is_all_plant else
            "https://aviagen.com/assets/Tech_Center/LIR_Broiler/IR-BroilerNutritionSpecifications2022-EN.pdf"
        )
        return {
            "status": "BLOCKED_SOURCE_QA" if gate["status"] == "BLOCKED" else "SOURCE_CATALOGUE_PREVIEW_ONLY",
            "strain_profile_id": "INDIAN_RIVER",
            "profile_code": profile_code,
            "profile_kind": payload.profile_kind,
            "target_market_weight_kg": payload.target_market_weight_kg,
            "age_day": payload.age_day,
            "phase": phase,
            "nutrient_rows": selected_rows,
            "ideal_aa_ratio_reference": ratio_rows,
            "missing_nutrients": missing,
            "source": {
                "source_id": source_id,
                "source_version": "2022",
                "source_hash": "0f33bf7eaf07863e7ff1ca72a34577a0bf71f3573371010c9cddb33e1c400910",
                "hash_scope": "normalized_extract",
                "source_locator": source_url,
                "supporting_guidance_version": "2025",
                "license_status": "unknown",
                "approval_status": "draft",
            },
            "source_metadata": indian_river.metadata(),
            "release_gate": gate,
            "warnings": [
                "Published values are source references, not default hard constraints; formulation policy and professional approval are still required.",
                "Added micronutrients are added amounts, not total natural plus supplemented feed content.",
                "The numeric specification is version 2022; 2025 supplement/handbook documents are separate supporting guidance.",
            ],
            "preview_only": True,
            "solver_eligible": False,
            "production_eligible": False,
            "proxy_applied": False,
        }

    if payload.source_table == "19":
        premix_path = (
            Path(__file__).resolve().parents[2]
            / "vendor/adineh_v163/package/core_engine/data/arian_single_stage_premix_1399.csv"
        )
        try:
            with premix_path.open(encoding="utf-8-sig", newline="") as handle:
                premix_rows = list(csv.DictReader(handle))
        except OSError as exc:
            raise HTTPException(
                status_code=503,
                detail={"code": "ARIAN_TABLE19_SOURCE_UNAVAILABLE", "message": "The separate Arian Table 19 source file could not be loaded."},
            ) from exc
        requested = set(payload.nutrient_ids)
        selected = [dict(row) for row in premix_rows if not requested or row["nutrient_id"] in requested]
        found = {row["nutrient_id"] for row in selected}
        missing = sorted(requested - found)
        for row in selected:
            row["parsed_value"] = float(row["value"])
            row["early_age_adjustment_applies"] = 1 <= payload.age_day <= 14
            row["multiplier_applied"] = False
        return {
            "status": "BLOCKED_MISSING_SOURCE_ROWS" if missing else "SOURCE_CATALOGUE_PREVIEW_ONLY",
            "strain_profile_id": "ARIAN_BROILER",
            "age_day": payload.age_day,
            "sex_basis": "NOT_SPECIFIED",
            "market_weight_class": "NOT_SPECIFIED",
            "source_table_filter": "19",
            "premix_mode": "SINGLE_STAGE_PREMIX_ALTERNATIVE",
            "nutrient_rows": selected,
            "missing_nutrients": missing,
            "source": {
                "source_id": "ARIAN_BROILER_GUIDE_1399",
                "source_version": "1399",
                "source_hash": "ad7986dcaad758a978c1ac1caf21b4e8676fb38d699fab746bb25f3606bfbbdd",
                "license_status": "unknown",
                "approval_status": "draft",
                "hash_scope": "source_document",
                "source_locator": "User-supplied Arian Broiler Rearing Guide 1399, printed p.47, Table 19.",
            },
            "warnings": [
                "Table 19 is a separate single-stage premix alternative; do not merge it with phase-specific Table 18.",
                "The source footnote states a +20% supplement-use multiplier for days 1-14; this preview reports the multiplier but does not apply it to values.",
                "Values are as-reported and are not solver-eligible or production-approved.",
            ],
            "preview_only": True,
            "solver_eligible": False,
            "production_eligible": False,
            "proxy_applied": False,
        }

    data_path = (
        Path(__file__).resolve().parents[2]
        / "vendor/adineh_v163/package/core_engine/data/breeder_nutrition_specs.csv"
    )
    try:
        resolver = BreederSpecResolver(data_path)
    except (OSError, BreederSpecError) as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "ARIAN_SOURCE_CATALOGUE_UNAVAILABLE", "message": "The version-locked Arian source catalogue could not be loaded."},
        ) from exc

    age_rows = [
        row for row in resolver.rows
        if row["strain_product_id"] == "ARIAN_BROILER"
        and row["market_weight_class"] == "NOT_SPECIFIED"
        and row["source_version"] == "1399"
        and str(row.get("age_min_day", "")).isdigit()
        and int(row["age_min_day"]) <= payload.age_day
        and (
            not str(row.get("age_max_day", "")).strip()
            or (str(row["age_max_day"]).isdigit() and payload.age_day <= int(row["age_max_day"]))
        )
        and (payload.source_table is None or row.get("source_table") == payload.source_table)
    ]
    requested = set(payload.nutrient_ids)
    if requested:
        age_rows = [row for row in age_rows if row["nutrient_id"] in requested]

    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in age_rows:
        grouped.setdefault(row["nutrient_id"], []).append(row)

    ambiguous = {
        nutrient: sorted({str(row.get("source_table", "")) for row in rows})
        for nutrient, rows in grouped.items()
        if len(rows) > 1
    }
    missing = sorted(requested - set(grouped))
    selected_rows = []
    for nutrient, rows in sorted(grouped.items()):
        if len(rows) != 1:
            continue
        row = dict(rows[0])
        try:
            parsed = resolver.parse_numeric_value(row["value"])
        except BreederSpecError as exc:
            raise HTTPException(
                status_code=422,
                detail={"code": "ARIAN_SOURCE_VALUE_INVALID", "nutrient_id": nutrient},
            ) from exc
        row["parsed_value"] = list(parsed) if isinstance(parsed, tuple) else parsed
        selected_rows.append(row)

    status = "BLOCKED_AMBIGUOUS_SOURCE" if ambiguous else (
        "BLOCKED_MISSING_SOURCE_ROWS" if missing else "SOURCE_CATALOGUE_PREVIEW_ONLY"
    )
    return {
        "status": status,
        "strain_profile_id": "ARIAN_BROILER",
        "age_day": payload.age_day,
        "sex_basis": "NOT_SPECIFIED",
        "market_weight_class": "NOT_SPECIFIED",
        "source_table_filter": payload.source_table,
        "nutrient_rows": selected_rows,
        "ambiguous_nutrients": ambiguous,
        "missing_nutrients": missing,
        "source": {
            "source_id": "ARIAN_BROILER_GUIDE_1399",
            "source_version": "1399",
            "source_hash": "ad7986dcaad758a978c1ac1caf21b4e8676fb38d699fab746bb25f3606bfbbdd",
            "license_status": "unknown",
            "approval_status": "draft",
            "hash_scope": "source_document",
            "source_locator": "User-supplied Arian Broiler Rearing Guide 1399, printed pages 44-47, Tables 15-18.",
        },
        "warnings": [
            "Arian energy is ME_UNSPECIFIED; do not relabel it as AME or AMEn.",
            "Arian digestible amino acids are DIGESTIBLE_UNSPECIFIED; do not relabel them as SID.",
            "Arian Table 16 ratios are references to digestible lysine and are not automatic solver constraints.",
            "Arian sex basis and market-weight class are not specified in the source; no sex or weight proxy is inferred.",
            "Arian values are native Arian source data; no Ross 308 proxy is applied.",
        ],
        "preview_only": True,
        "solver_eligible": False,
        "production_eligible": False,
        "proxy_applied": False,
    }

@app.post("/v1/requirements/resolve", tags=["requirements"])
async def resolve_requirement_set(
    payload: RequirementResolutionRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    try:
        # Keep catalogue identity separate from exact product identity. Generic
        # breeder tables must never silently become Ross 308/AP or Arbor Acres Plus.
        # Source-backed local adapters remain non-runnable until the same approval,
        # resolver, and independent LP/validator gates as seeded profiles are met.
        pending_profiles = {
            "INDIAN_RIVER": "Indian River source tables are present in the v1.6.3 package, but their independent profile/phase adapter is not yet connected to the operational requirement resolver and approval registry.",
            "ARIAN_BROILER": "Arian 1399 numeric tables are present in the v1.6.3 catalogue, but the native Arian profile is not yet connected to the operational requirement resolver. No Ross proxy is applied.",
            "ARIAN": "Legacy Arian selection can explicitly request a Ross 308 proxy; acknowledgement does not convert that proxy into Arian-specific evidence or production approval.",
            "COBB700": "Cobb 700 source specifications are present in the v1.6.3 catalogue, but the exact source-version profile is not yet loaded into the operational approval registry.",
            "HUBBARD_EDGE": "No exact, source-versioned Hubbard EDGE broiler nutrition specification is currently approved in the operational registry.",
            "HUBBARD_REDBRO": "Hubbard REDBRO is a distinct product; the located guide is parent-stock material, not an approved broiler nutrition specification.",
            "HUBBARD_MINI": "Hubbard MINI is a distinct product; the located guide scope is not verified as a broiler nutrition specification.",
            "COBB_MVx500": "Cobb MVx500 is a distinct genotype; Cobb500 nutrient specifications and growth research must not be inherited by alias.",
        }
        if payload.strain_profile_id in pending_profiles and not payload.include_research_preview_values:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "STRAIN_PROFILE_NOT_OPERATIONALLY_CONNECTED",
                    "message": pending_profiles[payload.strain_profile_id],
                    "strain_profile_id": payload.strain_profile_id,
                    "catalogue_status": (
                        "SOURCE_BACKED_PENDING_OPERATIONAL_CONNECTION"
                        if payload.strain_profile_id in {"INDIAN_RIVER", "ARIAN_BROILER", "COBB700"}
                        else "GENERIC_SOURCE_EXACT_PRODUCT_MAPPING_PENDING"
                        if payload.strain_profile_id in {"ROSS_BROILER_2022", "ROSS_308", "ARBOR_ACRES_PLUS"}
                        else "NO_EXACT_APPROVED_NUMERIC_PROFILE"
                    ),
                    "production_eligible": False,
                    "proxy_applied": False,
                },
            )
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
                "SID" if payload.strain_profile_id in {"ROSS_BROILER_2022", "ROSS_308", "ROSS_308_AP", "ROSS_708", "ARBOR_ACRES_BROILER_2022", "ARBOR_ACRES_PLUS", "ARBOR_ACRES_PLUS_S", "INDIAN_RIVER", "COBB_700"}
                else "digestible" if payload.strain_profile_id in {"COBB500", "COBB_800", "HUBBARD_EFFICIENCY_PLUS"}
                else None
            ),
        )
        proxy_warning = None
        if payload.strain_profile_id == "ARIAN" and payload.proxy_acknowledged:
            context = replace(context, strain_profile_id="ROSS_308", allow_nasem_fallback=False)
            proxy_warning = (
                "ARIAN_PROXY_WARNING: no approved Arian-specific numeric profile was selected; "
                "the result uses an explicitly acknowledged Ross 308 proxy, not Arian-specific evidence."
            )

        profiles = await fetch_requirement_profiles(include_draft=True)
        profiles = profiles_for_exact_analysis(context.strain_profile_id, profiles)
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
        if payload.strain_profile_id in pending_profiles and payload.include_research_preview_values:
            warnings.append(pending_profiles[payload.strain_profile_id])
        preview_pending = any(d.approval_status != "approved" or d.source_version_approval_status != "approved" or d.strain_profile_approval_status != "approved" for d in result.decisions)
        incomplete_coverage = any(d.coverage_status != "complete" for d in result.decisions)
        # Exact-formula analysis may proceed on an approved subset when the source
        # omits one or more requested nutrients. Those nutrients remain explicitly
        # listed as missing and are never imputed. Ambiguous source matches and
        # zero-decision results still fail closed.
        partial_missing_only = (
            result.status == "BLOCKED_MISSING_REQUIREMENTS"
            and bool(result.decisions)
            and bool(result.missing_nutrients)
            and not result.ambiguous_nutrients
        )
        analysis_resolution_available = result.status.startswith("READY") or partial_missing_only
        resolved_status = result.status
        pending_profile_selected = payload.strain_profile_id in pending_profiles or proxy_warning is not None
        if analysis_resolution_available and pending_profile_selected:
            resolved_status = "SOURCE_PROFILE_PENDING_OPERATIONAL_CONNECTION"
        elif analysis_resolution_available and preview_pending:
            resolved_status = "DRAFT_SOURCE_MATCH"
        elif analysis_resolution_available and (incomplete_coverage or result.missing_nutrients):
            resolved_status = "PARTIAL_PROFILE_ANALYSIS_ONLY"
        # Exact-formula analysis and production formulation have different coverage
        # requirements. An approved partial source may support a clearly labelled
        # analysis of the nutrients it actually covers; it must never unlock LP
        # candidate generation or be presented as a complete adequacy assessment.
        analysis_source_gates_passed = (
            analysis_resolution_available
            and not pending_profile_selected
            and not preview_pending
        )
        source_gates_passed = (
            analysis_source_gates_passed
            and not incomplete_coverage
            and not result.missing_nutrients
        )
        ingredient_use_policies = await preview_ingredient_use_policies(context)
        decision_payloads = []
        for item in result.decisions:
            decision = asdict(item)
            decision["value_redacted"] = not source_gates_passed and not payload.include_research_preview_values
            if not source_gates_passed and not payload.include_research_preview_values:
                for numeric_field in ("value", "lower_value", "target_value", "upper_value"):
                    decision[numeric_field] = None
            decision_payloads.append(decision)
        research_values_included = bool(payload.include_research_preview_values and preview_pending)
        if research_values_included:
            warnings.append(
                "اعداد نیازهای منبع پیش‌نویس/درحال‌بررسی فقط برای پیش‌نمایش پژوهشی آشکار شده‌اند؛ این مقادیر تأییدشده یا مجاز برای تولید نیستند."
            )
        return {
            "status": resolved_status,
            "preview_only": True,
            "source_gates_passed": source_gates_passed,
            "analysis_source_gates_passed": analysis_source_gates_passed,
            "analysis_coverage_status": "partial" if incomplete_coverage or result.missing_nutrients else "complete" if result.decisions else "unavailable",
            "research_preview_values_included": research_values_included,
            "production_eligible": False if research_values_included else source_gates_passed,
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


@app.get("/v1/research/iran-ingredient-bank/summary", tags=["research"])
async def iran_ingredient_bank_summary(
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """Authenticated, read-only inventory of the bundled Iranian research bank; never solver eligible."""
    return get_iran_bank_summary()


@app.get("/v1/research/iran-ingredient-bank/variants", tags=["research"])
async def iran_ingredient_bank_variants(
    ingredient_id: str | None = None,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if ingredient_id is not None and not re.fullmatch(r"[A-Z0-9_]{2,64}", ingredient_id):
        raise HTTPException(status_code=422, detail="Invalid ingredient_id.")
    return {"items": get_iran_bank_variants(ingredient_id=ingredient_id), "solver_eligible": False, "production_eligible": False}


@app.get("/v1/research/iran-ingredient-bank/sources", tags=["research"])
async def iran_ingredient_bank_sources(
    source_id: str | None = None,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    if source_id is not None and not re.fullmatch(r"[A-Z0-9_]{2,96}", source_id):
        raise HTTPException(status_code=422, detail="Invalid source_id.")
    return {"items": get_iran_bank_sources(source_id=source_id), "solver_eligible": False, "production_eligible": False}


@app.get("/v1/research/iran-ingredient-bank/observations", tags=["research"])
async def iran_ingredient_bank_observations(
    ingredient_id: str | None = None,
    variant_id: str | None = None,
    source_id: str | None = None,
    analyte: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    for value, label in ((ingredient_id, "ingredient_id"), (variant_id, "variant_id"), (source_id, "source_id")):
        if value is not None and not re.fullmatch(r"[A-Z0-9_]{2,96}", value):
            raise HTTPException(status_code=422, detail=f"Invalid {label}.")
    if analyte is not None and (not analyte.strip() or len(analyte) > 96):
        raise HTTPException(status_code=422, detail="Invalid analyte.")
    return {
        "items": get_iran_bank_observations(
            ingredient_id=ingredient_id, variant_id=variant_id, source_id=source_id,
            analyte=analyte, limit=limit,
        ),
        "solver_eligible": False,
        "production_eligible": False,
    }


@app.get("/v1/research/iran-ingredient-bank/records", tags=["research"])
async def iran_ingredient_bank_records(
    kind: str,
    limit: int = Query(default=100, ge=1, le=500),
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    try:
        items = get_iran_bank_records(kind=kind, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"items": items, "solver_eligible": False, "production_eligible": False}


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
    sources: dict[tuple[str, ...], dict[str, Any]] = {}

    def add(source: Any):
        if source is None:
            return
        item = source.model_dump(mode="json") if hasattr(source, "model_dump") else source
        key = (
            str(item.get("source_id", "")),
            str(item.get("source_version", "")),
            str(item.get("source_hash", "")),
            str(item.get("locator", "")),
            str(item.get("evidence_class", "")),
            str(item.get("license_status", "unknown")),
            str(item.get("source_version_id") or ""),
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
    ):
        lines = []
        for ingredient in request.ingredients:
            fraction = result["inclusions"].get(ingredient.ingredient_id)
            if fraction is None:
                continue
            lines.append({
                "ingredient_id": ingredient.ingredient_id,
                "lot_id": ingredient.lot_id,
                "inclusion_fraction": fraction,
            })
        candidate_core = {
            "source_snapshot_hash": request_snapshot_hash(request),
            "inclusions": result["inclusions"],
            "lines": lines,
        }
        candidate_payload = {
            "formula_name": f"{request.strain_profile_id} / {request.phase_code} / {request.age_day}d",
            "cost_currency": result["currency"],
            "cost_per_kg_as_fed": result["cost_per_kg_as_fed"],
            "candidate_hash": sha256_snapshot(candidate_core),
            "validation_status": "valid",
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
            semantic_version=__version__,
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
    can_analyze = principal.role in {"owner", "nutritionist"} or (
        principal.role == "developer" and principal.auth_mode == "development_api_key"
        and os.getenv("APP_ENV", "production").lower() in {"development", "test"}
    )
    if not can_analyze:
        raise HTTPException(status_code=403, detail="Only owners and nutritionists may analyze rations.")
    try:
        requirement_resolution = await resolve_request_requirements(payload, principal.tenant_id)
        result = analyze(payload)
        resolved_strain = "ROSS_308" if payload.strain_profile_id == "ARIAN" else payload.strain_profile_id
        policy_context = RequirementContext(
            strain_profile_id=resolved_strain,
            sex_basis=payload.sex_basis,
            age_day=payload.age_day,
            target_market_weight_g=payload.target_market_weight_g,
            live_weight_g=payload.live_weight_g,
            market_class=payload.market_class,
            early_developing=payload.early_developing,
            allow_nasem_fallback=payload.requirement_policy in {"auto", "NASEM_minimum"} and payload.strain_profile_id != "ARIAN",
            proxy_acknowledged=payload.strain_profile_id != "ARIAN" or bool(payload.proxy_declaration and payload.proxy_declaration.user_acknowledgement),
            digestibility_preference=payload.digestibility_preference,
        )
        policy_rows = (
            await preview_ingredient_use_policies(policy_context)
            if payload.requirement_policy != "synthetic" else []
        )
        policy_assessments = []
        policy_warnings = []
        for ingredient in payload.ingredients:
            matches = [row for row in policy_rows if row.get("ingredient_id") == ingredient.ingredient_id]
            inclusion = float(payload.inclusions[ingredient.ingredient_id])
            if not matches:
                assessment = {"ingredient_id": ingredient.ingredient_id, "status": "NO_APPROVED_POLICY"}
            elif len(matches) != 1:
                assessment = {"ingredient_id": ingredient.ingredient_id, "status": "AMBIGUOUS_POLICY"}
            else:
                policy = matches[0]
                minimum = float(policy["min_inclusion"])
                maximum = float(policy["max_inclusion"])
                within = minimum - 1e-8 <= inclusion <= maximum + 1e-8
                assessment = {
                    "ingredient_id": ingredient.ingredient_id,
                    "status": "WITHIN_POLICY" if within else "OUTSIDE_POLICY",
                    "inclusion_fraction": inclusion,
                    "min_inclusion": minimum,
                    "max_inclusion": maximum,
                    "policy_id": policy.get("policy_id"),
                    "policy_version": policy.get("policy_version"),
                    "source_id": policy.get("source_id"),
                    "source_version": policy.get("source_version"),
                    "evidence_locator": policy.get("evidence_locator"),
                }
                if not within:
                    policy_warnings.append(f"Ingredient {ingredient.ingredient_id} is outside its approved inclusion policy; exact-formula analysis was retained without changing the entered inclusion.")
            policy_assessments.append(assessment)
        result["ingredient_use_policy_assessment"] = policy_assessments
        result["warnings"] = list(result.get("warnings", [])) + policy_warnings
        result["requirement_resolution"] = requirement_resolution
        result.update({
            "source_snapshot_hash": request_snapshot_hash(payload),
            "engine_version": __version__,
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


@app.post("/v1/rations/analyze/v1.6.3", tags=["ration"])
async def analyze_ration(
    payload: RationAnalysisRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """Analyze the exact entered formula with v1.6.3; never optimize or normalize it."""
    can_analyze = principal.role in {"owner", "nutritionist"} or (
        principal.role == "developer" and principal.auth_mode == "development_api_key"
        and os.getenv("APP_ENV", "production").lower() in {"development", "test"}
    )
    if not can_analyze:
        raise HTTPException(status_code=403, detail="Only owners and nutritionists may analyze rations.")
    try:
        requirement_resolution = await resolve_request_requirements(payload, principal.tenant_id)
        from adineh_v163.manual_workbench import analyze_manual_formula
        from .partial_analysis import analyze_manual_formula_partial

        ingredient_ids = [item.ingredient_id for item in payload.ingredients]
        lot_ids = [str(item.lot_id) for item in payload.ingredients if item.lot_id]
        if (
            len(ingredient_ids) != len(set(ingredient_ids))
            or len(lot_ids) != len(set(lot_ids))
            or set(payload.inclusions) != set(ingredient_ids)
        ):
            raise HTTPException(
                status_code=422,
                detail={"code": "ANALYSIS_INGREDIENT_SET_MISMATCH",
                        "message": "Formula inclusions must cover exactly one unique lot for each selected ingredient."},
            )
        if any(
            isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or value < 0 or value > 1
            for value in payload.inclusions.values()
        ):
            raise HTTPException(status_code=422, detail={"code": "INVALID_FORMULA_INCLUSIONS"})
        if not math.isclose(sum(payload.inclusions.values()), 1.0, rel_tol=0, abs_tol=1e-8):
            raise HTTPException(
                status_code=422,
                detail={"code": "FORMULA_MASS_BALANCE_INVALID",
                        "message": "Exact-formula analysis requires mass balance of 1.0; the input is never auto-normalized."},
            )

        analysis_payload = payload
        analysis_run_mode = "SCENARIO" if payload.requirement_policy == "synthetic" else ("RESEARCH_PREVIEW" if any(item.lot_id is None for item in payload.ingredients) else "OPERATIONAL_ANALYSIS")
        ingredient_profile_warnings: list[str] = []
        reference_library_cache: dict[str, Any] | None = None
        if analysis_run_mode in {"OPERATIONAL_ANALYSIS", "RESEARCH_PREVIEW"}:
            server_resolved_items = []
            for requested in payload.ingredients:
                if not requested.lot_id:
                    # A missing profile remains missing. It is included in the exact
                    # formula and reported as unknown by the v1.6.3 partial diagnostic;
                    # it is never converted to a zero-valued nutrient matrix.
                    if not requested.nutrients:
                        server_resolved_items.append(requested.model_copy(update={
                            "provenance": None,
                            "cost_per_kg": None, "cost_currency": None, "cost_basis": None, "cost_provenance": None,
                        }))
                        continue

                    evidence_classes = {
                        nutrient.provenance.evidence_class if nutrient.provenance else None
                        for nutrient in requested.nutrients.values()
                    }
                    if evidence_classes == {"literature_prior"}:
                        if reference_library_cache is None:
                            reference_library_cache = await fetch_ingredient_reference_library()
                        ingredient_provenance = requested.provenance
                        profile_prefix = "ingredient_reference_profiles/"
                        if ingredient_provenance is None or ingredient_provenance.evidence_class != "literature_prior" or not ingredient_provenance.locator.startswith(profile_prefix):
                            raise HTTPException(
                                status_code=422,
                                detail={"code": "REFERENCE_PROFILE_IDENTITY_REQUIRED", "ingredient_id": requested.ingredient_id},
                            )
                        profile_id = ingredient_provenance.locator.removeprefix(profile_prefix)
                        reference_profile = next(
                            (row for row in reference_library_cache.get("profiles", []) if str(row.get("profile_id")) == profile_id),
                            None,
                        )
                        expected_reference_ingredient = {
                            "SALT": "SODIUM_CHLORIDE",
                        }.get(requested.ingredient_id, requested.ingredient_id)
                        allowed_reference_profile_codes = {
                            "MAIZE_GRAIN": {"MAIZE_GRAIN_GLOBAL"},
                            "SOYBEAN_MEAL_46": {"SBM_46_GLOBAL"},
                            "DICALCIUM_PHOSPHATE": {"NASEM2026_TABLE6_1_AS_FED"},
                            "SALT": {"NASEM2026_TABLE6_1_AS_FED"},
                            "SODIUM_CHLORIDE": {"NASEM2026_TABLE6_1_AS_FED"},
                            "SOYBEAN_OIL": {"SOYBEAN_OIL_FEEDTABLES"},
                            "PALM_OIL": {"PALM_OIL_FEEDTABLES"},
                        }
                        allowed_codes = allowed_reference_profile_codes.get(requested.ingredient_id, set())
                        if (
                            reference_profile is None
                            or reference_profile.get("ingredient_id") != expected_reference_ingredient
                            or reference_profile.get("profile_code") not in allowed_codes
                            or reference_profile.get("basis") != "as_fed"
                            or reference_profile.get("profile_status") not in {"partial", "approved"}
                        ):
                            raise HTTPException(
                                status_code=422,
                                detail={"code": "REFERENCE_PROFILE_NOT_COMPATIBLE", "ingredient_id": requested.ingredient_id},
                            )
                        source_version = reference_profile.get("source_versions") or {}
                        source_document = source_version.get("source_documents") or {}
                        source_id = source_document.get("source_id")
                        version_label = source_version.get("version_label")
                        source_hash = source_version.get("sha256")
                        license_status = source_document.get("license_status") or "unknown"
                        if (
                            not source_id or not version_label or not source_hash
                            or ingredient_provenance.source_id != source_id
                            or ingredient_provenance.source_version != version_label
                            or ingredient_provenance.source_hash != source_hash
                        ):
                            raise HTTPException(
                                status_code=422,
                                detail={"code": "REFERENCE_PROFILE_PROVENANCE_MISMATCH", "ingredient_id": requested.ingredient_id},
                            )
                        reference_aliases = {
                            "CP": {"CRUDE_PROTEIN"},
                            "AMEn": {"AMEN_BROILER", "AMEn", "AMEN"},
                            "AMEN": {"AMEN_BROILER", "AMEn", "AMEN"},
                            "PHOSPHORUS_AVAILABLE": {"AVAILABLE_P_BROILER", "PHOSPHORUS_AVAILABLE"},
                        }
                        resolved_nutrients = {}
                        for nutrient_id, nutrient in requested.nutrients.items():
                            nutrient_provenance = nutrient.provenance
                            value_prefix = "ingredient_reference_values/"
                            if nutrient_provenance is None or not nutrient_provenance.locator.startswith(value_prefix):
                                raise HTTPException(
                                    status_code=422,
                                    detail={"code": "REFERENCE_VALUE_LOCATOR_REQUIRED", "ingredient_id": requested.ingredient_id, "nutrient_id": nutrient_id},
                                )
                            reference_value_id = nutrient_provenance.locator.removeprefix(value_prefix)
                            reference_value = next(
                                (row for row in reference_profile.get("values", []) if str(row.get("reference_value_id")) == reference_value_id),
                                None,
                            )
                            allowed_ids = reference_aliases.get(nutrient_id, {nutrient_id})
                            if (
                                reference_value is None
                                or reference_value.get("nutrient_id") not in allowed_ids
                                or reference_value.get("basis") != "as_fed"
                                or nutrient.basis != "as_fed"
                                or nutrient_provenance.source_id != source_id
                                or nutrient_provenance.source_version != version_label
                                or nutrient_provenance.source_hash != source_hash
                            ):
                                raise HTTPException(
                                    status_code=422,
                                    detail={"code": "REFERENCE_VALUE_PROVENANCE_MISMATCH", "ingredient_id": requested.ingredient_id, "nutrient_id": nutrient_id},
                                )
                            expected_value = float(reference_value["mean_value"])
                            source_unit = str(reference_value["unit"])
                            if source_unit == "%" and nutrient.unit == "g/kg":
                                expected_value *= 10.0
                            elif source_unit != nutrient.unit:
                                raise HTTPException(
                                    status_code=422,
                                    detail={"code": "REFERENCE_VALUE_UNIT_MISMATCH", "ingredient_id": requested.ingredient_id, "nutrient_id": nutrient_id},
                                )
                            if nutrient.value is None or not math.isclose(float(nutrient.value), expected_value, rel_tol=0.0, abs_tol=1e-8):
                                raise HTTPException(
                                    status_code=422,
                                    detail={"code": "REFERENCE_VALUE_NUMERIC_MISMATCH", "ingredient_id": requested.ingredient_id, "nutrient_id": nutrient_id},
                                )
                            resolved_provenance = SourceProvenance(
                                source_id=source_id,
                                source_version=version_label,
                                source_hash=source_hash,
                                locator=f"ingredient_reference_values/{reference_value_id}",
                                evidence_class="literature_prior",
                                license_status=license_status,
                            )
                            resolved_nutrients[nutrient_id] = nutrient.model_copy(update={"provenance": resolved_provenance})
                        resolved_profile_provenance = SourceProvenance(
                            source_id=source_id,
                            source_version=version_label,
                            source_hash=source_hash,
                            locator=f"ingredient_reference_profiles/{profile_id}",
                            evidence_class="literature_prior",
                            license_status=license_status,
                        )
                        server_resolved_items.append(requested.model_copy(update={
                            "nutrients": resolved_nutrients,
                            "provenance": resolved_profile_provenance,
                            "cost_per_kg": None, "cost_currency": None, "cost_basis": None, "cost_provenance": None,
                        }))
                        ingredient_profile_warnings.append(
                            f"REFERENCE_LITERATURE_PRIOR: {requested.ingredient_id} از منبع {source_id}/{version_label} با وضعیت منبع {source_version.get('approval_status', 'unknown')} و مجوز {license_status} استفاده شد؛ فقط پیش‌نمایش پژوهشی و غیرتولیدی."
                        )
                        continue

                    if evidence_classes != {"user_entered"}:
                        raise HTTPException(
                            status_code=422,
                            detail={"code": "DIRECT_PROFILE_REQUIRES_SINGLE_EXPLICIT_EVIDENCE_CLASS", "ingredient_id": requested.ingredient_id},
                        )
                    # User-entered values are fingerprinted server-side and never
                    # promoted to laboratory evidence.
                    resolved_nutrients = {}
                    for nutrient_id, nutrient in requested.nutrients.items():
                        if nutrient.provenance is None or nutrient.provenance.evidence_class != "user_entered":
                            raise HTTPException(
                                status_code=422,
                                detail={"code": "DIRECT_PROFILE_REQUIRES_USER_ENTERED_EVIDENCE",
                                        "ingredient_id": requested.ingredient_id, "nutrient_id": nutrient_id},
                            )
                        nutrient_snapshot = {
                            "ingredient_id": requested.ingredient_id, "nutrient_id": nutrient_id,
                            "value": nutrient.value, "unit": nutrient.unit, "basis": nutrient.basis,
                            "digestibility_system": nutrient.digestibility_system,
                            "energy_system": nutrient.energy_system,
                        }
                        provenance = SourceProvenance(
                            source_id="USER_ENTERED_TENANT_INGREDIENT_PROFILE",
                            source_version=requested.provenance.source_version if requested.provenance else "user-entered-v1",
                            source_hash=sha256_snapshot(nutrient_snapshot),
                            locator=f"tenant_ingredients/{requested.ingredient_id}/nutrient_profile/{nutrient_id}",
                            evidence_class="user_entered",
                        )
                        resolved_nutrients[nutrient_id] = nutrient.model_copy(update={"provenance": provenance})
                    server_resolved_items.append(requested.model_copy(update={
                        "nutrients": resolved_nutrients,
                        "provenance": SourceProvenance(
                            source_id="USER_ENTERED_TENANT_INGREDIENT_PROFILE",
                            source_version=requested.provenance.source_version if requested.provenance else "user-entered-v1",
                            source_hash=sha256_snapshot({key: value.model_dump(mode="json") for key, value in resolved_nutrients.items()}),
                            locator=f"tenant_ingredients/{requested.ingredient_id}/nutrient_profile",
                            evidence_class="user_entered",
                        ),
                        "cost_per_kg": None, "cost_currency": None, "cost_basis": None, "cost_provenance": None,
                    }))
                    continue
                snapshot = await fetch_v1_1_lot_matrix_snapshot(
                    tenant_id=principal.tenant_id,
                    lot_id=str(requested.lot_id),
                    require_price=False,
                )
                lot = snapshot["lot"]
                catalog = snapshot.get("catalog") or {}
                if (
                    lot.get("ingredient_id") != requested.ingredient_id
                    or catalog.get("ingredient_id") != requested.ingredient_id
                    or catalog.get("is_active") is not True
                    or not isinstance(catalog.get("canonical_name"), str)
                    or not catalog.get("canonical_name", "").strip()
                ):
                    raise HTTPException(
                        status_code=422,
                        detail={"code": "ANALYSIS_LOT_INGREDIENT_MISMATCH", "lot_id": requested.lot_id},
                    )
                try:
                    validate_approved_lot_assay_cohort(
                        lot, snapshot["analyses"], tenant_id=principal.tenant_id
                    )
                except V11AdapterError as exc:
                    raise HTTPException(
                        status_code=422,
                        detail={"code": exc.code, "message": str(exc), "lot_id": requested.lot_id},
                    ) from exc
                nutrient_values = {}
                for row in snapshot["analyses"]:
                    nutrient_id = str(row["nutrient_id"])
                    if nutrient_id in nutrient_values:
                        raise HTTPException(
                            status_code=409,
                            detail={"code": "DUPLICATE_ACTIVE_LOT_ANALYSIS", "lot_id": requested.lot_id, "nutrient_id": nutrient_id},
                        )
                    row_provenance = SourceProvenance(
                        source_version_id=row.get("source_version_id"),
                        source_id="APPROVED_LOT_ANALYSIS_SET",
                        source_version="server-approved-lot-analysis-v1",
                        source_hash=sha256_snapshot(row),
                        locator=f"ingredient_lots/{requested.lot_id}/analyses/{row['analysis_id']}",
                        evidence_class="laboratory",
                    )
                    nutrient_values[nutrient_id] = NutrientValue(
                        value=float(row["value"]),
                        unit=str(row["unit"]),
                        basis=row["basis"],
                        digestibility_system=row["digestibility_system"],
                        energy_system=row.get("energy_system"),
                        provenance=row_provenance,
                    )
                assay_provenance = SourceProvenance(
                    source_id="APPROVED_LOT_ANALYSIS_SET",
                    source_version="server-approved-lot-analysis-v1",
                    source_hash=sha256_snapshot({"lot": lot, "catalog": catalog, "analyses": snapshot["analyses"]}),
                    locator=f"ingredient_lots/{requested.lot_id}/approved-assay-cohort",
                    evidence_class="laboratory",
                )
                price = snapshot.get("price")
                cost_provenance = None
                if price is not None:
                    cost_provenance = SourceProvenance(
                        source_id="SERVER_VALID_LOT_PRICE",
                        source_version=str(price.get("valid_from") or "active-price-v1"),
                        source_hash=sha256_snapshot(price),
                        locator=f"ingredient_lot_prices/{price.get('price_id')}",
                        evidence_class="price_quote",
                    )
                server_resolved_items.append(RationAnalysisIngredient(
                    ingredient_id=requested.ingredient_id,
                    lot_id=str(requested.lot_id),
                    canonical_name=str(catalog["canonical_name"]),
                    nutrients=nutrient_values,
                    cost_per_kg=snapshot.get("cost_per_kg"),
                    cost_currency=snapshot.get("cost_currency"),
                    cost_basis="per_kg_as_fed" if snapshot.get("cost_per_kg") is not None else None,
                    min_inclusion=requested.min_inclusion,
                    max_inclusion=requested.max_inclusion,
                    provenance=assay_provenance,
                    cost_provenance=cost_provenance,
                ))
            price_currencies = {
                item.cost_currency for item in server_resolved_items
                if item.cost_per_kg is not None and item.cost_currency
            }
            if len(price_currencies) > 1:
                server_resolved_items = [
                    item.model_copy(update={
                        "cost_per_kg": None, "cost_currency": None,
                        "cost_basis": None, "cost_provenance": None,
                    })
                    for item in server_resolved_items
                ]
                analysis_currency = payload.currency
            else:
                analysis_currency = next(iter(price_currencies), payload.currency)
            analysis_payload = payload.model_copy(update={
                "ingredients": server_resolved_items,
                "currency": analysis_currency,
            })

        analyzable_requirements = []
        missing_requirement_reasons = {}
        for requirement in analysis_payload.requirements:
            requirement_probe = analysis_payload.model_copy(update={"requirements": [requirement]})
            try:
                _validate_active_metadata(requirement_probe)
                analyzable_requirements.append(requirement)
            except V163AdapterError as exc:
                missing_requirement_reasons[requirement.nutrient_id] = {
                    "code": exc.code,
                    "message": str(exc),
                }
        if not analyzable_requirements or any(
            not any(value.value is not None for value in item.nutrients.values())
            for item in analysis_payload.ingredients
        ):
            partial = analyze_manual_formula_partial(
                analysis_payload.inclusions,
                analysis_payload.ingredients,
                analysis_payload.requirements,
            )
            result = {
                **partial,
                "status": "ANALYSIS_ONLY_NO_FORMULA_CHANGE",
                "result_class": "analysis",
                "compliance_status": "UNKNOWN_INCOMPLETE_DATA" if partial.get("analysis_mode") == "PARTIAL_DATA_ONLY" else partial.get("status"),
                "inclusions": dict(payload.inclusions),
                "mass_balance": float(partial["active_profile_validation"]["mass_fraction"]),
                "cost_per_kg_as_fed": None,
                "currency": None,
                "ingredient_use_policy_assessment": [],
                "analysis_suggestions": [],
                "partial_data_only": True,
                "warnings": list(requirement_resolution.get("warnings", []))
                    + ingredient_profile_warnings
                    + list(partial.get("warnings", []))
                    + [f"{nutrient_id}: {reason}" for nutrient_id, reason in missing_requirement_reasons.items()],
                "requirement_resolution": requirement_resolution,
                "source_snapshot_hash": request_snapshot_hash(analysis_payload),
                "engine_id": "manual_formula_analysis_v163",
                "engine_version": "1.6.3+auto.2",
                "application_version": __version__,
                "tenant_id": principal.tenant_id,
                "production_eligible": False,
                "approval_required": True,
                "formula_changed": False,
                "optimization_performed": False,
            }
            return await _persist_response(
                analysis_payload, result, principal,
                engine_id="manual_formula_analysis_v163",
                result_class="analysis",
            )
        engine_payload = analysis_payload.model_copy(update={"requirements": analyzable_requirements})
        (
            _formulation_error,
            V163Ingredient,
            NutrientConstraint,
            NutrientMeta,
            RatioConstraint,
            _solve_least_cost,
            _validate_formula,
        ) = _v163_runtime()
        resolved_ingredients = _v163_build_ingredients(
            analysis_payload, analysis_run_mode, V163Ingredient, NutrientMeta,
        )
        constraints, ratios = _v163_build_constraints(
            engine_payload, NutrientConstraint, RatioConstraint
        )
        analysis = analyze_manual_formula(
            analysis_payload.inclusions,
            resolved_ingredients,
            constraints,
            ratio_constraints=ratios,
            input_unit="FRACTION",
        )
        resolved_strain = (
            payload.strain_profile_id
            if payload.strain_profile_id != "ARIAN"
            else requirement_resolution.get("resolved_strain_profile_id", "ROSS_308")
        )
        policy_context = RequirementContext(
            strain_profile_id=resolved_strain,
            sex_basis=payload.sex_basis,
            age_day=payload.age_day,
            target_market_weight_g=payload.target_market_weight_g,
            live_weight_g=payload.live_weight_g,
            market_class=payload.market_class,
            early_developing=payload.early_developing,
            allow_nasem_fallback=payload.requirement_policy in {"auto", "NASEM_minimum"} and payload.strain_profile_id != "ARIAN",
            proxy_acknowledged=payload.strain_profile_id != "ARIAN" or bool(payload.proxy_declaration and payload.proxy_declaration.user_acknowledgement),
            digestibility_preference=payload.digestibility_preference,
        )
        policy_rows = (
            await preview_ingredient_use_policies(policy_context)
            if payload.requirement_policy != "synthetic" else []
        )
        policy_assessments = []
        policy_warnings = []
        for ingredient in payload.ingredients:
            matches = [row for row in policy_rows if row.get("ingredient_id") == ingredient.ingredient_id]
            inclusion = float(payload.inclusions[ingredient.ingredient_id])
            if not matches:
                assessment = {"ingredient_id": ingredient.ingredient_id, "status": "NO_APPROVED_POLICY"}
            elif len(matches) != 1:
                assessment = {"ingredient_id": ingredient.ingredient_id, "status": "AMBIGUOUS_POLICY"}
            else:
                policy = matches[0]
                minimum = float(policy["min_inclusion"])
                maximum = float(policy["max_inclusion"])
                within = minimum - 1e-8 <= inclusion <= maximum + 1e-8
                assessment = {
                    "ingredient_id": ingredient.ingredient_id,
                    "status": "WITHIN_POLICY" if within else "OUTSIDE_POLICY",
                    "inclusion_fraction": inclusion,
                    "min_inclusion": minimum,
                    "max_inclusion": maximum,
                    "policy_id": policy.get("policy_id"),
                    "policy_version": policy.get("policy_version"),
                    "source_id": policy.get("source_id"),
                    "source_version": policy.get("source_version"),
                    "evidence_locator": policy.get("evidence_locator"),
                }
                if not within:
                    policy_warnings.append(
                        f"Ingredient {ingredient.ingredient_id} is outside its approved inclusion policy; exact-formula analysis retained the entered inclusion unchanged."
                    )
            policy_assessments.append(assessment)

        validation = analysis.get("active_profile_validation", {})
        nutrient_totals = dict(validation.get("nutrient_totals", {}))
        nutrient_rows = []
        for requirement in payload.requirements:
            if requirement.nutrient_id in missing_requirement_reasons:
                supply = None
            elif requirement.ratio_energy_nutrient_id:
                numerator = nutrient_totals.get(requirement.nutrient_id)
                denominator = nutrient_totals.get(requirement.ratio_energy_nutrient_id)
                supply = (
                    float(numerator) * 1000.0 / float(denominator)
                    if numerator is not None and denominator is not None and float(denominator) > 0
                    else None
                )
            else:
                raw_supply = nutrient_totals.get(requirement.nutrient_id)
                supply = float(raw_supply) if raw_supply is not None else None
            lower_ok = requirement.lower is None or (
                supply is not None and supply >= requirement.lower - 1e-8
            )
            upper_ok = requirement.upper is None or (
                supply is not None and supply <= requirement.upper + 1e-8
            )
            nutrient_rows.append({
                "nutrient_id": requirement.nutrient_id,
                "supply": supply,
                "unit": requirement.unit,
                "basis": requirement.basis,
                "digestibility_system": requirement.digestibility_system,
                "energy_system": requirement.energy_system,
                "lower": requirement.lower,
                "upper": requirement.upper,
                "margin_to_lower": None if supply is None or requirement.lower is None else supply - requirement.lower,
                "margin_to_upper": None if supply is None or requirement.upper is None else requirement.upper - supply,
                "coverage_pct_of_lower": (
                    None if supply is None or requirement.lower is None or requirement.lower <= 0
                    else supply * 100.0 / requirement.lower
                ),
                "status": "MISSING" if supply is None else "WITHIN_RANGE" if lower_ok and upper_ok else "OUT_OF_RANGE",
                "coverage_issue": missing_requirement_reasons.get(requirement.nutrient_id),
                "source_id": requirement.provenance.source_id,
                "source_version": requirement.provenance.source_version,
                "source_hash": requirement.provenance.source_hash,
                "source_locator": requirement.provenance.locator,
            })
        policy_by_ingredient = {
            item["ingredient_id"]: item for item in policy_assessments
        }
        analysis_suggestions = []
        ingredient_breakdown = analysis.get("ingredient_breakdown", {})
        for nutrient in nutrient_rows:
            if nutrient["status"] != "OUT_OF_RANGE" or nutrient["supply"] is None:
                continue
            is_deficit = nutrient["lower"] is not None and nutrient["supply"] < nutrient["lower"]
            candidates = []
            for ingredient_id, breakdown in ingredient_breakdown.items():
                fraction = float(breakdown.get("inclusion_fraction", 0) or 0)
                contribution = float((breakdown.get("nutrient_contribution") or {}).get(nutrient["nutrient_id"], 0) or 0)
                concentration = contribution / fraction if fraction > 0 else None
                if concentration is None or concentration <= 0:
                    continue
                policy = policy_by_ingredient.get(ingredient_id, {})
                candidates.append({
                    "ingredient_id": ingredient_id,
                    "inclusion_fraction": fraction,
                    "nutrient_contribution": contribution,
                    "nutrient_concentration_per_kg": concentration,
                    "policy_status": policy.get("status", "NO_APPROVED_POLICY"),
                    "eligible_for_inclusion_change": policy.get("status") == "WITHIN_POLICY",
                })
            candidates.sort(
                key=lambda item: (
                    item["nutrient_concentration_per_kg"] if is_deficit else item["nutrient_contribution"]
                ),
                reverse=True,
            )
            analysis_suggestions.append({
                "nutrient_id": nutrient["nutrient_id"],
                "issue": "DEFICIT" if is_deficit else "EXCESS",
                "direction": "REVIEW_INCREASE_SUPPLY" if is_deficit else "REVIEW_REDUCE_SUPPLY",
                "message": (
                    "برای رفع کمبود، مواد دارای غلظت بالاتر این ماده مغذی را برای بازبینی متخصص بررسی کنید."
                    if is_deficit else
                    "برای رفع مازاد، سهم مواد با بیشترین مشارکت در این ماده مغذی را برای بازبینی متخصص بررسی کنید."
                ),
                "candidate_ingredients": candidates[:3],
                "automatic_change": False,
                "requires_full_reanalysis": True,
                "warning": "این‌ها فقط اهرم‌های احتمالی بررسی‌اند؛ هیچ درصد اصلاحی محاسبه یا اعمال نشده و سیاست مصرف، سایر مواد مغذی و اعتبارسنجی مجدد باید بررسی شوند.",
            })
        result = {
            **analysis,
            "status": "ANALYSIS_ONLY_NO_FORMULA_CHANGE",
            "result_class": "analysis",
            "compliance_status": analysis.get("status"),
            "inclusions": dict(payload.inclusions),
            "nutrients": nutrient_rows,
            "mass_balance": float(validation.get("mass_fraction", sum(payload.inclusions.values()))),
            "cost_per_kg_as_fed": analysis.get("ingredient_cost_per_kg_feed"),
            "currency": analysis.get("cost_currency") if analysis.get("cost_status") == "COMPLETE" else None,
            "ingredient_use_policy_assessment": policy_assessments,
            "analysis_suggestions": analysis_suggestions,
            "warnings": list(requirement_resolution.get("warnings", []))
                + ingredient_profile_warnings
                + (["USER_ENTERED_INGREDIENT_PROFILE: این تحلیل بر پایه داده‌های واردشده توسط کاربر است؛ مقادیر آزمایشگاهی تأییدشده محسوب نمی‌شوند و خروجی مجوز تولید نیست."]
                   if any(item.lot_id is None and item.nutrients for item in payload.ingredients) else [])
                + policy_warnings
                + [f"{nutrient_id}: {reason}" for nutrient_id, reason in missing_requirement_reasons.items()],
            "requirement_resolution": requirement_resolution,
            "source_snapshot_hash": request_snapshot_hash(analysis_payload),
            "engine_id": "manual_formula_analysis_v163",
            "engine_version": "1.6.3",
            "application_version": __version__,
            "tenant_id": principal.tenant_id,
            "production_eligible": False,
            "approval_required": True,
            "formula_changed": False,
            "optimization_performed": False,
        }
        return await _persist_response(
            analysis_payload, result, principal,
            engine_id="manual_formula_analysis_v163",
            result_class="analysis",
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
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "EXACT_FORMULA_ANALYSIS_INVALID", "message": str(exc)},
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected v1.6.3 exact formula analysis error")
        raise HTTPException(status_code=503, detail="v1.6.3 exact formula analysis engine is unavailable.") from exc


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
        requirement_resolution = await resolve_request_requirements(payload, principal.tenant_id)
        result = formulate(payload)
        result["requirement_resolution"] = requirement_resolution
        result.update({
            "source_snapshot_hash": request_snapshot_hash(payload),
            "engine_version": __version__,
            "tenant_id": principal.tenant_id,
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
        requirement_resolution = await resolve_request_requirements(payload, principal.tenant_id)
        result = formulate_v163_preview(payload)
        result["requirement_resolution"] = requirement_resolution
        result.update({
            "source_snapshot_hash": request_snapshot_hash(payload),
            "application_version": __version__,
            "engine_version": "1.6.3+adapter.1",
            "tenant_id": principal.tenant_id,
            "engine_id": "ration_lp_v163_preview",
        })
        return await _persist_response(
            payload,
            result,
            principal,
            engine_id="ration_lp_v163_preview",
            result_class="candidate_only",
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


@app.post("/v1/rations/formulate/research-preview", tags=["ration"])
async def formulate_ration_research_preview(
    payload: FormulationRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """User-entered/literature matrix LP preview. Never an operational or approved formula."""
    tenant_id = _require_ration_operator(principal)
    try:
        if payload.requirement_policy == "synthetic":
            raise HTTPException(status_code=422, detail="Synthetic requirements are not accepted in the production research-preview endpoint.")
        if any(item.provenance.evidence_class not in {"user_entered", "literature_prior", "laboratory"} for item in payload.ingredients):
            raise HTTPException(status_code=422, detail="Research preview requires explicitly labelled user-entered, literature-prior or laboratory ingredient composition.")
        if any(item.cost_provenance.evidence_class not in {"user_entered", "price_quote"} for item in payload.ingredients):
            raise HTTPException(status_code=422, detail="Research preview requires a positive user-entered or quoted price for every ingredient.")
        allowed_requirement_classes = {"breeder_recommendation", "NASEM_minimum"} if payload.requirement_policy == "auto" else {payload.requirement_policy}
        if any(item.provenance.evidence_class not in allowed_requirement_classes for item in payload.requirements):
            raise HTTPException(status_code=422, detail="Requirement provenance does not match the selected policy.")

        # Independently re-resolve every requested nutrient against versioned database
        # rows (including draft/reviewed rows) so a client cannot submit invented targets.
        is_arian_proxy = payload.strain_profile_id == "ARIAN"
        if is_arian_proxy and (
            payload.proxy_declaration is None
            or not payload.proxy_declaration.user_acknowledgement
            or payload.profile_provenance.evidence_class != "owner_proxy"
        ):
            raise HTTPException(status_code=422, detail="Arian research preview requires an explicit acknowledged Ross 308 proxy.")
        resolved_strain = "ROSS_308" if is_arian_proxy else payload.strain_profile_id
        profile_rows = await fetch_requirement_profiles(include_draft=True)
        matching_profile_rows = [
            row for row in profile_rows
            if resolved_strain in (row.get("scope") or {}).get("strain_profile_ids", [row.get("strain_profile_id")])
            and row.get("strain_profile_version_label") == payload.profile_version
            and row.get("source_id") == payload.profile_provenance.source_id
            and row.get("source_version") == payload.profile_provenance.source_version
            and str(row.get("source_hash", "")).lower() == payload.profile_provenance.source_hash.lower()
        ]
        if not matching_profile_rows or (
            not is_arian_proxy
            and payload.profile_provenance.evidence_class not in {row["evidence_class"] for row in matching_profile_rows}
        ):
            raise HTTPException(status_code=422, detail={"code": "RESEARCH_PROFILE_PROVENANCE_MISMATCH"})
        context = RequirementContext(
            strain_profile_id=resolved_strain,
            sex_basis=payload.sex_basis,
            age_day=payload.age_day,
            target_market_weight_g=payload.target_market_weight_g,
            live_weight_g=payload.live_weight_g,
            market_class=payload.market_class,
            early_developing=payload.early_developing,
            allow_nasem_fallback=payload.requirement_policy in {"auto", "NASEM_minimum"} and not is_arian_proxy,
            proxy_acknowledged=not is_arian_proxy or bool(payload.proxy_declaration and payload.proxy_declaration.user_acknowledgement),
            digestibility_preference=payload.digestibility_preference or (
                "SID" if resolved_strain in {"ROSS_BROILER_2022", "ROSS_308", "ROSS_308_AP", "ROSS_708", "ARBOR_ACRES_BROILER_2022", "ARBOR_ACRES_PLUS", "ARBOR_ACRES_PLUS_S", "COBB_700"}
                else "digestible" if resolved_strain in {"COBB500", "HUBBARD_EFFICIENCY_PLUS"}
                else None
            ),
        )
        resolved_requirements = resolve_requirements(
            context=context,
            required_nutrients=sorted(
                {item.nutrient_id for item in payload.requirements}
                | set(payload.research_omitted_requirement_ids)
            ),
            breeder_profiles=[row for row in profile_rows if row["evidence_class"] == "breeder_recommendation"],
            nasem_profiles=[] if is_arian_proxy else [row for row in profile_rows if row["evidence_class"] == "NASEM_minimum"],
        )
        resolved_by_nutrient = {item.nutrient_id: item for item in resolved_requirements.decisions}
        try:
            omitted_requirement_ids = validate_research_omitted_requirement_ids(
                [item.nutrient_id for item in payload.requirements],
                payload.research_omitted_requirement_ids,
                set(resolved_by_nutrient),
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail={"code": "RESEARCH_OMITTED_REQUIREMENT_INVALID", "message": str(exc)},
            ) from exc
        omitted_requirement_sources = [
            {
                "nutrient_id": nutrient_id,
                "source_id": resolved_by_nutrient[nutrient_id].source_id,
                "source_version": resolved_by_nutrient[nutrient_id].source_version,
                "source_hash": resolved_by_nutrient[nutrient_id].source_hash,
                "source_locator": resolved_by_nutrient[nutrient_id].source_locator,
                "evidence_class": resolved_by_nutrient[nutrient_id].evidence_class,
            }
            for nutrient_id in omitted_requirement_ids
        ]
        for item in payload.requirements:
            decision = resolved_by_nutrient.get(item.nutrient_id)
            if decision is None:
                raise HTTPException(status_code=422, detail={"code": "RESEARCH_REQUIREMENT_NOT_RESOLVED", "nutrient_id": item.nutrient_id})
            expected_lower = decision.lower_value if decision.lower_value is not None else decision.target_value
            expected_upper = decision.upper_value if decision.upper_value is not None else decision.target_value
            exact_fields = {
                "unit": (item.unit, decision.unit),
                "basis": (item.basis, decision.basis),
                "digestibility_system": (item.digestibility_system, decision.digestibility_system),
                "energy_system": (item.energy_system, decision.energy_system),
                "source_id": (item.provenance.source_id, decision.source_id),
                "source_version": (item.provenance.source_version, decision.source_version),
                "source_hash": (item.provenance.source_hash, decision.source_hash),
                "evidence_class": (item.provenance.evidence_class, decision.evidence_class),
            }
            if any(actual != expected for actual, expected in exact_fields.values()):
                raise HTTPException(status_code=422, detail={"code": "RESEARCH_REQUIREMENT_PROVENANCE_MISMATCH", "nutrient_id": item.nutrient_id})
            if item.lower != expected_lower or item.upper != expected_upper:
                raise HTTPException(status_code=422, detail={"code": "RESEARCH_REQUIREMENT_VALUE_MISMATCH", "nutrient_id": item.nutrient_id})

        # Replace client placeholder hashes with server-computed digests of the exact
        # user-entered composition and price records before validation/persistence.
        hashed_ingredients = []
        for item in payload.ingredients:
            hashed_nutrients = {
                key: value.model_copy(update={"provenance": value.provenance.model_copy(update={
                    "source_hash": sha256_snapshot({
                        "ingredient_id": item.ingredient_id,
                        "nutrient_id": key,
                        "value": value.value,
                        "unit": value.unit,
                        "basis": value.basis,
                        "digestibility_system": value.digestibility_system,
                        "energy_system": value.energy_system,
                    })
                })})
                for key, value in item.nutrients.items()
            }
            composition_hash = sha256_snapshot({
                "ingredient_id": item.ingredient_id,
                "nutrients": {key: value.model_dump(mode="json") for key, value in hashed_nutrients.items()},
                "basis": "per_kg_as_fed",
            })
            price_hash = sha256_snapshot({
                "ingredient_id": item.ingredient_id,
                "cost_per_kg": item.cost_per_kg,
                "cost_currency": item.cost_currency,
                "cost_basis": item.cost_basis,
            })
            hashed_ingredients.append(item.model_copy(update={
                "nutrients": hashed_nutrients,
                "provenance": item.provenance.model_copy(update={"source_hash": composition_hash}),
                "cost_provenance": item.cost_provenance.model_copy(update={"source_hash": price_hash}),
            }))
        research_payload = payload.model_copy(update={"ingredients": hashed_ingredients})
        _validate_active_metadata(research_payload)
        (
            _formulation_error,
            V163Ingredient,
            NutrientConstraint,
            NutrientMeta,
            RatioConstraint,
            solve_least_cost,
            _validate_formula,
        ) = _v163_runtime()
        ingredients = _v163_build_ingredients(research_payload, "RESEARCH_PREVIEW", V163Ingredient, NutrientMeta)
        constraints, ratios = _v163_build_constraints(research_payload, NutrientConstraint, RatioConstraint)
        if not constraints and not ratios:
            raise V163AdapterError("V163_NUTRIENT_CONSTRAINT_REQUIRED", "At least one absolute nutrient or explicit ratio constraint is required.")
        try:
            solved = solve_least_cost(
                ingredients,
                constraints,
                ratio_constraints=ratios,
                run_mode="SCENARIO",
                objective_name="MIN_COST",
            )
        except _formulation_error as exc:
            raise V163AdapterError("V163_RESEARCH_PREVIEW_INPUT_REJECTED", str(exc)) from exc
        optimal = solved.status in {"OPTIMAL", "OPTIMAL_SCENARIO"} and solved.objective_cost_per_kg is not None
        inclusions = {str(key): float(value) for key, value in solved.inclusion_fraction.items()} if optimal else {}
        result = {
            "result_class": "candidate_only",
            "engine_id": "ration_lp_research_preview",
            "engine_version": "1.6.3",
            "status": "RESEARCH_PREVIEW_CANDIDATE" if optimal else "NO_RESEARCH_PREVIEW_CANDIDATE",
            "solver_status": solved.status,
            "solver_message": solved.message,
            "run_mode": "RESEARCH_PREVIEW",
            "preview_only": True,
            "production_eligible": False,
            "approval_required": True,
            "candidate": inclusions if optimal else None,
            "inclusions": inclusions,
            "cost_per_kg_as_fed": float(solved.objective_cost_per_kg) if optimal else None,
            "currency": research_payload.currency,
            "mass_balance": float(sum(inclusions.values())) if optimal else None,
            "nutrient_totals": dict(solved.nutrient_totals or {}) if optimal else {},
            "nutrient_coverage_status": "partial" if omitted_requirement_ids else "selected_constraints_only",
            "full_requirement_coverage": False,
            "omitted_requirement_ids": omitted_requirement_ids,
            "omitted_requirement_sources": omitted_requirement_sources,
            "warnings": [
                "این خروجی صرفاً پیش‌نمایش پژوهشی است و مجوز تولید یا مصرف فارم نیست.",
                "ترکیب مواد و قیمت‌ها از ورودی کاربر/منابع مرجع انتخاب‌شده آمده‌اند؛ تأیید محموله و سیاست مصرف مواد در این محاسبه اعمال نشده است.",
                "به‌دلیل نبود سیاست مصرف تأییدشده، کران‌های ۰ تا ۱ فقط کران ریاضی حل‌گر هستند و هیچ توصیه‌ای درباره حد مجاز مصرف ماده اولیه محسوب نمی‌شوند.",
                "پروفایل‌های نژاد و نیازهای تغذیه‌ای باید پیش از استفاده عملی با منبع معتبر و دامنه سنی/جنسی فارم تطبیق داده شوند.",
                "کنترل کارخانه خوراک، پلت، یکنواختی اختلاط و اعتبارسنجی میدانی خارج از دامنه این حل‌گر است.",
            ] + ([
                "نیازمندی‌های خارج از پوشش مواد انتخابی: " + ", ".join(omitted_requirement_ids) + ". این موارد unknown هستند، نه صفر؛ حل‌گر فقط قیود ارسالی را رعایت کرده است."
            ] if omitted_requirement_ids else []),
            "source_snapshot_hash": request_snapshot_hash(research_payload),
            "tenant_id": tenant_id,
        }
        return await _persist_response(
            research_payload,
            result,
            principal,
            engine_id="ration_lp_research_preview",
            result_class="candidate_only",
        )
    except V163AdapterError as exc:
        raise HTTPException(status_code=422, detail={"code": exc.code, "message": str(exc)}) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Research preview formulation failed safely")
        raise HTTPException(status_code=503, detail="Research preview engine is unavailable.") from exc


@app.post("/v1/rations/formulate/multi-scenario", tags=["ration"])
async def formulate_multi_scenario(
    payload: MultiScenarioFormulationRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id = _require_ration_operator(principal)
    try:
        requirement_resolution = await resolve_request_requirements(payload, tenant_id)
        from adineh_v163.multi_scenario import generate_multi_scenario_formulations
        from .engine_v163_adapter import _validate_active_metadata

        _validate_active_metadata(payload)
        (
            _formulation_error,
            V163Ingredient,
            NutrientConstraint,
            NutrientMeta,
            RatioConstraint,
            _solve_least_cost,
            _validate_formula,
        ) = _v163_runtime()
        ingredients = _v163_build_ingredients(
            payload, "OPERATIONAL", V163Ingredient, NutrientMeta
        )
        constraints, ratios = _v163_build_constraints(
            payload, NutrientConstraint, RatioConstraint
        )
        if not constraints:
            raise V163AdapterError(
                "V163_NUTRIENT_CONSTRAINT_REQUIRED",
                "At least one source-resolved absolute nutrient constraint is required; ratio constraints alone cannot define the LP formulation.",
            )
        result = generate_multi_scenario_formulations(
            ingredients,
            constraints,
            ratio_constraints=ratios,
            run_mode="OPERATIONAL",
            target_price_per_kg=payload.target_price_per_kg,
            total_budget=payload.total_budget,
            batch_size_kg=payload.batch_size_kg,
            balanced_max_price_premium_pct=payload.balanced_max_price_premium_pct,
            premium_max_price_premium_pct=payload.premium_max_price_premium_pct,
            diversified_max_price_premium_pct=payload.diversified_max_price_premium_pct,
            availability_mode="IGNORE",
            unavailable_ingredient_ids=payload.unavailable_ingredient_ids,
            as_of_date=payload.as_of_date,
        )
        result["engine_id"] = "multi_scenario_v163"
        result["engine_version"] = "1.6.3"
        result["source_snapshot_hash"] = request_snapshot_hash(payload)
        result["requirement_resolution"] = requirement_resolution
        result["tenant_id"] = tenant_id
        result["production_eligible"] = False
        result["approval_required"] = True
        result["warnings"] = list(result.get("warnings", [])) + [
            "Availability mode is IGNORE unless the user explicitly excludes unavailable ingredients; inventory is not inferred from a price quote.",
            "Balanced supply diversification is not a premium nutrition claim.",
            "Premium remains unconfigured until a scoped, approved quality score or higher-specification nutrient profile exists.",
            "All alternatives are candidates only; feed-mill and farm validation and nutritionist approval remain separate release gates.",
        ]
        return await _persist_response(
            payload,
            result,
            principal,
            engine_id="multi_scenario_v163",
            result_class="candidate_only",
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
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "MULTI_SCENARIO_FORMULATION_INVALID", "message": str(exc)},
        ) from exc
    except Exception as exc:
        logger.exception("Multi-scenario formulation failed safely")
        raise HTTPException(status_code=503, detail="Multi-scenario formulation engine is unavailable.") from exc


@app.post("/v1/rations/manual-workbench/reoptimize", tags=["ration"])
async def reoptimize_manual_workbench(
    payload: ManualWorkbenchRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    tenant_id = _require_ration_operator(principal)
    try:
        requirement_resolution = await resolve_request_requirements(payload, tenant_id)
        from adineh_v163.manual_workbench import (
            analyze_manual_formula,
            optimize_manual_workbench,
            prepare_manual_workbench,
        )
        from .engine_v163_adapter import _validate_active_metadata

        _validate_active_metadata(payload)
        (
            _formulation_error,
            V163Ingredient,
            NutrientConstraint,
            NutrientMeta,
            RatioConstraint,
            _solve_least_cost,
            _validate_formula,
        ) = _v163_runtime()
        resolved_ingredients = _v163_build_ingredients(
            payload, "OPERATIONAL", V163Ingredient, NutrientMeta
        )
        constraints, ratios = _v163_build_constraints(
            payload, NutrientConstraint, RatioConstraint
        )
        if not constraints:
            raise V163AdapterError(
                "V163_NUTRIENT_CONSTRAINT_REQUIRED",
                "At least one source-resolved absolute nutrient constraint is required for manual workbench re-optimization.",
            )
        ingredients_by_id = {item.ingredient_id: item for item in resolved_ingredients}
        base_ingredients = [
            ingredients_by_id[ingredient_id]
            for ingredient_id in payload.base_inclusions
        ]
        replacement_ingredients = {
            old_id: ingredients_by_id[new_id]
            for old_id, new_id in payload.replace_ingredient_ids.items()
        }
        replacement_targets = set(payload.replace_ingredient_ids.values())
        add_ingredients = [
            ingredients_by_id[ingredient_id]
            for ingredient_id in payload.add_ingredient_ids
            if ingredient_id not in replacement_targets
        ]
        reasons = {}
        for ingredient_id in payload.add_ingredient_ids:
            reasons[f"add:{ingredient_id}"] = payload.change_reason
        for ingredient_id in payload.remove_ingredient_ids:
            reasons[f"remove:{ingredient_id}"] = payload.change_reason
        for ingredient_id in payload.replace_ingredient_ids:
            reasons[f"replace:{ingredient_id}"] = payload.change_reason
        for ingredient_id in payload.ingredient_bounds:
            reasons[f"bounds:{ingredient_id}"] = payload.change_reason
        for ingredient_id in payload.locked_inclusions:
            reasons[f"lock:{ingredient_id}"] = payload.change_reason
        for ingredient_id in payload.manual_price_overrides:
            reasons[f"ingredient:{ingredient_id}"] = payload.change_reason
        base_analysis = analyze_manual_formula(
            payload.base_inclusions,
            base_ingredients,
            constraints,
            ratio_constraints=ratios,
            input_unit="FRACTION",
            batch_size_kg=payload.batch_size_kg,
        )
        workbench = prepare_manual_workbench(
            base_ingredients,
            constraints,
            base_ratio_constraints=ratios,
            add_ingredients=add_ingredients,
            remove_ingredient_ids=payload.remove_ingredient_ids,
            replace_ingredients=replacement_ingredients,
            ingredient_overrides={
                ingredient_id: {"cost_per_kg": price}
                for ingredient_id, price in payload.manual_price_overrides.items()
            },
            ingredient_bounds={
                ingredient_id: (float(bounds[0]), float(bounds[1]))
                for ingredient_id, bounds in payload.ingredient_bounds.items()
            },
            locked_inclusions=payload.locked_inclusions,
            forced_inclusion_minimums=payload.forced_inclusion_minimums,
            override_reasons=reasons,
            authorized_expert_override=principal.role in {"owner", "nutritionist"},
            requested_run_mode="SCENARIO",
            editor_id=principal.user_id,
        )
        effective_max_cost_per_kg = payload.max_cost_per_kg
        if payload.total_budget is not None and payload.batch_size_kg is not None:
            budget_cap_per_kg = payload.total_budget / payload.batch_size_kg
            effective_max_cost_per_kg = (
                budget_cap_per_kg if effective_max_cost_per_kg is None
                else min(effective_max_cost_per_kg, budget_cap_per_kg)
            )
        else:
            budget_cap_per_kg = None
        result = optimize_manual_workbench(
            workbench,
            max_cost_per_kg=effective_max_cost_per_kg,
        )
        result["effective_max_cost_per_kg"] = effective_max_cost_per_kg
        result["budget_cap_per_kg"] = budget_cap_per_kg
        if result.get("cost_per_kg") is not None and payload.batch_size_kg is not None:
            result["batch_cost"] = float(result["cost_per_kg"]) * payload.batch_size_kg
        solver_result = result.pop("solver_result", None)
        if solver_result is not None:
            result["solver_diagnostics"] = {
                "status": getattr(solver_result, "status", None),
                "message": getattr(solver_result, "message", None),
                "objective_cost_per_kg": getattr(solver_result, "objective_cost_per_kg", None),
            }
            if result.get("status") not in {"OPTIMAL", "OPTIMAL_SCENARIO"}:
                try:
                    from adineh_v163.infeasibility import diagnose_infeasibility
                    result["infeasibility_diagnostic"] = diagnose_infeasibility(
                        workbench["ingredients"],
                        workbench["constraints"],
                        ratio_constraints=workbench["ratio_constraints"],
                        max_cost_per_kg=payload.max_cost_per_kg,
                    )
                except Exception as diagnostic_error:
                    result["infeasibility_diagnostic"] = {
                        "status": "DIAGNOSTIC_UNAVAILABLE",
                        "message": str(diagnostic_error),
                    }
        result["base_formula_analysis"] = base_analysis
        result["base_inclusions"] = payload.base_inclusions
        result["workbench_audit_log"] = result.get("audit_log", workbench["audit_log"])
        result["workbench_warnings"] = result.get("warnings", workbench["warnings"])
        result["active_ingredient_ids"] = [
            item.ingredient_id for item in workbench["ingredients"]
        ]
        result["removed_ingredient_ids"] = payload.remove_ingredient_ids
        result["replaced_ingredient_ids"] = payload.replace_ingredient_ids
        result["engine_id"] = "manual_workbench_v163"
        result["engine_version"] = "1.6.3"
        result["source_snapshot_hash"] = request_snapshot_hash(payload)
        result["requirement_resolution"] = requirement_resolution
        result["tenant_id"] = tenant_id
        result["approval_required"] = True
        result["production_eligible"] = False
        return await _persist_response(
            payload,
            result,
            principal,
            engine_id="manual_workbench_v163",
            result_class="candidate_only",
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
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "MANUAL_WORKBENCH_INVALID", "message": str(exc)},
        ) from exc
    except Exception as exc:
        logger.exception("Manual workbench re-optimization failed safely")
        raise HTTPException(status_code=503, detail="Manual workbench engine is unavailable.") from exc


@app.get("/v1/reports", tags=["reports"])
async def get_reports(principal: TenantPrincipal = Depends(require_tenant_context)):
    if not principal.tenant_id:
        return {"reports": [], "persistence": "local_only"}
    return {"reports": await list_engine_runs(principal.tenant_id)}


@app.exception_handler(Exception)
async def unexpected_exception_handler(request, exc):
    logger.exception("Unhandled request exception", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})

@app.post("/v1/rations/analyze/indian-river-reference", tags=["ration"])
async def analyze_indian_river_reference(
    payload: IndianRiverReferenceAnalysisRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """Compare an exact entered formula to native Indian River source references only.

    This route is intentionally separate from operational requirement resolution and
    LP formulation. Submitted ingredient matrices are unverified user inputs.
    """
    if principal.role not in {"owner", "nutritionist"}:
        raise HTTPException(status_code=403, detail="Only owners and nutritionists may analyze rations.")
    try:
        result = analyze_indian_river_reference_formula(
            inclusions=payload.inclusions,
            ingredients=[item.model_dump(mode="python") for item in payload.ingredients],
            target_market_weight_kg=payload.target_market_weight_kg,
            age_day=payload.age_day,
            profile_code=payload.profile_code,
            profile_kind=payload.profile_kind,
            starter_extension_end_day=payload.starter_extension_end_day,
        )
    except ValueError as exc:
        message = str(exc)
        code = message.split(":", 1)[0] if message else "INDIAN_RIVER_REFERENCE_ANALYSIS_INVALID"
        raise HTTPException(status_code=422, detail={"code": code, "message": message}) from exc

    result.update({
        "result_class": "analysis",
        "engine_id": "indian_river_reference_analysis",
        "engine_version": "1.6.3-reference.1",
        "application_version": __version__,
        "source_snapshot_hash": request_snapshot_hash(payload),
        "tenant_id": principal.tenant_id,
        "compliance_status": "REFERENCE_COMPARISON_ONLY",
        "analysis_suggestions": [],
        "ingredient_use_policy_assessment": [],
        "cost_per_kg_as_fed": None,
        "cost_currency": None,
        "persisted": False,
        "persistence_note": "Reference-only manual preview; not stored as an operational engine run.",
    })
    return result

@app.post("/v1/rations/formulate/auto", tags=["ration"])
async def formulate_ration_auto(
    payload: AutoFormulationRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    """Build a flock-first ration from server-selected approved variants and verified lots.

    Price is optional. When the complete eligible pool has no single-currency active
    price set, the existing LP solver uses a named non-economic nutrient-supply
    objective. Partial breeder profiles, missing assays, missing policies or
    incomplete ingredient matrices remain hard blockers.
    """
    tenant_id = _require_ration_operator(principal)
    if payload.strain_profile_id not in OPERATIONAL_STRAIN_PROFILE_IDS:
        return {
            "status": "BLOCKED",
            "code": "STRAIN_PROFILE_NOT_OPERATIONALLY_CONNECTED",
            "production_eligible": False,
            "blockers": [{
                "code": "STRAIN_PROFILE_NOT_OPERATIONALLY_CONNECTED",
                "strain_profile_id": payload.strain_profile_id,
                "message": "این سویه هنوز نگاشت مستقل و تأییدشده برای ساخت عملیاتی ندارد؛ هیچ سویه دیگری جایگزین نمی‌شود.",
            }],
        }

    digestibility = payload.digestibility_preference
    if digestibility is None:
        if payload.strain_profile_id in {"COBB500", "HUBBARD_EFFICIENCY_PLUS"}:
            digestibility = "digestible"
        elif payload.strain_profile_id in {
            "ROSS_308", "ROSS_308_AP", "ROSS_708", "ROSS_BROILER_2022",
            "ARBOR_ACRES_BROILER_2022", "ARBOR_ACRES_PLUS", "ARBOR_ACRES_PLUS_S",
        }:
            digestibility = "SID"

    profile_rows = await fetch_requirement_profiles()
    strain_profiles = [
        row for row in profile_rows
        if payload.strain_profile_id in (row.get("scope") or {}).get(
            "strain_profile_ids", [row.get("strain_profile_id")]
        )
    ]
    market_class = payload.market_class
    if market_class is None and payload.target_market_weight_g is not None:
        matching_classes = {
            (row.get("scope") or {}).get("market_class")
            for row in strain_profiles
            if (row.get("scope") or {}).get("market_class")
            and (
                (row.get("scope") or {}).get("target_market_weight_min_g") is None
                or payload.target_market_weight_g >= float((row.get("scope") or {})["target_market_weight_min_g"])
            )
            and (
                (row.get("scope") or {}).get("target_market_weight_max_g") is None
                or payload.target_market_weight_g <= float((row.get("scope") or {})["target_market_weight_max_g"])
            )
        }
        if len(matching_classes) == 1:
            market_class = next(iter(matching_classes))

    context = RequirementContext(
        strain_profile_id=payload.strain_profile_id,
        sex_basis=payload.sex_basis,
        age_day=payload.age_day,
        target_market_weight_g=payload.target_market_weight_g,
        live_weight_g=payload.live_weight_g,
        market_class=market_class,
        early_developing=payload.early_developing,
        allow_nasem_fallback=True,
        digestibility_preference=digestibility,
    )
    breeder_profiles = [row for row in profile_rows if row.get("evidence_class") == "breeder_recommendation"]
    nasem_profiles = [row for row in profile_rows if row.get("evidence_class") == "NASEM_minimum"]
    required_ids = eligible_requirement_ids(
        context=context,
        breeder_profiles=breeder_profiles,
        nasem_profiles=nasem_profiles,
    )
    requirement_blockers: list[dict[str, Any]] = []
    if not strain_profiles:
        requirement_blockers.append({
            "code": "NO_APPROVED_STRAIN_REQUIREMENT_PROFILE",
            "message": "برای این هویت سویه، پروفایل نیازمندی تأییدشده‌ای در رجیستری فعال وجود ندارد.",
        })
    if not required_ids:
        requirement_blockers.append({
            "code": "NO_IN_SCOPE_REQUIREMENTS",
            "message": "با سن، جنس، وزن زنده و کلاس بازار فعلی، ردیف نیازمندی واجد دامنه پیدا نشد؛ وزن هدف یا کلاس بازار را نمی‌توان حدس زد.",
        })
    resolution = resolve_requirements(
        context=context,
        required_nutrients=required_ids,
        breeder_profiles=breeder_profiles,
        nasem_profiles=nasem_profiles,
    ) if required_ids else None
    if resolution is not None and not resolution.status.startswith("READY"):
        requirement_blockers.append({
            "code": resolution.status,
            "missing_nutrients": list(resolution.missing_nutrients),
            "ambiguous_nutrients": list(resolution.ambiguous_nutrients),
            "warnings": list(resolution.warnings),
        })
    if resolution is not None and resolution.status.startswith("READY"):
        partial = sorted({item.nutrient_id for item in resolution.decisions if item.coverage_status != "complete"})
        if partial:
            requirement_blockers.append({
                "code": "BLOCKED_INCOMPLETE_PROFILE",
                "nutrients": partial,
                "message": "پوشش پروفایل نیازمندی ناقص است؛ تا تکمیل ریزمغذی‌ها، ویتامین‌ها و سایر ردیف‌های الزامی، حل‌گر جیره اجرا نمی‌شود.",
            })
        unapproved = sorted({
            item.nutrient_id for item in resolution.decisions
            if item.approval_status != "approved"
            or item.source_version_approval_status != "approved"
            or item.strain_profile_approval_status != "approved"
        })
        if unapproved:
            requirement_blockers.append({
                "code": "BLOCKED_UNAPPROVED_REQUIREMENTS",
                "nutrients": unapproved,
                "message": "یک یا چند نیازمندی از نسخه منبع یا پروفایل سویه تأیید کامل ندارند.",
            })

    pool = await fetch_auto_ingredient_pool(tenant_id=tenant_id)
    ingredients: list[RationAnalysisIngredient] = pool["ingredients"]
    ingredient_blockers: list[dict[str, Any]] = []
    if len(ingredients) < 2:
        ingredient_blockers.append({
            "code": "BLOCKED_INSUFFICIENT_APPROVED_INGREDIENT_POOL",
            "eligible_ingredient_count": len(ingredients),
            "candidate_lot_count": pool["candidate_lot_count"],
            "excluded_lots": pool["excluded_lots"][:30],
            "message": "حداقل دو ماده با واریانت دقیقاً متصل، محموله تأییدشده و آنالیز هم‌محموله واجد شرایط لازم است؛ انتخاب خودکار از داده ناقص انجام نمی‌شود.",
        })
    policy_map: dict[str, dict[str, Any]] = {}
    if ingredients:
        try:
            policy_rows = await fetch_ingredient_use_policies(
                sorted({item.ingredient_id for item in ingredients})
            )
            policy_map = resolve_ingredient_use_policy_map(
                policy_rows,
                [item.ingredient_id for item in ingredients],
                context,
            )
            for item in ingredients:
                policy = policy_map[item.ingredient_id]
                item.min_inclusion = float(policy["min_inclusion"])
                item.max_inclusion = float(policy["max_inclusion"])
        except HTTPException as exc:
            ingredient_blockers.append({
                "code": "BLOCKED_INGREDIENT_USE_POLICY",
                "detail": exc.detail,
                "message": "برای هر ماده باید سیاست مصرف نسخه‌دار و تأییدشده متناسب با سویه، جنس، سن و بازار وجود داشته باشد.",
            })

    if resolution is not None and resolution.status.startswith("READY") and ingredients:
        for item in ingredients:
            missing = [
                decision.nutrient_id for decision in resolution.decisions
                if decision.nutrient_id not in item.nutrients
                or item.nutrients[decision.nutrient_id].value is None
                or item.nutrients[decision.nutrient_id].basis != "as_fed"
            ]
            if missing:
                ingredient_blockers.append({
                    "code": "BLOCKED_INCOMPLETE_INGREDIENT_MATRIX",
                    "ingredient_id": item.ingredient_id,
                    "variant_id": item.variant_id,
                    "lot_id": item.lot_id,
                    "missing_nutrients": missing,
                })

    blockers = requirement_blockers + ingredient_blockers
    if blockers:
        return {
            "status": "BLOCKED",
            "code": "AUTO_FORMULATION_DATA_GATES_NOT_MET",
            "production_eligible": False,
            "approval_required": True,
            "flock": {
                "strain_profile_id": payload.strain_profile_id,
                "age_day": payload.age_day,
                "live_weight_g": payload.live_weight_g,
                "sex_basis": payload.sex_basis,
                "target_market_weight_g": payload.target_market_weight_g,
                "market_class": market_class,
            },
            "requirements": {
                "status": resolution.status if resolution else "NO_RESOLUTION",
                "resolved_count": len(resolution.decisions) if resolution else 0,
                "required_count": len(required_ids),
                "coverage": sorted({item.coverage_status for item in resolution.decisions}) if resolution else [],
            },
            "ingredient_pool": {
                "candidate_lot_count": pool["candidate_lot_count"],
                "eligible_ingredient_count": len(ingredients),
                "excluded_lots": pool["excluded_lots"][:30],
                "price_pool_complete": pool["price_pool_complete"],
            },
            "blockers": blockers,
        }

    decisions = list(resolution.decisions)
    requirements = [
        SimpleNamespace(
            nutrient_id=item.nutrient_id,
            unit=item.unit,
            basis=item.basis,
            digestibility_system=item.digestibility_system,
            energy_system=item.energy_system,
            lower=item.lower_value if item.lower_value is not None else item.target_value,
            upper=item.upper_value if item.upper_value is not None else item.target_value,
            ratio_energy_nutrient_id=item.ratio_energy_nutrient_id,
            ratio_numerator_unit=item.ratio_numerator_unit,
            ratio_denominator_unit=item.ratio_denominator_unit,
            provenance=SimpleNamespace(
                source_id=item.source_id,
                source_version=item.source_version,
                source_hash=item.source_hash,
                locator=item.source_locator,
            ),
        )
        for item in decisions
    ]
    currency = payload.currency
    price_complete = bool(pool["price_pool_complete"]) and all(
        item.cost_currency == currency and item.cost_per_kg is not None
        for item in ingredients
    )
    if not price_complete:
        for item in ingredients:
            item.cost_per_kg = None
            item.cost_currency = None
            item.cost_basis = None
            item.cost_provenance = None

    engine_request = SimpleNamespace(
        ingredients=ingredients,
        requirements=requirements,
        currency=currency,
    )
    try:
        _validate_active_metadata(engine_request)
        runtime = _v163_runtime()
        FormulationError, V163Ingredient, NutrientConstraint, NutrientMeta, RatioConstraint, solve_least_cost, validate_formula = runtime
        adapter_mode = "OPERATIONAL" if price_complete else "OPERATIONAL_UNPRICED"
        v163_ingredients = _v163_build_ingredients(
            engine_request, adapter_mode, V163Ingredient, NutrientMeta
        )
        constraints, ratios = _v163_build_constraints(
            engine_request, NutrientConstraint, RatioConstraint
        )
        objective_coefficients = None
        target_price_objective = bool(price_complete and payload.target_price_per_kg is not None)
        objective_name = "MIN_TARGET_PRICE_GAP" if target_price_objective else "MIN_COST"
        warnings: list[str] = []
        if not price_complete:
            objective_name = "MIN_NORMALIZED_NUTRIENT_SUPPLY"
            objective_constraints = [
                item for item in constraints
                if max(
                    float(item.minimum_per_kg or 0.0),
                    float(item.maximum_per_kg or 0.0),
                ) > 0
            ]
            if not objective_constraints:
                return {
                    "status": "BLOCKED",
                    "code": "NO_NON_ECONOMIC_OBJECTIVE_BASIS",
                    "message": "بدون قیمت معتبر، برای هدف غیر‌اقتصادی باید حداقل یک قید مطلق مثبت و نسخه‌دار وجود داشته باشد.",
                    "production_eligible": False,
                    "approval_required": True,
                }
            nutrient_scales = {
                item.nutrient_id: max(
                    float(item.minimum_per_kg or 0.0),
                    float(item.maximum_per_kg or 0.0),
                )
                for item in objective_constraints
            }
            objective_coefficients = {
                ingredient.ingredient_id: (
                    sum(
                        float(ingredient.nutrients_per_kg[constraint.nutrient_id])
                        / nutrient_scales[constraint.nutrient_id]
                        for constraint in objective_constraints
                    ) / len(objective_constraints)
                )
                for ingredient in v163_ingredients
            }
            warnings.append(
                "No complete single-currency active price set was available. The solver used the explicit non-economic objective MIN_NORMALIZED_NUTRIENT_SUPPLY; no zero/dummy prices were inserted and no cost optimum is claimed."
            )
        result = solve_least_cost(
            v163_ingredients,
            constraints,
            ratio_constraints=ratios,
            run_mode="OPERATIONAL",
            objective_coefficients=objective_coefficients,
            objective_name=objective_name,
            target_cost_per_kg=float(payload.target_price_per_kg) if target_price_objective else None,
        )
        if result.status != "OPTIMAL":
            return {
                "status": "NO_FEASIBLE_CANDIDATE",
                "solver_status": result.status,
                "solver_message": result.message,
                "objective_name": objective_name,
                "production_eligible": False,
                "approval_required": True,
                "ingredient_pool_count": len(ingredients),
                "warnings": warnings,
            }
        fractions = {str(key): float(value) for key, value in result.inclusion_fraction.items()}
        raw_cost = (
            sum(fractions[item.ingredient_id] * float(item.cost_per_kg) for item in ingredients)
            if price_complete else None
        )
        raw_active = independently_validate(
            {
                "currency": currency if price_complete else None,
                "inclusions": fractions,
                "cost_per_kg_as_fed": raw_cost,
            },
            ingredients,
            requirements,
            currency=currency if price_complete else None,
            tolerance=1e-8,
        )
        raw_v163 = _v163_validate(fractions, v163_ingredients, constraints, ratios, validate_formula)
        independent_validation = {
            "passed": bool(raw_active["valid"]) and bool(raw_v163.passed),
            "valid": bool(raw_active["valid"]) and bool(raw_v163.passed),
            "active_engine": raw_active,
            "v1_6_3_independent": {
                "passed": bool(raw_v163.passed),
                "errors": list(raw_v163.errors),
                "mass_fraction": float(raw_v163.mass_fraction),
            },
        }
        if not independent_validation["valid"]:
            return {
                "status": "CANDIDATE_REJECTED_BY_INDEPENDENT_VALIDATOR",
                "solver_status": result.status,
                "independent_validation": independent_validation,
                "production_eligible": False,
                "approval_required": True,
                "warnings": warnings,
            }

        rounded: dict[str, float] | None = None
        rounded_cost: float | None = None
        rounded_validation: dict[str, Any] | None = None
        rounding_decimals_used: int | None = None
        for precision in range(5, 9):
            trial = round_inclusions_with_mass_balance(
                fractions, ingredients, precision, prefer_low_cost=price_complete
            )
            trial_cost = (
                sum(trial[item.ingredient_id] * float(item.cost_per_kg) for item in ingredients)
                if price_complete else None
            )
            trial_active = independently_validate(
                {
                    "currency": currency if price_complete else None,
                    "inclusions": trial,
                    "cost_per_kg_as_fed": trial_cost,
                },
                ingredients,
                requirements,
                currency=currency if price_complete else None,
                tolerance=1e-8,
            )
            trial_v163 = _v163_validate(trial, v163_ingredients, constraints, ratios, validate_formula)
            trial_valid = bool(trial_active["valid"]) and bool(trial_v163.passed)
            rounded = trial
            rounded_cost = trial_cost
            rounded_validation = {
                "valid": trial_valid,
                "active_engine": trial_active,
                "v1_6_3_independent": {
                    "passed": bool(trial_v163.passed),
                    "errors": list(trial_v163.errors),
                    "mass_fraction": float(trial_v163.mass_fraction),
                },
            }
            rounding_decimals_used = precision
            if trial_valid:
                break

        if rounded is None or rounded_validation is None or not rounded_validation["valid"]:
            return {
                "status": "CANDIDATE_REQUIRES_PRECISION_OR_REFORMULATION",
                "solver_status": result.status,
                "inclusions": fractions,
                "rounded_inclusions": rounded,
                "independent_validation": independent_validation,
                "rounded_validation": rounded_validation,
                "rounding_decimals_used": rounding_decimals_used,
                "production_eligible": False,
                "approval_required": True,
                "warnings": warnings + ["No rounded formula passed both independent validators at precision 5–8; no candidate was persisted."],
            }

        candidate_rows = []
        by_id = {item.ingredient_id: item for item in ingredients}
        for ingredient_id, fraction in sorted(rounded.items(), key=lambda pair: pair[1], reverse=True):
            if fraction <= 1e-10:
                continue
            item = by_id[ingredient_id]
            candidate_rows.append({
                "ingredient_id": ingredient_id,
                "canonical_name": item.canonical_name,
                "variant_id": item.variant_id,
                "lot_id": item.lot_id,
                "inclusion_fraction": fraction,
                "percentage": fraction * 100.0,
                "kg_per_ton": fraction * 1000.0,
                "price_per_kg": item.cost_per_kg if price_complete else None,
                "price_currency": item.cost_currency if price_complete else None,
                "composition_source": {
                    "source_id": item.provenance.source_id,
                    "source_version": item.provenance.source_version,
                    "source_hash": item.provenance.source_hash,
                    "locator": item.provenance.locator,
                },
                "ingredient_use_policy": policy_map[ingredient_id],
            })
        totals = {
            constraint.nutrient_id: sum(
                rounded[item.ingredient_id] * item.nutrients_per_kg[constraint.nutrient_id]
                for item in v163_ingredients
            )
            for constraint in constraints
        }
        rounded_ratio_values = {}
        for ratio in ratios:
            numerator = sum(
                rounded[item.ingredient_id] * item.nutrients_per_kg[ratio.numerator_nutrient_id]
                for item in v163_ingredients
            )
            denominator = sum(
                rounded[item.ingredient_id] * item.nutrients_per_kg[ratio.denominator_nutrient_id]
                for item in v163_ingredients
            )
            rounded_ratio_values[f"{ratio.numerator_nutrient_id}/{ratio.denominator_nutrient_id}"] = (
                numerator / denominator * ratio.ratio_scale if denominator > 0 else None
            )
        analysis = []
        for requirement, decision in zip(requirements, decisions):
            supply = (
                rounded_ratio_values.get(f"{requirement.nutrient_id}/{requirement.ratio_energy_nutrient_id}")
                if requirement.ratio_energy_nutrient_id else totals.get(requirement.nutrient_id)
            )
            lower_ok = requirement.lower is None or (supply is not None and supply >= requirement.lower - 1e-8)
            upper_ok = requirement.upper is None or (supply is not None and supply <= requirement.upper + 1e-8)
            analysis.append({
                "nutrient_id": requirement.nutrient_id,
                "supply": supply,
                "unit": requirement.unit,
                "basis": requirement.basis,
                "digestibility_system": requirement.digestibility_system,
                "energy_system": requirement.energy_system,
                "lower": requirement.lower,
                "upper": requirement.upper,
                "status": "WITHIN_RANGE" if lower_ok and upper_ok else "OUT_OF_RANGE",
                "source_id": decision.source_id,
                "source_version": decision.source_version,
                "source_hash": decision.source_hash,
                "source_locator": decision.source_locator,
            })
        cost_per_kg = rounded_cost if price_complete else None
        target_gap = (
            float(cost_per_kg) - float(payload.target_price_per_kg)
            if cost_per_kg is not None and payload.target_price_per_kg is not None else None
        )
        if payload.target_price_per_kg is not None and not price_complete:
            warnings.append("Target price cannot be evaluated because a complete, current, single-currency price set is unavailable.")

        flock_snapshot = {
            "strain_profile_id": payload.strain_profile_id,
            "age_day": payload.age_day,
            "live_weight_g": payload.live_weight_g,
            "sex_basis": payload.sex_basis,
            "target_market_weight_g": payload.target_market_weight_g,
            "market_class": market_class,
            "early_developing": payload.early_developing,
            "bird_count": payload.bird_count,
        }
        requirement_snapshot = [asdict(item) for item in decisions]
        ingredient_snapshot = [
            {
                "ingredient_id": item.ingredient_id,
                "variant_id": item.variant_id,
                "lot_id": item.lot_id,
                "canonical_name": item.canonical_name,
                "min_inclusion": item.min_inclusion,
                "max_inclusion": item.max_inclusion,
                "provenance": item.provenance.model_dump(mode="json"),
                "nutrients": {
                    nutrient_id: record.model_dump(mode="json")
                    for nutrient_id, record in item.nutrients.items()
                },
                "cost_per_kg": item.cost_per_kg if price_complete else None,
                "cost_currency": item.cost_currency if price_complete else None,
                "cost_provenance": item.cost_provenance.model_dump(mode="json") if price_complete and item.cost_provenance else None,
            }
            for item in ingredients
        ]
        input_snapshot = {
            "flock": flock_snapshot,
            "requirements": requirement_snapshot,
            "ingredients": ingredient_snapshot,
            "ingredient_use_policy_manifest": policy_map,
            "price_pool_complete": price_complete,
            "target_price_per_kg": payload.target_price_per_kg,
            "objective_name": objective_name,
            "rounding_policy": {
                "minimum_fraction_decimals": 5,
                "maximum_fraction_decimals": 8,
                "cost_aware_tie_break": bool(price_complete),
                "independent_validation_tolerance": 1e-8,
            },
        }
        output_snapshot = {
            "inclusions": rounded,
            "unrounded_inclusions": fractions,
            "rounding_decimals_used": rounding_decimals_used,
            "rounded_validation": rounded_validation,
            "ingredients": candidate_rows,
            "nutrient_totals": totals,
            "analysis": analysis,
            "cost_per_kg_as_fed": cost_per_kg,
            "currency": currency if price_complete else None,
            "objective_name": objective_name,
            "objective_value": result.objective_value,
            "target_price_gap_per_kg": target_gap,
        }
        source_manifest: list[dict[str, Any]] = []
        for decision in decisions:
            source_manifest.append({
                "record_type": "requirement",
                "nutrient_id": decision.nutrient_id,
                "source_id": decision.source_id,
                "source_version": decision.source_version,
                "source_hash": decision.source_hash,
                "source_locator": decision.source_locator,
                "evidence_class": decision.evidence_class,
            })
        for item in ingredients:
            source_manifest.append({
                "record_type": "ingredient_assay",
                "ingredient_id": item.ingredient_id,
                "variant_id": item.variant_id,
                "lot_id": item.lot_id,
                "source_id": item.provenance.source_id,
                "source_version": item.provenance.source_version,
                "source_hash": item.provenance.source_hash,
                "source_locator": item.provenance.locator,
                "evidence_class": item.provenance.evidence_class,
            })
        for ingredient_id, policy in policy_map.items():
            source_manifest.append({
                "record_type": "ingredient_use_policy",
                "ingredient_id": ingredient_id,
                **policy,
            })
        source_snapshot_hash = sha256_snapshot(input_snapshot)
        persistence: dict[str, Any] = {"persisted": False, "reason": "AUTHENTICATED_ACTOR_REQUIRED"}
        if principal.user_id:
            try:
                persisted = await persist_engine_run(
                    tenant_id=tenant_id,
                    actor_user_id=principal.user_id,
                    engine_id="ration_auto_v163",
                    semantic_version="1.6.3+auto.2",
                    source_snapshot_hash=source_snapshot_hash,
                    input_snapshot=input_snapshot,
                    output_snapshot=output_snapshot,
                    result_class="candidate_only",
                    source_manifest=source_manifest,
                    validation_snapshot={
                        "independent_validation": independent_validation,
                        "rounded_validation": rounded_validation,
                        "rounding_decimals_used": rounding_decimals_used,
                        "rounding_repair_used": False,
                        "requirement_coverage_complete": True,
                        "ingredient_matrix_complete": True,
                        "production_eligible": False,
                    },
                    solver_name="scipy.optimize.linprog",
                    solver_version=getattr(scipy, "__version__", None),
                    candidate={
                        "formula_name": f"Auto {payload.strain_profile_id} d{payload.age_day}",
                        "validation_status": "valid",
                        "candidate_hash": sha256_snapshot([
                            {
                                "ingredient_id": row["ingredient_id"],
                                "lot_id": row["lot_id"],
                                "inclusion_fraction": row["inclusion_fraction"],
                            }
                            for row in candidate_rows
                        ]),
                        "cost_currency": currency if price_complete else None,
                        "cost_per_kg_as_fed": cost_per_kg,
                        "validation_report": {
                            "independent_validation": independent_validation,
                            "rounded_validation": rounded_validation,
                            "rounding_decimals_used": rounding_decimals_used,
                            "objective_name": objective_name,
                            "requirement_coverage_complete": True,
                            "ingredient_matrix_complete": True,
                        },
                        "release_blockers": [
                            "MANUAL_NUTRITIONIST_APPROVAL_REQUIRED",
                            "PRODUCTION_RELEASE_GATE_NOT_GRANTED",
                        ],
                        "lines": [
                            {
                                "ingredient_id": row["ingredient_id"],
                                "lot_id": row["lot_id"],
                                "inclusion_fraction": row["inclusion_fraction"],
                            }
                            for row in candidate_rows
                        ],
                    },
                )
                persistence = {
                    "persisted": True,
                    "engine_run_id": persisted["engine_run_id"],
                    "formula_candidate_id": persisted.get("formula_candidate_id"),
                    "output_snapshot_hash": persisted.get("output_snapshot_hash"),
                    "source_snapshot_hash": source_snapshot_hash,
                }
            except HTTPException as exc:
                warnings.append(f"Candidate computed but durable draft persistence failed: {exc.detail}")
                persistence = {"persisted": False, "reason": "PERSISTENCE_FAILED", "detail": exc.detail}
        return {
            "status": "CANDIDATE_NOT_APPROVED",
            "result_class": "candidate_only",
            "engine": "Adineh v1.6.3 auto formulation",
            "engine_version": "1.6.3",
            "solver": "scipy.optimize.linprog(method=highs)",
            "solver_status": result.status,
            "solver_message": result.message,
            "objective_name": objective_name,
            "objective_value": result.objective_value,
            "cost_per_kg_as_fed": cost_per_kg,
            "currency": currency if price_complete else None,
            "target_price_per_kg": payload.target_price_per_kg,
            "target_price_gap_per_kg": target_gap,
            "target_price_objective_applied": target_price_objective,
            "inclusions": rounded,
            "unrounded_inclusions": fractions,
            "rounded_inclusions": rounded,
            "rounding_decimals_used": rounding_decimals_used,
            "rounded_validation": rounded_validation,
            "ingredients": candidate_rows,
            "nutrient_totals": totals,
            "analysis": analysis,
            "independent_validation": independent_validation,
            "requirement_resolution": {
                "status": resolution.status,
                "decisions": len(decisions),
                "warnings": list(resolution.warnings),
            },
            "ingredient_use_policy_manifest": [
                policy_map[ingredient_id] for ingredient_id in sorted(policy_map)
            ],
            "flock": {
                "strain_profile_id": payload.strain_profile_id,
                "age_day": payload.age_day,
                "live_weight_g": payload.live_weight_g,
                "sex_basis": payload.sex_basis,
                "target_market_weight_g": payload.target_market_weight_g,
                "market_class": market_class,
                "bird_count": payload.bird_count,
            },
            "approval_required": True,
            "production_eligible": False,
            "persistence": persistence,
            "warnings": warnings + [
                "This is an automatically generated candidate, not an approved production formula.",
                "Feed-mill feasibility, premix compatibility, pellet quality, mixing uniformity and on-farm validation still require review.",
            ],
        }
    except V163AdapterError as exc:
        return {
            "status": "BLOCKED",
            "code": exc.code,
            "message": str(exc),
            "production_eligible": False,
            "approval_required": True,
        }
    except ValueError as exc:
        return {
            "status": "NO_FEASIBLE_CANDIDATE",
            "code": "AUTO_FORMULATION_INPUT_REJECTED",
            "message": str(exc),
            "production_eligible": False,
            "approval_required": True,
        }

