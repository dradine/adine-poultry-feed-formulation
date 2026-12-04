from __future__ import annotations

import logging
import os
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .engine import analyze, formulate, request_snapshot_hash
from .errors import AdinehError
from .schemas import FormulationRequest, RationAnalysisRequest
from .security import TenantPrincipal, require_tenant_context

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("adineh.api")

app = FastAPI(
    title="Adineh Broiler Ration API",
    version=__version__,
    description=(
        "Controlled MVP: ration analysis and continuous LP candidate generation. "
        "No biological growth prediction or commercial approval."
    ),
)

_allowed_origins = [item.strip() for item in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if item.strip()]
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


@app.post("/v1/rations/analyze", tags=["ration"])
def analyze_ration(
    payload: RationAnalysisRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    try:
        result = analyze(payload)
        return {
            **result,
            "source_snapshot_hash": request_snapshot_hash(payload),
            "engine_version": __version__,
            "tenant_id": principal.tenant_id,
        }
    except AdinehError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected analysis error")
        raise HTTPException(status_code=500, detail="Internal engine error") from exc


@app.post("/v1/rations/formulate", tags=["ration"])
def formulate_ration(
    payload: FormulationRequest,
    principal: TenantPrincipal = Depends(require_tenant_context),
):
    try:
        result = formulate(payload)
        return {
            **result,
            "source_snapshot_hash": request_snapshot_hash(payload),
            "engine_version": __version__,
            "tenant_id": principal.tenant_id,
        }
    except AdinehError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected formulation error")
        raise HTTPException(status_code=500, detail="Internal engine error") from exc


@app.exception_handler(Exception)
async def unexpected_exception_handler(request, exc):
    logger.exception("Unhandled request exception", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
