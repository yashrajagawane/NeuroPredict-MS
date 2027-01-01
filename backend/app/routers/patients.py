"""Owner-scoped patient CRUD."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import select

from backend.app.dependencies import CurrentUser, UserSession
from backend.app.models import Patient
from backend.app.schemas import DeleteConfirmation, PatientCreate, PatientPatch, PatientResponse

router = APIRouter(prefix="/api/v1/patients", tags=["patients"])


def _get_patient(
    session: UserSession, patient_id: UUID, owner_id: str, *, lock: bool = False
) -> Patient:
    statement = select(Patient).where(Patient.id == patient_id, Patient.owner_user_id == owner_id)
    if lock:
        statement = statement.with_for_update()
    patient = session.scalar(statement)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found.")
    return patient


@router.get("", response_model=list[PatientResponse])
def list_patients(
    session: UserSession,
    user: CurrentUser,
    search: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[Patient]:
    statement = select(Patient).where(Patient.owner_user_id == user.id)
    if search and search.strip():
        statement = statement.where(Patient.display_label.ilike(f"%{search.strip()}%"))
    return list(
        session.scalars(statement.order_by(Patient.created_at.desc()).limit(limit).offset(offset))
    )


@router.post("", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
def create_patient(payload: PatientCreate, session: UserSession, user: CurrentUser) -> Patient:
    patient = Patient(owner_user_id=user.id, **payload.model_dump())
    session.add(patient)
    session.flush()
    return patient


@router.get("/{patient_id}", response_model=PatientResponse)
def get_patient(patient_id: UUID, session: UserSession, user: CurrentUser) -> Patient:
    return _get_patient(session, patient_id, user.id)


@router.patch("/{patient_id}", response_model=PatientResponse)
def update_patient(
    patient_id: UUID,
    payload: PatientPatch,
    session: UserSession,
    user: CurrentUser,
) -> Patient:
    patient = _get_patient(session, patient_id, user.id, lock=True)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="At least one field must be provided.")
    if changes.get("display_label", "valid") is None:
        raise HTTPException(status_code=422, detail="display_label cannot be null.")
    for key, value in changes.items():
        setattr(patient, key, value)
    session.flush()
    return patient


@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_patient(
    patient_id: UUID,
    confirmation: DeleteConfirmation,
    session: UserSession,
    user: CurrentUser,
) -> Response:
    _ = confirmation
    patient = _get_patient(session, patient_id, user.id, lock=True)
    session.delete(patient)
    session.flush()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
