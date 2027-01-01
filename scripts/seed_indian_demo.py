"""Create five explicitly fictional demonstration histories for the configured user.

Run after loading backend environment variables. Uses the restricted runtime role,
RLS transaction context and the same schemas and creation functions as the API.
Existing matching labels are never changed; mismatches cause a full rollback.
"""

from __future__ import annotations

import os
from datetime import date, timedelta
from uuid import UUID

from backend.app.auth import AuthenticatedUser
from backend.app.db import get_session_factory, set_request_user
from backend.app.models import Patient, Visit
from backend.app.predictions import PredictionRequest
from backend.app.routers.patients import create_patient
from backend.app.routers.visits import create_visit
from backend.app.schemas import PatientCreate, VisitCreate
from sqlalchemy import select, text


def histories():
    # Dates, observations and identities below are fictional, not source records.
    specs = [
        (
            "Aarav Sharma",
            29,
            "Male",
            date(2022, 1, 11),
            [3, 4, 4, 5],
            [1, 1, 0, 1],
            [1.0, 1.5, 1.5, 2.0],
            "Positive",
        ),
        (
            "Ananya Deshmukh",
            34,
            "Female",
            date(2022, 2, 14),
            [2, 2, 3, 3],
            [0, 0, 1, 0],
            [1.5, 1.5, 2.0, 2.0],
            "Positive",
        ),
        (
            "Rohan Patil",
            39,
            "Male",
            date(2022, 3, 17),
            [0, 0, 1, 1],
            [0, 0, 1, 0],
            [0.0, 0.0, 0.5, 0.5],
            "Negative",
        ),
        (
            "Priya Kulkarni",
            31,
            "Female",
            date(2022, 4, 20),
            [4, 4, 5],
            [1, 0, 1],
            [2.0, 2.0, 2.5],
            "Positive",
        ),
        (
            "Aditya Joshi",
            27,
            "Male",
            date(2022, 5, 23),
            [1, 1, 1],
            [0, 0, 0],
            [0.5, 0.5, 0.5],
            "Not_tested",
        ),
    ]
    for name, age, sex, baseline, lesions, new, edss, ocb in specs:
        patient = PatientCreate(
            display_label=f"{name} (Synthetic Demo)", age_at_baseline_years=age, sex=sex
        )
        visits = []
        for i, count in enumerate(lesions):
            days = i * 180
            visits.append(
                VisitCreate(
                    visit_number=i + 1,
                    visit_date=baseline + timedelta(days=days),
                    days_from_baseline=days,
                    fatigue="Yes" if edss[i] >= 1.5 else "No",
                    sensory_symptom="Yes" if count >= 2 else "No",
                    visual_symptom="Yes" if name == "Ananya Deshmukh" and i < 2 else "No",
                    motor_symptom="Yes" if edss[i] >= 2 else "No",
                    brainstem_cerebellar_symptom="Yes"
                    if name == "Priya Kulkarni" and i == 2
                    else "No",
                    mri_lesion_count=count,
                    new_mri_lesions=new[i],
                    periventricular_lesion="Yes" if count >= 2 else "No",
                    infratentorial_lesion="Yes" if count >= 4 else "No",
                    spinal_cord_lesion="Yes" if name == "Priya Kulkarni" else "No",
                    ocb_status=ocb,
                    edss=edss[i],
                )
            )
        PredictionRequest(
            age_at_baseline_years=age, sex=sex, visits=[v.model_dump() for v in visits]
        )
        yield patient, visits


def main():
    ids = [
        value.strip()
        for value in os.environ.get("NEUROPREDICT_MS_ADMIN_USER_IDS", "").split(",")
        if value.strip()
    ]
    if len(ids) != 1:
        raise RuntimeError("Exactly one configured administrator UUID is required for this seed.")
    user = AuthenticatedUser(UUID(ids[0]))
    factory = get_session_factory()
    if factory is None:
        raise RuntimeError("DATABASE_URL is not configured.")
    plans = list(histories())
    with factory.begin() as session:
        set_request_user(session, user.id)
        session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
            {"key": f"indian-demo-v1:{user.id}"},
        )
        for payload, expected in plans:
            existing = list(
                session.scalars(
                    select(Patient).where(
                        Patient.owner_user_id == user.id,
                        Patient.display_label == payload.display_label,
                    )
                )
            )
            if len(existing) > 1:
                raise RuntimeError(
                    f"Multiple records match {payload.display_label}; no changes committed."
                )
            if existing:
                patient = existing[0]
                visits = list(
                    session.scalars(
                        select(Visit)
                        .where(Visit.patient_id == patient.id, Visit.owner_user_id == user.id)
                        .order_by(Visit.visit_number)
                    )
                )
                if (
                    float(patient.age_at_baseline_years or -1) != payload.age_at_baseline_years
                    or patient.sex != payload.sex
                    or len(visits) != len(expected)
                    or any(
                        any(
                            getattr(actual, field) != value
                            for field, value in wanted.model_dump().items()
                        )
                        for actual, wanted in zip(visits, expected)
                    )
                ):
                    raise RuntimeError(
                        f"Existing {payload.display_label} differs; no changes committed."
                    )
                result = "existing"
            else:
                patient = create_patient(payload, session, user)
                for visit in expected:
                    create_visit(patient.id, visit, session, user)
                result = "created"
            print(f"{payload.display_label} | {patient.id} | {len(expected)} visits | {result}")
    print("Transaction committed.")


if __name__ == "__main__":
    main()
