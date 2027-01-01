BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 20261231_0001

CREATE TABLE patients (
    id UUID NOT NULL, 
    owner_user_id UUID NOT NULL, 
    display_label VARCHAR(120) NOT NULL, 
    age_at_baseline_years NUMERIC(5, 2), 
    sex VARCHAR(16), 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_patients_age_range CHECK (age_at_baseline_years IS NULL OR (age_at_baseline_years >= 0 AND age_at_baseline_years <= 120)), 
    CONSTRAINT ck_patients_sex CHECK (sex IS NULL OR sex IN ('Female', 'Male', 'Unknown')), 
    FOREIGN KEY(owner_user_id) REFERENCES neon_auth."user" (id) ON DELETE CASCADE, 
    CONSTRAINT uq_patients_id_owner UNIQUE (id, owner_user_id)
);

CREATE INDEX ix_patients_owner_created ON patients (owner_user_id, created_at);

CREATE INDEX ix_patients_owner_label ON patients (owner_user_id, display_label);

CREATE TABLE visits (
    id UUID NOT NULL, 
    patient_id UUID NOT NULL, 
    owner_user_id UUID NOT NULL, 
    visit_number INTEGER NOT NULL, 
    visit_date DATE NOT NULL, 
    days_from_baseline INTEGER, 
    fatigue VARCHAR(16), 
    sensory_symptom VARCHAR(16), 
    visual_symptom VARCHAR(16), 
    motor_symptom VARCHAR(16), 
    brainstem_cerebellar_symptom VARCHAR(16), 
    mri_lesion_count INTEGER, 
    new_mri_lesions INTEGER, 
    periventricular_lesion VARCHAR(16), 
    infratentorial_lesion VARCHAR(16), 
    spinal_cord_lesion VARCHAR(16), 
    ocb_status VARCHAR(16), 
    edss NUMERIC(4, 2), 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_visits_number_positive CHECK (visit_number >= 1), 
    CONSTRAINT ck_visits_days_nonnegative CHECK (days_from_baseline IS NULL OR days_from_baseline >= 0), 
    CONSTRAINT ck_visits_mri_count_nonnegative CHECK (mri_lesion_count IS NULL OR mri_lesion_count >= 0), 
    CONSTRAINT ck_visits_new_mri_nonnegative CHECK (new_mri_lesions IS NULL OR new_mri_lesions >= 0), 
    CONSTRAINT ck_visits_edss_range CHECK (edss IS NULL OR (edss >= 0 AND edss <= 10)), 
    CONSTRAINT ck_visits_fatigue CHECK (fatigue IS NULL OR fatigue IN ('Yes', 'No', 'Unknown')), 
    CONSTRAINT ck_visits_sensory CHECK (sensory_symptom IS NULL OR sensory_symptom IN ('Yes', 'No', 'Unknown')), 
    CONSTRAINT ck_visits_visual CHECK (visual_symptom IS NULL OR visual_symptom IN ('Yes', 'No', 'Unknown')), 
    CONSTRAINT ck_visits_motor CHECK (motor_symptom IS NULL OR motor_symptom IN ('Yes', 'No', 'Unknown')), 
    CONSTRAINT ck_visits_brainstem CHECK (brainstem_cerebellar_symptom IS NULL OR brainstem_cerebellar_symptom IN ('Yes', 'No', 'Unknown')), 
    CONSTRAINT ck_visits_periventricular CHECK (periventricular_lesion IS NULL OR periventricular_lesion IN ('Yes', 'No', 'Unknown')), 
    CONSTRAINT ck_visits_infratentorial CHECK (infratentorial_lesion IS NULL OR infratentorial_lesion IN ('Yes', 'No', 'Unknown')), 
    CONSTRAINT ck_visits_spinal CHECK (spinal_cord_lesion IS NULL OR spinal_cord_lesion IN ('Yes', 'No', 'Unknown')), 
    CONSTRAINT ck_visits_ocb CHECK (ocb_status IS NULL OR ocb_status IN ('Positive', 'Negative', 'Unknown', 'Not_tested')), 
    CONSTRAINT fk_visits_patient_owner FOREIGN KEY(patient_id, owner_user_id) REFERENCES patients (id, owner_user_id) ON DELETE CASCADE, 
    CONSTRAINT uq_visits_patient_number UNIQUE (patient_id, visit_number)
);

CREATE INDEX ix_visits_owner_patient_date ON visits (owner_user_id, patient_id, visit_date, visit_number);

CREATE TABLE model_registry (
    id UUID NOT NULL, 
    model_version VARCHAR(120) NOT NULL, 
    model_name VARCHAR(120) NOT NULL, 
    model_sha256 VARCHAR(64) NOT NULL, 
    preprocessing_sha256 VARCHAR(64) NOT NULL, 
    dataset_fingerprint VARCHAR(64) NOT NULL, 
    metadata JSONB NOT NULL, 
    is_active BOOLEAN DEFAULT false NOT NULL, 
    registered_by UUID NOT NULL, 
    registered_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_model_registry_name_nonempty CHECK (model_name <> ''), 
    FOREIGN KEY(registered_by) REFERENCES neon_auth."user" (id) ON DELETE RESTRICT, 
    CONSTRAINT uq_model_registry_version UNIQUE (model_version), 
    CONSTRAINT uq_model_registry_id_version UNIQUE (id, model_version)
);

CREATE INDEX ix_model_registry_active ON model_registry (is_active, registered_at);

CREATE UNIQUE INDEX uq_model_registry_single_active ON model_registry (is_active) WHERE is_active;

CREATE TABLE predictions (
    id UUID NOT NULL, 
    patient_id UUID NOT NULL, 
    owner_user_id UUID NOT NULL, 
    model_registry_id UUID NOT NULL, 
    model_version VARCHAR(120) NOT NULL, 
    model_sha256 VARCHAR(64) NOT NULL, 
    preprocessing_sha256 VARCHAR(64) NOT NULL, 
    predicted_class VARCHAR(16) NOT NULL, 
    probability_ms NUMERIC(10, 9) NOT NULL, 
    probability_non_ms NUMERIC(10, 9) NOT NULL, 
    input_snapshot JSONB NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_predictions_class CHECK (predicted_class IN ('MS', 'Non_MS')), 
    CONSTRAINT ck_predictions_ms_probability CHECK (probability_ms >= 0 AND probability_ms <= 1), 
    CONSTRAINT ck_predictions_non_ms_probability CHECK (probability_non_ms >= 0 AND probability_non_ms <= 1), 
    CONSTRAINT ck_predictions_probability_sum CHECK (abs(probability_ms + probability_non_ms - 1) <= 0.000001), 
    CONSTRAINT fk_predictions_patient_owner FOREIGN KEY(patient_id, owner_user_id) REFERENCES patients (id, owner_user_id) ON DELETE CASCADE, 
    CONSTRAINT fk_predictions_model_version FOREIGN KEY(model_registry_id, model_version) REFERENCES model_registry (id, model_version) ON DELETE RESTRICT
);

CREATE INDEX ix_predictions_owner_patient_created ON predictions (owner_user_id, patient_id, created_at);

CREATE INDEX ix_predictions_model ON predictions (model_registry_id);

ALTER TABLE "patients" ENABLE ROW LEVEL SECURITY;

ALTER TABLE "patients" FORCE ROW LEVEL SECURITY;

ALTER TABLE "visits" ENABLE ROW LEVEL SECURITY;

ALTER TABLE "visits" FORCE ROW LEVEL SECURITY;

ALTER TABLE "predictions" ENABLE ROW LEVEL SECURITY;

ALTER TABLE "predictions" FORCE ROW LEVEL SECURITY;

ALTER TABLE "model_registry" ENABLE ROW LEVEL SECURITY;

ALTER TABLE "model_registry" FORCE ROW LEVEL SECURITY;

CREATE POLICY patients_owner ON patients USING (owner_user_id = NULLIF(current_setting('app.user_id', true), '')::uuid) WITH CHECK (owner_user_id = NULLIF(current_setting('app.user_id', true), '')::uuid);

CREATE POLICY visits_owner ON visits USING (owner_user_id = NULLIF(current_setting('app.user_id', true), '')::uuid) WITH CHECK (owner_user_id = NULLIF(current_setting('app.user_id', true), '')::uuid);

CREATE POLICY predictions_owner_select ON predictions FOR SELECT USING (owner_user_id = NULLIF(current_setting('app.user_id', true), '')::uuid);

CREATE POLICY predictions_owner_insert ON predictions FOR INSERT WITH CHECK (owner_user_id = NULLIF(current_setting('app.user_id', true), '')::uuid);

CREATE POLICY model_registry_authenticated_read ON model_registry FOR SELECT USING (NULLIF(current_setting('app.user_id', true), '') IS NOT NULL);

CREATE POLICY model_registry_admin_write ON model_registry FOR ALL USING (current_setting('app.is_admin', true) = 'true') WITH CHECK (current_setting('app.is_admin', true) = 'true');

INSERT INTO alembic_version (version_num) VALUES ('20261231_0001') RETURNING alembic_version.version_num;

COMMIT;

