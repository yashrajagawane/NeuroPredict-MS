"""Research-only LSTM demonstration prediction endpoint."""

from __future__ import annotations

from datetime import date
from typing import Literal

import pandas as pd
from fastapi import APIRouter, HTTPException, Request
from ml.runtime import LSTMRuntime, ModelInputError
from pydantic import BaseModel, ConfigDict, Field, model_validator

router = APIRouter(prefix="/api/v1/predictions", tags=["research prediction"])
SymptomValue = Literal["Yes", "No", "Unknown"]
LesionValue = Literal["Yes", "No", "Unknown"]
SexValue = Literal["Female", "Male", "Unknown"]
OcbValue = Literal["Positive", "Negative", "Unknown", "Not_tested"]


class VisitInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    visit_number: int = Field(ge=1)
    visit_date: date
    days_from_baseline: int | None = Field(default=None, ge=0)
    fatigue: SymptomValue | None = None
    sensory_symptom: SymptomValue | None = None
    visual_symptom: SymptomValue | None = None
    motor_symptom: SymptomValue | None = None
    brainstem_cerebellar_symptom: SymptomValue | None = None
    mri_lesion_count: int | None = Field(default=None, ge=0)
    new_mri_lesions: int | None = Field(default=None, ge=0)
    periventricular_lesion: LesionValue | None = None
    infratentorial_lesion: LesionValue | None = None
    spinal_cord_lesion: LesionValue | None = None
    ocb_status: OcbValue | None = None
    edss: float | None = Field(default=None, ge=0, le=10)


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    age_at_baseline_years: float | None = Field(default=None, ge=0, le=120)
    sex: SexValue | None = None
    visits: list[VisitInput] = Field(min_length=2, max_length=5)

    @model_validator(mode="after")
    def validate_longitudinal_order(self) -> PredictionRequest:
        numbers = [visit.visit_number for visit in self.visits]
        expected = list(range(1, len(self.visits) + 1))
        if sorted(numbers) != expected:
            raise ValueError("visit_number values must be unique and consecutive from one")
        ordered = sorted(self.visits, key=lambda visit: visit.visit_number)
        if any(left.visit_date > right.visit_date for left, right in zip(ordered, ordered[1:])):
            raise ValueError("visit_date values must be chronological by visit_number")
        days = [
            visit.days_from_baseline for visit in ordered if visit.days_from_baseline is not None
        ]
        if any(value < 0 for value in days) or any(
            left > right for left, right in zip(days, days[1:])
        ):
            raise ValueError("days_from_baseline values must be nonnegative and chronological")
        return self

    def to_visit_frame(self) -> pd.DataFrame:
        rows = []
        for visit in self.visits:
            rows.append(
                {
                    "Patient_ID": "request-patient",
                    "Visit_ID": f"request-visit-{visit.visit_number}",
                    "Visit_Number": visit.visit_number,
                    "Visit_Date": visit.visit_date,
                    "Days_From_Baseline": visit.days_from_baseline,
                    "Age_At_Baseline_Years": self.age_at_baseline_years,
                    "Sex": self.sex,
                    "Fatigue": visit.fatigue,
                    "Sensory_Symptom": visit.sensory_symptom,
                    "Visual_Symptom": visit.visual_symptom,
                    "Motor_Symptom": visit.motor_symptom,
                    "Brainstem_Cerebellar_Symptom": visit.brainstem_cerebellar_symptom,
                    "MRI_Lesion_Count": visit.mri_lesion_count,
                    "New_MRI_Lesions": visit.new_mri_lesions,
                    "Periventricular_Lesion": visit.periventricular_lesion,
                    "Infratentorial_Lesion": visit.infratentorial_lesion,
                    "Spinal_Cord_Lesion": visit.spinal_cord_lesion,
                    "OCB_Status": visit.ocb_status,
                    "EDSS": visit.edss,
                }
            )
        return pd.DataFrame(rows)


class ProbabilityResponse(BaseModel):
    non_ms: float = Field(ge=0, le=1, serialization_alias="Non_MS")
    ms: float = Field(ge=0, le=1, serialization_alias="MS")


class PredictionResponse(BaseModel):
    predicted_class: Literal["MS", "Non_MS"]
    probabilities: ProbabilityResponse
    model_version: str
    intended_use: Literal[
        "Synthetic technical demonstration only; not clinical diagnosis or validation."
    ] = "Synthetic technical demonstration only; not clinical diagnosis or validation."


def _runtime(request: Request) -> LSTMRuntime:
    runtime = getattr(request.app.state, "model_runtime", None)
    if runtime is None:
        raise HTTPException(status_code=503, detail="Demonstration model is unavailable.")
    return runtime


@router.post("/ms-classification", response_model=PredictionResponse)
def predict_ms_classification(
    payload: PredictionRequest,
    request: Request,
) -> PredictionResponse:
    """Return a synthetic-demo MS/Non-MS classification and probabilities."""

    try:
        result = _runtime(request).predict(payload.to_visit_frame())
    except ModelInputError as error:
        raise HTTPException(
            status_code=422, detail="Longitudinal clinical input is invalid."
        ) from error
    return PredictionResponse(
        predicted_class=result["predicted_class"],
        probabilities=ProbabilityResponse(
            non_ms=result["probabilities"]["Non_MS"],
            ms=result["probabilities"]["MS"],
        ),
        model_version=result["model_version"],
    )
