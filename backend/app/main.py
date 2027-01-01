"""Health and synthetic-demo model endpoints for the research application."""

import os
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from ml.runtime import LSTMRuntime, ModelArtifactError
from pydantic import BaseModel
from sqlalchemy import select, text

from backend.app.auth import _jwks_client
from backend.app.db import get_engine
from backend.app.dependencies import CurrentUser, UserSession
from backend.app.models import ModelRegistry, Patient, Visit
from backend.app.predictions import router as prediction_router
from backend.app.routers.models import router as models_router
from backend.app.routers.patients import router as patients_router
from backend.app.routers.prediction_history import global_router as prediction_history_list_router
from backend.app.routers.prediction_history import router as prediction_history_router
from backend.app.routers.users import router as users_router
from backend.app.routers.visits import router as visits_router

app = FastAPI(
    title="NeuroPredict MS Research API",
    version="0.2.0",
    description=(
        "Research and educational API with a synthetic-data MS vs Non-MS demonstration endpoint. "
        "Predictions are not clinical diagnoses or validation."
    ),
)
cors_origins = [
    origin.strip()
    for origin in os.getenv("NEUROPREDICT_MS_CORS_ORIGINS", "").split(",")
    if origin.strip()
]
if cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "Authorization"],
    )
try:
    app.state.model_runtime = LSTMRuntime.load()
except ModelArtifactError:
    app.state.model_runtime = None
app.include_router(prediction_router)
app.include_router(users_router)
app.include_router(patients_router)
app.include_router(visits_router)
app.include_router(models_router)
app.include_router(prediction_history_router)
app.include_router(prediction_history_list_router)


class LivenessResponse(BaseModel):
    status: Literal["ok"]


class ReadinessChecks(BaseModel):
    database: Literal["connected", "not_configured", "not_available"]
    authentication: Literal["connected", "not_configured", "not_available"]
    model: Literal["connected", "not_configured", "not_available"]


class ReadinessResponse(BaseModel):
    status: Literal["ready", "not_ready"]
    checks: ReadinessChecks


@app.get("/api/v1/health/live", response_model=LivenessResponse, tags=["health"])
def liveness() -> LivenessResponse:
    """Report that the API process can serve requests."""
    return LivenessResponse(status="ok")


@app.get("/api/v1/health/workspace", tags=["health"])
def workspace_readiness(session: UserSession, user: CurrentUser) -> dict:
    """Check authenticated access and the active registry against the loaded bundle."""
    session.execute(select(Patient.id).limit(1)).first()
    session.execute(select(Visit.id).limit(1)).first()
    active = session.scalar(select(ModelRegistry).where(ModelRegistry.is_active.is_(True)))
    runtime = app.state.model_runtime
    hashes = runtime.metadata.get("artifact_sha256", {}) if runtime else {}
    matches = bool(
        active
        and runtime
        and active.model_version == runtime.metadata.get("model_version")
        and active.model_sha256 == hashes.get("lstm.keras")
        and active.preprocessing_sha256 == hashes.get("preprocessing.joblib")
    )
    return {
        "session": "connected",
        "patient_api": "connected",
        "visit_api": "connected",
        "registry": "connected",
        "active_model": "connected" if matches else "not_available",
        "prediction_service": "connected" if matches else "not_available",
    }


@app.get("/api/v1/health/ready", response_model=ReadinessResponse, tags=["health"])
def readiness() -> ReadinessResponse:
    """Check configured services without returning connection or auth details."""
    database_status: Literal["connected", "not_configured", "not_available"] = "not_configured"
    try:
        engine = get_engine()
    except Exception:
        engine = None
        database_status = "not_available"
    if engine is not None:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            database_status = "connected"
        except Exception:
            database_status = "not_available"

    jwks_url = os.getenv("NEON_AUTH_JWKS_URL", "").strip()
    issuer = os.getenv("NEON_AUTH_ISSUER", "").strip()
    if not jwks_url or not issuer:
        authentication_status: Literal["connected", "not_configured", "not_available"] = (
            "not_configured"
        )
    else:
        try:
            _jwks_client(jwks_url).get_signing_keys()
            authentication_status = "connected"
        except Exception:
            authentication_status = "not_available"

    model_status: Literal["connected", "not_configured", "not_available"] = (
        "connected" if app.state.model_runtime is not None else "not_available"
    )
    # This public probe cannot inspect the RLS-protected registry or an authenticated session.
    # Full workspace readiness is determined by /health/workspace.
    ready = False
    return ReadinessResponse(
        status="ready" if ready else "not_ready",
        checks=ReadinessChecks(
            database=database_status,
            authentication=authentication_status,
            model=model_status,
        ),
    )
