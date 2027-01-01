"""Read model provenance and admin-only registration of the loaded artifact."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from ml.runtime import LSTMRuntime
from sqlalchemy import select, update

from backend.app.auth import require_admin
from backend.app.dependencies import CurrentUser, UserSession
from backend.app.models import ModelRegistry
from backend.app.schemas import ModelRegistrationRequest, ModelRegistryResponse

router = APIRouter(prefix="/api/v1/models", tags=["model registry"])


def _public_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    training_data = metadata.get("training_dataset", {})
    return {
        key: metadata[key]
        for key in (
            "model_name",
            "model_version",
            "intended_use",
            "model_config",
            "evaluation_metadata",
            "software_versions",
            "trained_at_utc",
        )
        if key in metadata
    } | {
        "training_dataset": {
            key: training_data[key] for key in ("kind", "target", "sha256") if key in training_data
        }
    }


def _response(row: ModelRegistry) -> ModelRegistryResponse:
    return ModelRegistryResponse(
        id=row.id,
        model_version=row.model_version,
        model_name=row.model_name,
        model_sha256=row.model_sha256,
        preprocessing_sha256=row.preprocessing_sha256,
        dataset_fingerprint=row.dataset_fingerprint,
        metadata=_public_metadata(row.metadata_json),
        is_active=row.is_active,
        registered_at=row.registered_at,
    )


@router.get("", response_model=list[ModelRegistryResponse])
def list_models(session: UserSession, user: CurrentUser) -> list[ModelRegistryResponse]:
    rows = session.scalars(select(ModelRegistry).order_by(ModelRegistry.registered_at.desc()))
    return [_response(row) for row in rows]


@router.post(
    "/register-current", response_model=ModelRegistryResponse, status_code=status.HTTP_201_CREATED
)
def register_current_model(
    payload: ModelRegistrationRequest,
    request: Request,
    session: UserSession,
    user: CurrentUser,
) -> ModelRegistryResponse:
    require_admin(user)
    runtime: LSTMRuntime | None = getattr(request.app.state, "model_runtime", None)
    if runtime is None:
        raise HTTPException(status_code=503, detail="Demonstration model is unavailable.")
    metadata = runtime.metadata
    hashes = metadata.get("artifact_sha256", {})
    model_hash = hashes.get("lstm.keras")
    preprocessing_hash = hashes.get("preprocessing.joblib")
    dataset_hash = metadata.get("training_dataset", {}).get("sha256")
    if not all(
        isinstance(value, str) and len(value) == 64
        for value in (model_hash, preprocessing_hash, dataset_hash)
    ):
        raise HTTPException(status_code=503, detail="Model provenance metadata is unavailable.")
    row = session.scalar(
        select(ModelRegistry).where(ModelRegistry.model_version == metadata["model_version"])
    )
    if row is not None and (
        row.model_sha256 != model_hash or row.preprocessing_sha256 != preprocessing_hash
    ):
        raise HTTPException(
            status_code=409,
            detail="This model version is already registered with different checksums.",
        )
    if row is None:
        row = ModelRegistry(
            model_version=metadata["model_version"],
            model_name=metadata["model_name"],
            model_sha256=model_hash,
            preprocessing_sha256=preprocessing_hash,
            dataset_fingerprint=dataset_hash,
            metadata_json=metadata,
            is_active=False,
            registered_by=user.id,
        )
        session.add(row)
        session.flush()
    if payload.activate:
        session.execute(update(ModelRegistry).values(is_active=False))
        row.is_active = True
        session.flush()
    return _response(row)


@router.patch("/{model_version}/activate", response_model=ModelRegistryResponse)
def activate_model(
    model_version: str,
    request: Request,
    session: UserSession,
    user: CurrentUser,
) -> ModelRegistryResponse:
    require_admin(user)
    runtime: LSTMRuntime | None = getattr(request.app.state, "model_runtime", None)
    if runtime is None:
        raise HTTPException(status_code=503, detail="Demonstration model is unavailable.")
    artifact_hashes = runtime.metadata.get("artifact_sha256", {})
    current_hashes = (
        artifact_hashes.get("lstm.keras"),
        artifact_hashes.get("preprocessing.joblib"),
    )
    row = session.scalar(
        select(ModelRegistry).where(ModelRegistry.model_version == model_version).with_for_update()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Model version not found.")
    if (row.model_sha256, row.preprocessing_sha256) != current_hashes:
        raise HTTPException(
            status_code=409,
            detail="Only the model bundle currently loaded by this API can be activated.",
        )
    session.execute(update(ModelRegistry).values(is_active=False))
    row.is_active = True
    session.flush()
    return _response(row)


@router.patch("/{model_version}/deactivate", response_model=ModelRegistryResponse)
def deactivate_model(
    model_version: str, session: UserSession, user: CurrentUser
) -> ModelRegistryResponse:
    require_admin(user)
    row = session.scalar(
        select(ModelRegistry).where(ModelRegistry.model_version == model_version).with_for_update()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Model version not found.")
    row.is_active = False
    session.flush()
    return _response(row)
