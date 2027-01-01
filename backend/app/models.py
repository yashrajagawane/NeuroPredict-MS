"""SQLAlchemy schema for synthetic demonstration records and provenance."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

JSON_DOCUMENT = JSON().with_variant(JSONB(), "postgresql")
AUTH_USER = Table("user", MetaData(), Column("id", Uuid, primary_key=True), schema="neon_auth")


class Base(DeclarativeBase):
    pass


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Patient(Base):
    __tablename__ = "patients"
    __table_args__ = (
        UniqueConstraint("id", "owner_user_id", name="uq_patients_id_owner"),
        CheckConstraint(
            "age_at_baseline_years IS NULL OR (age_at_baseline_years >= 0 AND age_at_baseline_years <= 120)",
            name="ck_patients_age_range",
        ),
        CheckConstraint(
            "sex IS NULL OR sex IN ('Female', 'Male', 'Unknown')", name="ck_patients_sex"
        ),
        Index("ix_patients_owner_created", "owner_user_id", "created_at"),
        Index("ix_patients_owner_label", "owner_user_id", "display_label"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    owner_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(AUTH_USER.c.id, ondelete="CASCADE"), nullable=False
    )
    display_label: Mapped[str] = mapped_column(String(120), nullable=False)
    age_at_baseline_years: Mapped[float | None] = mapped_column(Numeric(5, 2))
    sex: Mapped[str | None] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    visits: Mapped[list[Visit]] = relationship(
        back_populates="patient", cascade="all, delete-orphan", passive_deletes=True
    )
    predictions: Mapped[list[Prediction]] = relationship(
        back_populates="patient", cascade="all, delete-orphan", passive_deletes=True
    )


class Visit(Base):
    __tablename__ = "visits"
    __table_args__ = (
        ForeignKeyConstraint(
            ["patient_id", "owner_user_id"],
            ["patients.id", "patients.owner_user_id"],
            ondelete="CASCADE",
            name="fk_visits_patient_owner",
        ),
        UniqueConstraint("patient_id", "visit_number", name="uq_visits_patient_number"),
        CheckConstraint("visit_number >= 1", name="ck_visits_number_positive"),
        CheckConstraint(
            "days_from_baseline IS NULL OR days_from_baseline >= 0",
            name="ck_visits_days_nonnegative",
        ),
        CheckConstraint(
            "mri_lesion_count IS NULL OR mri_lesion_count >= 0",
            name="ck_visits_mri_count_nonnegative",
        ),
        CheckConstraint(
            "new_mri_lesions IS NULL OR new_mri_lesions >= 0", name="ck_visits_new_mri_nonnegative"
        ),
        CheckConstraint("edss IS NULL OR (edss >= 0 AND edss <= 10)", name="ck_visits_edss_range"),
        CheckConstraint(
            "fatigue IS NULL OR fatigue IN ('Yes', 'No', 'Unknown')", name="ck_visits_fatigue"
        ),
        CheckConstraint(
            "sensory_symptom IS NULL OR sensory_symptom IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_sensory",
        ),
        CheckConstraint(
            "visual_symptom IS NULL OR visual_symptom IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_visual",
        ),
        CheckConstraint(
            "motor_symptom IS NULL OR motor_symptom IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_motor",
        ),
        CheckConstraint(
            "brainstem_cerebellar_symptom IS NULL OR brainstem_cerebellar_symptom IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_brainstem",
        ),
        CheckConstraint(
            "periventricular_lesion IS NULL OR periventricular_lesion IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_periventricular",
        ),
        CheckConstraint(
            "infratentorial_lesion IS NULL OR infratentorial_lesion IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_infratentorial",
        ),
        CheckConstraint(
            "spinal_cord_lesion IS NULL OR spinal_cord_lesion IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_spinal",
        ),
        CheckConstraint(
            "ocb_status IS NULL OR ocb_status IN ('Positive', 'Negative', 'Unknown', 'Not_tested')",
            name="ck_visits_ocb",
        ),
        Index(
            "ix_visits_owner_patient_date",
            "owner_user_id",
            "patient_id",
            "visit_date",
            "visit_number",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    owner_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    visit_number: Mapped[int] = mapped_column(Integer, nullable=False)
    visit_date: Mapped[date] = mapped_column(Date, nullable=False)
    days_from_baseline: Mapped[int | None] = mapped_column(Integer)
    fatigue: Mapped[str | None] = mapped_column(String(16))
    sensory_symptom: Mapped[str | None] = mapped_column(String(16))
    visual_symptom: Mapped[str | None] = mapped_column(String(16))
    motor_symptom: Mapped[str | None] = mapped_column(String(16))
    brainstem_cerebellar_symptom: Mapped[str | None] = mapped_column(String(16))
    mri_lesion_count: Mapped[int | None] = mapped_column(Integer)
    new_mri_lesions: Mapped[int | None] = mapped_column(Integer)
    periventricular_lesion: Mapped[str | None] = mapped_column(String(16))
    infratentorial_lesion: Mapped[str | None] = mapped_column(String(16))
    spinal_cord_lesion: Mapped[str | None] = mapped_column(String(16))
    ocb_status: Mapped[str | None] = mapped_column(String(16))
    edss: Mapped[float | None] = mapped_column(Numeric(4, 2))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    patient: Mapped[Patient] = relationship(back_populates="visits")


class ModelRegistry(Base):
    __tablename__ = "model_registry"
    __table_args__ = (
        UniqueConstraint("model_version", name="uq_model_registry_version"),
        UniqueConstraint("id", "model_version", name="uq_model_registry_id_version"),
        CheckConstraint("model_name <> ''", name="ck_model_registry_name_nonempty"),
        Index("ix_model_registry_active", "is_active", "registered_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    model_version: Mapped[str] = mapped_column(String(120), nullable=False)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    model_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    preprocessing_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    dataset_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column("metadata", JSON_DOCUMENT, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=False, nullable=False)
    registered_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(AUTH_USER.c.id, ondelete="RESTRICT"), nullable=False
    )
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    predictions: Mapped[list[Prediction]] = relationship(back_populates="model")


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["patient_id", "owner_user_id"],
            ["patients.id", "patients.owner_user_id"],
            ondelete="CASCADE",
            name="fk_predictions_patient_owner",
        ),
        ForeignKeyConstraint(
            ["model_registry_id", "model_version"],
            ["model_registry.id", "model_registry.model_version"],
            ondelete="RESTRICT",
            name="fk_predictions_model_version",
        ),
        CheckConstraint("predicted_class IN ('MS', 'Non_MS')", name="ck_predictions_class"),
        CheckConstraint(
            "probability_ms >= 0 AND probability_ms <= 1", name="ck_predictions_ms_probability"
        ),
        CheckConstraint(
            "probability_non_ms >= 0 AND probability_non_ms <= 1",
            name="ck_predictions_non_ms_probability",
        ),
        CheckConstraint(
            "abs(probability_ms + probability_non_ms - 1) <= 0.000001",
            name="ck_predictions_probability_sum",
        ),
        Index("ix_predictions_owner_patient_created", "owner_user_id", "patient_id", "created_at"),
        Index("ix_predictions_model", "model_registry_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    owner_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    model_registry_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    model_version: Mapped[str] = mapped_column(String(120), nullable=False)
    model_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    preprocessing_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    predicted_class: Mapped[str] = mapped_column(String(16), nullable=False)
    probability_ms: Mapped[float] = mapped_column(Numeric(10, 9), nullable=False)
    probability_non_ms: Mapped[float] = mapped_column(Numeric(10, 9), nullable=False)
    input_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON_DOCUMENT, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    patient: Mapped[Patient] = relationship(back_populates="predictions")
    model: Mapped[ModelRegistry] = relationship(back_populates="predictions")
