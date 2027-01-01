"""Owner-scoped chronological clinical visit CRUD."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select

from backend.app.dependencies import CurrentUser, UserSession
from backend.app.models import Patient, Visit
from backend.app.schemas import VisitCreate, VisitPatch, VisitResponse

router = APIRouter(prefix="/api/v1/patients/{patient_id}/visits", tags=["visits"])


def _patient(
    session: UserSession, patient_id: UUID, owner_id: str, *, lock: bool = False
) -> Patient:
    statement = select(Patient).where(Patient.id == patient_id, Patient.owner_user_id == owner_id)
    if lock:
        statement = statement.with_for_update()
    patient = session.scalar(statement)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found.")
    return patient


def _ordered(session: UserSession, patient_id: UUID, owner_id: str) -> list[Visit]:
    return list(
        session.scalars(
            select(Visit)
            .where(Visit.patient_id == patient_id, Visit.owner_user_id == owner_id)
            .order_by(Visit.visit_number, Visit.visit_date)
        )
    )


def _validate_order(visits: list[Visit]) -> None:
    ordered = sorted(visits, key=lambda item: item.visit_number)
    if any(left.visit_date > right.visit_date for left, right in zip(ordered, ordered[1:])):
        raise HTTPException(
            status_code=422, detail="Visit dates must be chronological by visit number."
        )
    days = [visit.days_from_baseline for visit in ordered if visit.days_from_baseline is not None]
    if any(left > right for left, right in zip(days, days[1:])):
        raise HTTPException(status_code=422, detail="Days from baseline must be chronological.")


@router.get("", response_model=list[VisitResponse])
def list_visits(patient_id: UUID, session: UserSession, user: CurrentUser) -> list[Visit]:
    _patient(session, patient_id, user.id)
    return _ordered(session, patient_id, user.id)


@router.post("", response_model=VisitResponse, status_code=status.HTTP_201_CREATED)
def create_visit(
    patient_id: UUID,
    payload: VisitCreate,
    session: UserSession,
    user: CurrentUser,
) -> Visit:
    _patient(session, patient_id, user.id, lock=True)
    visit = Visit(patient_id=patient_id, owner_user_id=user.id, **payload.model_dump())
    session.add(visit)
    session.flush()
    _validate_order(_ordered(session, patient_id, user.id))
    return visit


@router.patch("/{visit_id}", response_model=VisitResponse)
def update_visit(
    patient_id: UUID,
    visit_id: UUID,
    payload: VisitPatch,
    session: UserSession,
    user: CurrentUser,
) -> Visit:
    _patient(session, patient_id, user.id, lock=True)
    visit = session.scalar(
        select(Visit)
        .where(
            Visit.id == visit_id,
            Visit.patient_id == patient_id,
            Visit.owner_user_id == user.id,
        )
        .with_for_update()
    )
    if visit is None:
        raise HTTPException(status_code=404, detail="Visit not found.")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="At least one field must be provided.")
    if any(changes.get(field, "valid") is None for field in ("visit_number", "visit_date")):
        raise HTTPException(status_code=422, detail="visit_number and visit_date cannot be null.")
    for key, value in changes.items():
        setattr(visit, key, value)
    session.flush()
    _validate_order(_ordered(session, patient_id, user.id))
    return visit


@router.delete("/{visit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_visit(
    patient_id: UUID,
    visit_id: UUID,
    session: UserSession,
    user: CurrentUser,
) -> Response:
    _patient(session, patient_id, user.id, lock=True)
    visit = session.scalar(
        select(Visit)
        .where(
            Visit.id == visit_id,
            Visit.patient_id == patient_id,
            Visit.owner_user_id == user.id,
        )
        .with_for_update()
    )
    if visit is None:
        raise HTTPException(status_code=404, detail="Visit not found.")
    session.delete(visit)
    session.flush()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
