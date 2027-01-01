"""Patient-scoped prediction execution and immutable history."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from ml.runtime import LSTMRuntime, ModelInputError
from sqlalchemy import select

from backend.app.dependencies import CurrentUser, UserSession
from backend.app.models import ModelRegistry, Patient, Prediction, Visit
from backend.app.predictions import PredictionRequest
from backend.app.schemas import PredictionResponse

router = APIRouter(prefix="/api/v1/patients/{patient_id}/predictions", tags=["prediction history"])
global_router = APIRouter(prefix="/api/v1/predictions", tags=["prediction history"])


def _response(row: Prediction) -> PredictionResponse:
    return PredictionResponse(
        id=row.id,
        patient_id=row.patient_id,
        predicted_class=row.predicted_class,
        probability_ms=float(row.probability_ms),
        probability_non_ms=float(row.probability_non_ms),
        model_version=row.model_version,
        model_sha256=row.model_sha256,
        preprocessing_sha256=row.preprocessing_sha256,
        input_snapshot=row.input_snapshot,
        created_at=row.created_at,
    )


@router.post("", response_model=PredictionResponse, status_code=201)
def create_prediction(
    patient_id: UUID,
    request: Request,
    session: UserSession,
    user: CurrentUser,
) -> PredictionResponse:
    patient = session.scalar(
        select(Patient)
        .where(Patient.id == patient_id, Patient.owner_user_id == user.id)
        .with_for_update()
    )
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found.")
    visits = list(
        session.scalars(
            select(Visit)
            .where(Visit.patient_id == patient_id, Visit.owner_user_id == user.id)
            .order_by(Visit.visit_number, Visit.visit_date)
        )
    )
    if not 2 <= len(visits) <= 5:
        raise HTTPException(status_code=422, detail="Prediction requires two to five visits.")
    payload_data = {
        "age_at_baseline_years": patient.age_at_baseline_years,
        "sex": patient.sex,
        "visits": [
            {
                "visit_number": visit.visit_number,
                "visit_date": visit.visit_date,
                "days_from_baseline": visit.days_from_baseline,
                "fatigue": visit.fatigue,
                "sensory_symptom": visit.sensory_symptom,
                "visual_symptom": visit.visual_symptom,
                "motor_symptom": visit.motor_symptom,
                "brainstem_cerebellar_symptom": visit.brainstem_cerebellar_symptom,
                "mri_lesion_count": visit.mri_lesion_count,
                "new_mri_lesions": visit.new_mri_lesions,
                "periventricular_lesion": visit.periventricular_lesion,
                "infratentorial_lesion": visit.infratentorial_lesion,
                "spinal_cord_lesion": visit.spinal_cord_lesion,
                "ocb_status": visit.ocb_status,
                "edss": visit.edss,
            }
            for visit in visits
        ],
    }
    try:
        payload = PredictionRequest.model_validate(payload_data)
    except Exception as error:
        raise HTTPException(
            status_code=422, detail="Patient visit history is invalid for prediction."
        ) from error

    runtime: LSTMRuntime | None = getattr(request.app.state, "model_runtime", None)
    if runtime is None:
        raise HTTPException(status_code=503, detail="Demonstration model is unavailable.")
    registry = session.scalar(
        select(ModelRegistry).where(
            ModelRegistry.model_version == runtime.metadata.get("model_version"),
            ModelRegistry.is_active.is_(True),
        )
    )
    if registry is None:
        raise HTTPException(status_code=503, detail="No active registered model is available.")
    artifact_hashes = runtime.metadata.get("artifact_sha256", {})
    model_hash = artifact_hashes.get("lstm.keras")
    preprocessing_hash = artifact_hashes.get("preprocessing.joblib")
    if (registry.model_sha256, registry.preprocessing_sha256) != (model_hash, preprocessing_hash):
        raise HTTPException(
            status_code=503, detail="Active model artifacts do not match the loaded model."
        )

    try:
        result = runtime.predict(payload.to_visit_frame())
    except ModelInputError as error:
        raise HTTPException(
            status_code=422, detail="Patient visit history is invalid for prediction."
        ) from error
    snapshot = payload.model_dump(mode="json")
    row = Prediction(
        patient_id=patient.id,
        owner_user_id=user.id,
        model_registry_id=registry.id,
        model_version=registry.model_version,
        model_sha256=registry.model_sha256,
        preprocessing_sha256=registry.preprocessing_sha256,
        predicted_class=result["predicted_class"],
        probability_ms=result["probabilities"]["MS"],
        probability_non_ms=result["probabilities"]["Non_MS"],
        input_snapshot=snapshot,
    )
    session.add(row)
    session.flush()
    return _response(row)


@router.get("", response_model=list[PredictionResponse])
def list_predictions(
    patient_id: UUID,
    session: UserSession,
    user: CurrentUser,
) -> list[PredictionResponse]:
    patient = session.scalar(
        select(Patient.id).where(Patient.id == patient_id, Patient.owner_user_id == user.id)
    )
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found.")
    rows = session.scalars(
        select(Prediction)
        .where(Prediction.patient_id == patient_id, Prediction.owner_user_id == user.id)
        .order_by(Prediction.created_at.desc())
    )
    return [_response(row) for row in rows]


@router.get("/{prediction_id}", response_model=PredictionResponse)
def get_prediction(
    patient_id: UUID,
    prediction_id: UUID,
    session: UserSession,
    user: CurrentUser,
) -> PredictionResponse:
    row = session.scalar(
        select(Prediction).where(
            Prediction.id == prediction_id,
            Prediction.patient_id == patient_id,
            Prediction.owner_user_id == user.id,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Prediction not found.")
    return _response(row)


@global_router.get("", response_model=list[PredictionResponse])
def list_all_predictions(
    session: UserSession,
    user: CurrentUser,
    limit: int = 50,
    offset: int = 0,
) -> list[PredictionResponse]:
    if not 1 <= limit <= 100 or offset < 0:
        raise HTTPException(status_code=422, detail="Pagination values are invalid.")
    rows = session.scalars(
        select(Prediction)
        .where(Prediction.owner_user_id == user.id)
        .order_by(Prediction.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return [_response(row) for row in rows]
