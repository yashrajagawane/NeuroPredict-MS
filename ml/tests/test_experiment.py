from __future__ import annotations

from pathlib import Path

import pandas as pd
from ml.experiment import run_nested_cv_experiment
from ml.splits import build_nested_patient_cv


def small_longitudinal_fixture() -> pd.DataFrame:
    rows = []
    for patient_index in range(16):
        patient_id = f"DUMMY-{patient_index:02d}"
        label = "MS" if patient_index % 2 else "Non_MS"
        for visit_number in (1, 2):
            rows.append(
                {
                    "Patient_ID": patient_id,
                    "Visit_ID": f"{patient_id}-V{visit_number}",
                    "Visit_Number": visit_number,
                    "Visit_Date": pd.Timestamp("2022-01-01") + pd.Timedelta(days=visit_number * 60),
                    "Days_From_Baseline": (visit_number - 1) * 60,
                    "Age_At_Baseline_Years": 30 + patient_index,
                    "Sex": "Female" if patient_index % 2 else "Male",
                    "Fatigue": "Yes" if label == "MS" else "No",
                    "Sensory_Symptom": "No",
                    "Visual_Symptom": "No",
                    "Motor_Symptom": "No",
                    "Brainstem_Cerebellar_Symptom": "No",
                    "MRI_Lesion_Count": patient_index + visit_number,
                    "New_MRI_Lesions": int(label == "MS" and visit_number == 2),
                    "Periventricular_Lesion": "Yes" if label == "MS" else "No",
                    "Infratentorial_Lesion": "No",
                    "Spinal_Cord_Lesion": "No",
                    "OCB_Status": "Positive" if label == "MS" else "Negative",
                    "EDSS": float(visit_number),
                    "MS_Class": label,
                }
            )
    return pd.DataFrame(rows)


def test_nested_runner_reports_inner_selection_and_outer_metrics(tmp_path: Path) -> None:
    visits = small_longitudinal_fixture()
    plan = build_nested_patient_cv(
        visits, excluded_patient_ids=[], n_outer_splits=2, n_inner_splits=2, seed=42
    )

    report = run_nested_cv_experiment(
        visits,
        plan,
        output_dir=tmp_path,
        dataset_sha256="d" * 64,
        seed=42,
        model_names=("logistic_regression",),
    )

    assert report["outer_validation_used_for_tuning_or_early_stopping"] is False
    assert len(report["inner_selection"]["logistic_regression"]) == 2
    assert len(report["fold_results"]) == 2
    assert report["pooled_outer_oof_metrics"]["logistic_regression"]["confusion_matrix"]
    assert (tmp_path / "fold_level_results.csv").is_file()
    assert (tmp_path / "model_comparison.csv").is_file()
    assert (tmp_path / "roc_curves.png").is_file()
    assert (tmp_path / "precision_recall_curves.png").is_file()
    assert (tmp_path / "calibration_curves.png").is_file()
    assert (tmp_path / "confusion_matrices.png").is_file()
