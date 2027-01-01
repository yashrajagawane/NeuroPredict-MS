"""Create owner-scoped synthetic application tables and RLS policies."""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261231_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "patients",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("display_label", sa.String(length=120), nullable=False),
        sa.Column("age_at_baseline_years", sa.Numeric(5, 2), nullable=True),
        sa.Column("sex", sa.String(length=16), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "age_at_baseline_years IS NULL OR (age_at_baseline_years >= 0 AND age_at_baseline_years <= 120)",
            name="ck_patients_age_range",
        ),
        sa.CheckConstraint(
            "sex IS NULL OR sex IN ('Female', 'Male', 'Unknown')", name="ck_patients_sex"
        ),
        sa.ForeignKeyConstraint(["owner_user_id"], ["neon_auth.user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "owner_user_id", name="uq_patients_id_owner"),
    )
    op.create_index("ix_patients_owner_created", "patients", ["owner_user_id", "created_at"])
    op.create_index("ix_patients_owner_label", "patients", ["owner_user_id", "display_label"])

    op.create_table(
        "visits",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("patient_id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("visit_number", sa.Integer(), nullable=False),
        sa.Column("visit_date", sa.Date(), nullable=False),
        sa.Column("days_from_baseline", sa.Integer(), nullable=True),
        sa.Column("fatigue", sa.String(length=16), nullable=True),
        sa.Column("sensory_symptom", sa.String(length=16), nullable=True),
        sa.Column("visual_symptom", sa.String(length=16), nullable=True),
        sa.Column("motor_symptom", sa.String(length=16), nullable=True),
        sa.Column("brainstem_cerebellar_symptom", sa.String(length=16), nullable=True),
        sa.Column("mri_lesion_count", sa.Integer(), nullable=True),
        sa.Column("new_mri_lesions", sa.Integer(), nullable=True),
        sa.Column("periventricular_lesion", sa.String(length=16), nullable=True),
        sa.Column("infratentorial_lesion", sa.String(length=16), nullable=True),
        sa.Column("spinal_cord_lesion", sa.String(length=16), nullable=True),
        sa.Column("ocb_status", sa.String(length=16), nullable=True),
        sa.Column("edss", sa.Numeric(4, 2), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("visit_number >= 1", name="ck_visits_number_positive"),
        sa.CheckConstraint(
            "days_from_baseline IS NULL OR days_from_baseline >= 0",
            name="ck_visits_days_nonnegative",
        ),
        sa.CheckConstraint(
            "mri_lesion_count IS NULL OR mri_lesion_count >= 0",
            name="ck_visits_mri_count_nonnegative",
        ),
        sa.CheckConstraint(
            "new_mri_lesions IS NULL OR new_mri_lesions >= 0", name="ck_visits_new_mri_nonnegative"
        ),
        sa.CheckConstraint(
            "edss IS NULL OR (edss >= 0 AND edss <= 10)", name="ck_visits_edss_range"
        ),
        sa.CheckConstraint(
            "fatigue IS NULL OR fatigue IN ('Yes', 'No', 'Unknown')", name="ck_visits_fatigue"
        ),
        sa.CheckConstraint(
            "sensory_symptom IS NULL OR sensory_symptom IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_sensory",
        ),
        sa.CheckConstraint(
            "visual_symptom IS NULL OR visual_symptom IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_visual",
        ),
        sa.CheckConstraint(
            "motor_symptom IS NULL OR motor_symptom IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_motor",
        ),
        sa.CheckConstraint(
            "brainstem_cerebellar_symptom IS NULL OR brainstem_cerebellar_symptom IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_brainstem",
        ),
        sa.CheckConstraint(
            "periventricular_lesion IS NULL OR periventricular_lesion IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_periventricular",
        ),
        sa.CheckConstraint(
            "infratentorial_lesion IS NULL OR infratentorial_lesion IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_infratentorial",
        ),
        sa.CheckConstraint(
            "spinal_cord_lesion IS NULL OR spinal_cord_lesion IN ('Yes', 'No', 'Unknown')",
            name="ck_visits_spinal",
        ),
        sa.CheckConstraint(
            "ocb_status IS NULL OR ocb_status IN ('Positive', 'Negative', 'Unknown', 'Not_tested')",
            name="ck_visits_ocb",
        ),
        sa.ForeignKeyConstraint(
            ["patient_id", "owner_user_id"],
            ["patients.id", "patients.owner_user_id"],
            ondelete="CASCADE",
            name="fk_visits_patient_owner",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("patient_id", "visit_number", name="uq_visits_patient_number"),
    )
    op.create_index(
        "ix_visits_owner_patient_date",
        "visits",
        ["owner_user_id", "patient_id", "visit_date", "visit_number"],
    )

    op.create_table(
        "model_registry",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("model_version", sa.String(length=120), nullable=False),
        sa.Column("model_name", sa.String(length=120), nullable=False),
        sa.Column("model_sha256", sa.String(length=64), nullable=False),
        sa.Column("preprocessing_sha256", sa.String(length=64), nullable=False),
        sa.Column("dataset_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("registered_by", sa.Uuid(), nullable=False),
        sa.Column("registered_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("model_name <> ''", name="ck_model_registry_name_nonempty"),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["registered_by"], ["neon_auth.user.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("model_version", name="uq_model_registry_version"),
        sa.UniqueConstraint("id", "model_version", name="uq_model_registry_id_version"),
    )
    op.create_index("ix_model_registry_active", "model_registry", ["is_active", "registered_at"])
    op.create_index(
        "uq_model_registry_single_active",
        "model_registry",
        ["is_active"],
        unique=True,
        postgresql_where=sa.text("is_active"),
    )

    op.create_table(
        "predictions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("patient_id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("model_registry_id", sa.Uuid(), nullable=False),
        sa.Column("model_version", sa.String(length=120), nullable=False),
        sa.Column("model_sha256", sa.String(length=64), nullable=False),
        sa.Column("preprocessing_sha256", sa.String(length=64), nullable=False),
        sa.Column("predicted_class", sa.String(length=16), nullable=False),
        sa.Column("probability_ms", sa.Numeric(10, 9), nullable=False),
        sa.Column("probability_non_ms", sa.Numeric(10, 9), nullable=False),
        sa.Column("input_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("predicted_class IN ('MS', 'Non_MS')", name="ck_predictions_class"),
        sa.CheckConstraint(
            "probability_ms >= 0 AND probability_ms <= 1", name="ck_predictions_ms_probability"
        ),
        sa.CheckConstraint(
            "probability_non_ms >= 0 AND probability_non_ms <= 1",
            name="ck_predictions_non_ms_probability",
        ),
        sa.CheckConstraint(
            "abs(probability_ms + probability_non_ms - 1) <= 0.000001",
            name="ck_predictions_probability_sum",
        ),
        sa.ForeignKeyConstraint(
            ["patient_id", "owner_user_id"],
            ["patients.id", "patients.owner_user_id"],
            ondelete="CASCADE",
            name="fk_predictions_patient_owner",
        ),
        sa.ForeignKeyConstraint(
            ["model_registry_id", "model_version"],
            ["model_registry.id", "model_registry.model_version"],
            ondelete="RESTRICT",
            name="fk_predictions_model_version",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_predictions_owner_patient_created",
        "predictions",
        ["owner_user_id", "patient_id", "created_at"],
    )
    op.create_index("ix_predictions_model", "predictions", ["model_registry_id"])

    for table in ("patients", "visits", "predictions", "model_registry"):
        op.execute(sa.text(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY'))
        op.execute(sa.text(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY'))

    op.execute(
        "CREATE POLICY patients_owner ON patients USING (owner_user_id = NULLIF(current_setting('app.user_id', true), '')::uuid) "
        "WITH CHECK (owner_user_id = NULLIF(current_setting('app.user_id', true), '')::uuid)"
    )
    op.execute(
        "CREATE POLICY visits_owner ON visits USING (owner_user_id = NULLIF(current_setting('app.user_id', true), '')::uuid) "
        "WITH CHECK (owner_user_id = NULLIF(current_setting('app.user_id', true), '')::uuid)"
    )
    op.execute(
        "CREATE POLICY predictions_owner_select ON predictions FOR SELECT "
        "USING (owner_user_id = NULLIF(current_setting('app.user_id', true), '')::uuid)"
    )
    op.execute(
        "CREATE POLICY predictions_owner_insert ON predictions FOR INSERT "
        "WITH CHECK (owner_user_id = NULLIF(current_setting('app.user_id', true), '')::uuid)"
    )
    op.execute(
        "CREATE POLICY model_registry_authenticated_read ON model_registry FOR SELECT "
        "USING (NULLIF(current_setting('app.user_id', true), '') IS NOT NULL)"
    )
    op.execute(
        "CREATE POLICY model_registry_admin_write ON model_registry FOR ALL "
        "USING (current_setting('app.is_admin', true) = 'true') "
        "WITH CHECK (current_setting('app.is_admin', true) = 'true')"
    )


def downgrade() -> None:
    op.drop_table("predictions")
    op.drop_index("ix_model_registry_active", table_name="model_registry")
    op.drop_index("uq_model_registry_single_active", table_name="model_registry")
    op.drop_table("model_registry")
    op.drop_index("ix_visits_owner_patient_date", table_name="visits")
    op.drop_table("visits")
    op.drop_index("ix_patients_owner_label", table_name="patients")
    op.drop_index("ix_patients_owner_created", table_name="patients")
    op.drop_table("patients")
