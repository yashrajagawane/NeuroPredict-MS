"""Validated API schemas for owned synthetic records."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

Sex = Literal["Female", "Male", "Unknown"]
Symptom = Literal["Yes", "No", "Unknown"]
Lesion = Literal["Yes", "No", "Unknown"]
Ocb = Literal["Positive", "Negative", "Unknown", "Not_tested"]


class PatientCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_label: str = Field(min_length=1, max_length=120)
    age_at_baseline_years: float | None = Field(default=None, ge=0, le=120)
    sex: Sex | None = None


class PatientPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_label: str | None = Field(default=None, min_length=1, max_length=120)
    age_at_baseline_years: float | None = Field(default=None, ge=0, le=120)
    sex: Sex | None = None


class PatientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    display_label: str
    age_at_baseline_years: float | None
    sex: Sex | None
    created_at: datetime
    updated_at: datetime


class VisitFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    visit_number: int = Field(ge=1)
    visit_date: date
    days_from_baseline: int | None = Field(default=None, ge=0)
    fatigue: Symptom | None = None
    sensory_symptom: Symptom | None = None
    visual_symptom: Symptom | None = None
    motor_symptom: Symptom | None = None
    brainstem_cerebellar_symptom: Symptom | None = None
    mri_lesion_count: int | None = Field(default=None, ge=0)
    new_mri_lesions: int | None = Field(default=None, ge=0)
    periventricular_lesion: Lesion | None = None
    infratentorial_lesion: Lesion | None = None
    spinal_cord_lesion: Lesion | None = None
    ocb_status: Ocb | None = None
    edss: float | None = Field(default=None, ge=0, le=10)


class VisitCreate(VisitFields):
    pass


class VisitPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    visit_number: int | None = Field(default=None, ge=1)
    visit_date: date | None = None
    days_from_baseline: int | None = Field(default=None, ge=0)
    fatigue: Symptom | None = None
    sensory_symptom: Symptom | None = None
    visual_symptom: Symptom | None = None
    motor_symptom: Symptom | None = None
    brainstem_cerebellar_symptom: Symptom | None = None
    mri_lesion_count: int | None = Field(default=None, ge=0)
    new_mri_lesions: int | None = Field(default=None, ge=0)
    periventricular_lesion: Lesion | None = None
    infratentorial_lesion: Lesion | None = None
    spinal_cord_lesion: Lesion | None = None
    ocb_status: Ocb | None = None
    edss: float | None = Field(default=None, ge=0, le=10)


class VisitResponse(VisitFields):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    patient_id: UUID
    created_at: datetime


class DeleteConfirmation(BaseModel):
    confirm: Literal[True]


class PredictionResponse(BaseModel):
    id: UUID
    patient_id: UUID
    predicted_class: Literal["MS", "Non_MS"]
    probability_ms: float
    probability_non_ms: float
    model_version: str
    model_sha256: str
    preprocessing_sha256: str
    input_snapshot: dict
    created_at: datetime


class ModelRegistrationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    activate: bool = False


class ModelRegistryResponse(BaseModel):
    id: UUID
    model_version: str
    model_name: str
    model_sha256: str
    preprocessing_sha256: str
    dataset_fingerprint: str
    metadata: dict
    is_active: bool
    registered_at: datetime


class CurrentUserResponse(BaseModel):
    user_id: str
    is_admin: bool
