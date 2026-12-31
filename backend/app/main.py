"""Health and synthetic-demo model endpoints for the research application."""

import os
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from ml.runtime import LSTMRuntime, ModelArtifactError
from pydantic import BaseModel

from backend.app.predictions import router as prediction_router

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
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )
try:
    app.state.model_runtime = LSTMRuntime.load()
except ModelArtifactError:
    app.state.model_runtime = None
app.include_router(prediction_router)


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


@app.get("/api/v1/health/ready", response_model=ReadinessResponse, tags=["health"])
def readiness() -> ReadinessResponse:
    """Report unavailable integrations without implying product readiness."""
    return ReadinessResponse(
        status="not_ready",
        checks=ReadinessChecks(
            database="not_configured",
            authentication="not_configured",
            model="connected" if app.state.model_runtime is not None else "not_available",
        ),
    )
