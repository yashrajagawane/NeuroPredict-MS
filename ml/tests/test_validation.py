from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from ml.validation import (
    DatasetValidationError,
    load_and_validate_workbook,
    validate_patient_visits,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
WORKBOOK = REPOSITORY_ROOT / "data" / "patient_visits.xlsx"


def fixture_frame() -> pd.DataFrame:
    rows = []
    for patient_index, label in enumerate(("Non_MS", "MS")):
        patient_id = f"SYN-P-{patient_index}"
        for visit_number in (1, 2):
            rows.append(
                {
                    "Patient_ID": patient_id,
                    "Visit_ID": f"SYN-V-{patient_index}-{visit_number}",
                    "Visit_Number": visit_number,
                    "Visit_Date": pd.Timestamp("2020-01-01") + pd.Timedelta(days=visit_number * 30),
                    "Days_From_Baseline": (visit_number - 1) * 30,
                    "Age_At_Baseline_Years": 34,
                    "Sex": "F",
                    "Fatigue": "Unknown",
                    "Sensory_Symptom": "No",
                    "Visual_Symptom": "No",
                    "Motor_Symptom": "No",
                    "Brainstem_Cerebellar_Symptom": "No",
                    "MRI_Lesion_Count": 2,
                    "New_MRI_Lesions": 0,
                    "Periventricular_Lesion": "No",
                    "Infratentorial_Lesion": "No",
                    "Spinal_Cord_Lesion": "No",
                    "OCB_Status": "Not_tested",
                    "EDSS": 1.0,
                    "MS_Class": label,
                    "Synthetic_Record": "Yes",
                    "Suggested_Split": "train",
                }
            )
    return pd.DataFrame(rows)


def test_current_workbook_is_validated_and_reported_as_synthetic() -> None:
    frame, report = load_and_validate_workbook(WORKBOOK)

    assert len(frame) == 8365
    assert report["valid"] is True
    assert report["dataset_kind"] == "synthetic_demo"
    assert report["patient_count"] == 2000
    assert report["class_counts_by_patient"] == {"MS": 1000, "Non_MS": 1000}
    assert report["label_generation_mechanism"].startswith("unknown;")
    assert report["previous_suggested_split_used"] is False


def test_unknown_and_not_tested_are_not_treated_as_missing() -> None:
    report = validate_patient_visits(fixture_frame())

    assert report["valid"] is True
    assert report["missing_value_counts"] == {}
    assert report["unknown_categories_preserved_as_values"] == ["Unknown", "Not_tested"]


def test_inconsistent_patient_target_is_rejected() -> None:
    frame = fixture_frame()
    frame.loc[1, "MS_Class"] = "MS"

    report = validate_patient_visits(frame)

    assert report["valid"] is False
    assert "patient_target_inconsistent" in {issue["code"] for issue in report["issues"]}


def test_duplicate_visit_id_is_rejected() -> None:
    frame = fixture_frame()
    frame.loc[1, "Visit_ID"] = frame.loc[0, "Visit_ID"]

    report = validate_patient_visits(frame)

    assert report["valid"] is False
    assert "visit_id_not_unique" in {issue["code"] for issue in report["issues"]}


def test_non_chronological_visits_are_rejected() -> None:
    frame = fixture_frame()
    frame.loc[1, "Visit_Date"] = pd.Timestamp("2019-12-01")

    report = validate_patient_visits(frame)

    assert report["valid"] is False
    assert "visit_chronology_not_monotonic" in {issue["code"] for issue in report["issues"]}


def test_invalid_class_is_rejected() -> None:
    frame = fixture_frame()
    frame.loc[0, "MS_Class"] = "unknown"

    report = validate_patient_visits(frame)

    assert report["valid"] is False
    assert "target_values_invalid" in {issue["code"] for issue in report["issues"]}


def test_loader_fails_for_missing_workbook(tmp_path: Path) -> None:
    missing = tmp_path / "missing.xlsx"

    with pytest.raises(DatasetValidationError, match="not found"):
        load_and_validate_workbook(missing)
