from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from ml.preprocessing import PatientFeaturePreprocessor
from ml.splits import (
    build_nested_patient_cv,
    load_evaluated_holdout_manifest,
    nested_cv_summary,
)
from sklearn.impute import SimpleImputer

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
WORKBOOK = REPOSITORY_ROOT / "data" / "patient_visits.xlsx"
HOLDOUT = REPOSITORY_ROOT / "data" / "audit" / "evaluated_400_patient_holdout.json"


def fixture_visits() -> pd.DataFrame:
    rows = []
    for patient_id, label, age, sex, category in (
        ("P1", "MS", 30, "Female", "Unknown"),
        ("P2", "Non_MS", 40, "Male", "Not_tested"),
        ("P3", "MS", 999, "Other", "Novel_validation_only"),
    ):
        for visit_number in (1, 2):
            rows.append(
                {
                    "Patient_ID": patient_id,
                    "Visit_ID": f"{patient_id}-V{visit_number}",
                    "Visit_Number": visit_number,
                    "Visit_Date": pd.Timestamp("2020-01-01") + pd.Timedelta(days=visit_number * 30),
                    "Days_From_Baseline": (visit_number - 1) * 30,
                    "Age_At_Baseline_Years": age,
                    "Sex": sex,
                    "Fatigue": category if visit_number == 1 else "No",
                    "Sensory_Symptom": "No",
                    "Visual_Symptom": "No",
                    "Motor_Symptom": "No",
                    "Brainstem_Cerebellar_Symptom": "No",
                    "MRI_Lesion_Count": visit_number,
                    "New_MRI_Lesions": 0,
                    "Periventricular_Lesion": "No",
                    "Infratentorial_Lesion": "No",
                    "Spinal_Cord_Lesion": "No",
                    "OCB_Status": category,
                    "EDSS": float(visit_number),
                    "MS_Class": label,
                }
            )
    return pd.DataFrame(rows)


def test_nested_folds_exclude_fixture_holdout_and_are_patient_stratified(tmp_path: Path) -> None:
    visits = pd.read_excel(WORKBOOK, sheet_name="Synthetic Visits", dtype={"Patient_ID": "string"})
    # This artificial test partition is unrelated to the previously evaluated
    # 400-patient partition and must never be used for training or evaluation.
    labels = visits.drop_duplicates("Patient_ID")
    fixture_ids = labels.groupby("MS_Class", sort=True).head(200)["Patient_ID"].tolist()
    manifest = tmp_path / "fixture_holdout.json"
    manifest.write_text(
        json.dumps(
            {
                "synthetic_only": True,
                "source_dataset_sha256": hashlib.sha256(WORKBOOK.read_bytes()).hexdigest(),
                "patient_ids": fixture_ids,
                "patient_count": 400,
                "patient_class_counts": {"MS": 200, "Non_MS": 200},
            }
        ),
        encoding="utf-8",
    )
    holdout = load_evaluated_holdout_manifest(manifest, visits, dataset_path=WORKBOOK)
    plan = build_nested_patient_cv(visits, excluded_patient_ids=holdout, seed=42)

    report = nested_cv_summary(plan)
    assert len(plan.excluded_patient_ids) == 400
    assert len(plan.development_patient_ids) == 1600
    assert set(plan.development_patient_ids).isdisjoint(plan.excluded_patient_ids)
    assert report["outer_folds"]
    for outer in plan.outer_folds:
        assert set(outer.train_patient_ids).isdisjoint(outer.validation_patient_ids)
        assert set(outer.train_patient_ids) | set(outer.validation_patient_ids) == set(
            plan.development_patient_ids
        )
        assert outer.train_class_counts == {"MS": 640, "Non_MS": 640}
        assert outer.validation_class_counts == {"MS": 160, "Non_MS": 160}
        for inner in plan.inner_folds_by_outer_fold[outer.fold]:
            assert set(inner.train_patient_ids).isdisjoint(inner.validation_patient_ids)
            assert set(inner.train_patient_ids) | set(inner.validation_patient_ids) == set(
                outer.train_patient_ids
            )
            assert inner.train_class_counts == {"MS": 480, "Non_MS": 480}
            assert inner.validation_class_counts == {"MS": 160, "Non_MS": 160}

    outer = plan.outer_folds[0]
    preprocessor = PatientFeaturePreprocessor().fit(visits, outer.train_patient_ids)
    training_table = preprocessor.transform_tabular(visits, outer.train_patient_ids)
    validation_table = preprocessor.transform_tabular(visits, outer.validation_patient_ids)
    validation_sequences = preprocessor.transform_sequences(visits, outer.validation_patient_ids)
    assert training_table.shape[0] == 1280
    assert validation_table.shape[0] == 320
    assert validation_sequences.sequences.shape[:2] == (320, 5)
    assert np.isfinite(training_table.to_numpy()).all()
    assert np.isfinite(validation_table.to_numpy()).all()


@pytest.mark.skipif(
    not HOLDOUT.exists(), reason="private evaluated holdout manifest is not distributed"
)
def test_original_evaluated_holdout_manifest_when_available() -> None:
    visits = pd.read_excel(WORKBOOK, sheet_name="Synthetic Visits", dtype={"Patient_ID": "string"})
    holdout = load_evaluated_holdout_manifest(HOLDOUT, visits, dataset_path=WORKBOOK)
    assert len(holdout) == 400
    plan = build_nested_patient_cv(visits, excluded_patient_ids=holdout, seed=42)
    assert set(holdout).isdisjoint(plan.development_patient_ids)


def test_nested_folds_are_reproducible_and_ids_never_become_features() -> None:
    visits = pd.read_excel(WORKBOOK, sheet_name="Synthetic Visits", dtype={"Patient_ID": "string"})
    first = build_nested_patient_cv(
        visits,
        excluded_patient_ids=["SYN00001"],
        seed=19,
        n_outer_splits=2,
        n_inner_splits=2,
    )
    second = build_nested_patient_cv(
        visits,
        excluded_patient_ids=["SYN00001"],
        seed=19,
        n_outer_splits=2,
        n_inner_splits=2,
    )

    assert first == second
    with pytest.raises(ValueError, match="absent"):
        build_nested_patient_cv(
            visits, excluded_patient_ids=["P4"], n_outer_splits=2, n_inner_splits=2
        )


def test_preprocessing_fits_only_training_patients_and_excludes_target_and_id() -> None:
    visits = fixture_visits()
    preprocessor = PatientFeaturePreprocessor().fit(visits, ["P1", "P2"])
    numeric = preprocessor.summary_transformer_.named_transformers_["numeric"]
    imputer = numeric.named_steps["imputer"]
    age_column = preprocessor._summary_columns.index("static__Age_At_Baseline_Years")
    assert isinstance(imputer, SimpleImputer)
    assert imputer.statistics_[age_column] == pytest.approx(35.0)

    original = preprocessor.transform_tabular(visits, ["P3"])
    altered = visits.copy()
    altered.loc[altered.Patient_ID == "P3", "MS_Class"] = "Non_MS"
    altered_features = preprocessor.transform_tabular(altered, ["P3"])
    pd.testing.assert_frame_equal(original, altered_features)
    assert not any("Patient_ID" in name or "MS_Class" in name for name in original.columns)
    assert len(original) == 1


def test_unknown_and_not_tested_remain_distinct_encoded_categories() -> None:
    visits = fixture_visits()
    preprocessor = PatientFeaturePreprocessor().fit(visits, ["P1", "P2"])
    feature_names = preprocessor.feature_names()
    sequence_names = feature_names["sequence"]
    assert any("Unknown" in name for name in sequence_names)
    assert any("Not_tested" in name for name in sequence_names)
    assert not any("Novel_validation_only" in name for name in sequence_names)
    assert "static__Sex" not in preprocessor._visit_columns
    assert "static__Age_At_Baseline_Years" not in preprocessor._visit_columns


def test_sequence_padding_mask_order_and_static_separation() -> None:
    visits = fixture_visits()
    train = visits.loc[visits.Patient_ID.isin(["P1", "P2"])]
    preprocessor = PatientFeaturePreprocessor().fit(train, ["P1", "P2"])
    shuffled = visits.loc[visits.Patient_ID.isin(["P1", "P3"])].sample(frac=1, random_state=7)
    batch = preprocessor.transform_sequences(shuffled, ["P3", "P1"], max_visits=3)

    assert batch.sequences.shape[:2] == (2, 3)
    assert batch.mask.tolist() == [[True, True, False], [True, True, False]]
    assert np.all(batch.sequences[~batch.mask] == 0)
    assert batch.labels.tolist() == ["MS", "MS"]
    assert batch.static_features.shape[0] == 2
    assert len(preprocessor._visit_columns) == len(set(preprocessor._visit_columns))
    altered = shuffled.copy()
    altered.loc[altered.Patient_ID == "P1", "MS_Class"] = "Non_MS"
    altered_batch = preprocessor.transform_sequences(altered, ["P3", "P1"], max_visits=3)
    np.testing.assert_array_equal(batch.sequences, altered_batch.sequences)
    assert altered_batch.labels.tolist() == ["MS", "Non_MS"]
    with pytest.raises(ValueError, match="max_visits"):
        preprocessor.transform_sequences(shuffled, ["P1"], max_visits=1)


def test_static_feature_that_changes_within_patient_is_rejected() -> None:
    visits = fixture_visits()
    visits.loc[(visits.Patient_ID == "P1") & (visits.Visit_Number == 2), "Sex"] = "Male"

    with pytest.raises(ValueError, match="Static feature Sex changes"):
        PatientFeaturePreprocessor().fit(visits, ["P1", "P2"])


def test_preprocessing_rejects_duplicate_training_patient_ids() -> None:
    with pytest.raises(ValueError, match="unique"):
        PatientFeaturePreprocessor().fit(fixture_visits(), ["P1", "P1"])


def test_missing_categories_are_imputed_without_changing_literal_unknown_values() -> None:
    visits = fixture_visits()
    visits.loc[(visits.Patient_ID == "P1") & (visits.Visit_Number == 2), "OCB_Status"] = np.nan
    preprocessor = PatientFeaturePreprocessor().fit(visits, ["P1", "P2"])
    batch = preprocessor.transform_sequences(visits, ["P1", "P2"], max_visits=2)

    assert np.isfinite(batch.sequences).all()
    names = preprocessor.feature_names()["sequence"]
    assert any("Unknown" in name for name in names)
    assert any("Not_tested" in name for name in names)
