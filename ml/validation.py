"""Read-only loading and structural validation for the synthetic visit workbook."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

SHEET_NAME = "Synthetic Visits"
TARGET_COLUMN = "MS_Class"
PATIENT_COLUMN = "Patient_ID"
VISIT_COLUMN = "Visit_ID"
SYNTHETIC_COLUMN = "Synthetic_Record"

REQUIRED_COLUMNS = {
    PATIENT_COLUMN,
    VISIT_COLUMN,
    "Visit_Number",
    "Visit_Date",
    "Days_From_Baseline",
    "Age_At_Baseline_Years",
    "Sex",
    "Fatigue",
    "Sensory_Symptom",
    "Visual_Symptom",
    "Motor_Symptom",
    "Brainstem_Cerebellar_Symptom",
    "MRI_Lesion_Count",
    "New_MRI_Lesions",
    "Periventricular_Lesion",
    "Infratentorial_Lesion",
    "Spinal_Cord_Lesion",
    "OCB_Status",
    "EDSS",
    TARGET_COLUMN,
    SYNTHETIC_COLUMN,
    "Suggested_Split",
}
NUMERIC_COLUMNS = {
    "Visit_Number",
    "Days_From_Baseline",
    "Age_At_Baseline_Years",
    "MRI_Lesion_Count",
    "New_MRI_Lesions",
    "EDSS",
}
VALID_CLASSES = {"MS", "Non_MS"}
SYNTHETIC_TRUE = {"yes", "true", "1"}
MODEL_EXCLUDED_COLUMNS = {
    PATIENT_COLUMN,
    VISIT_COLUMN,
    TARGET_COLUMN,
    SYNTHETIC_COLUMN,
    "Suggested_Split",
    "Visit_Date",
}


class DatasetValidationError(ValueError):
    """Raised when an input workbook cannot be read or fails required checks."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _missing_mask(series: pd.Series) -> pd.Series:
    """Treat blank cells as missing but preserve literal Unknown/Not_tested values."""

    text = series.astype("string").str.strip()
    return series.isna() | text.eq("").fillna(False)


def validate_patient_visits(
    frame: pd.DataFrame,
    *,
    source_path: Path | None = None,
    require_synthetic: bool = True,
) -> dict[str, Any]:
    """Return a summary-only validation report without changing the input frame."""

    issues: list[dict[str, Any]] = []
    missing_columns = sorted(REQUIRED_COLUMNS - set(frame.columns))
    if missing_columns:
        issues.append(
            {
                "severity": "error",
                "code": "required_columns_missing",
                "count": len(missing_columns),
                "columns": missing_columns,
            }
        )
        return {
            "valid": False,
            "dataset_kind": "synthetic_demo",
            "label_generation_mechanism": "unknown; no generator found in repository or Git history",
            "row_count": int(len(frame)),
            "patient_count": 0,
            "issues": issues,
        }
    if frame.empty:
        issues.append({"severity": "error", "code": "dataset_empty", "count": 0})
        return {
            "valid": False,
            "dataset_kind": "synthetic_demo",
            "label_generation_mechanism": "unknown; no generator found in repository or Git history",
            "row_count": 0,
            "patient_count": 0,
            "issues": issues,
        }

    data = frame.copy(deep=True)
    for column in (PATIENT_COLUMN, VISIT_COLUMN, TARGET_COLUMN, SYNTHETIC_COLUMN):
        data[column] = data[column].astype("string").str.strip()

    critical_missing_columns = [
        PATIENT_COLUMN,
        VISIT_COLUMN,
        "Visit_Number",
        "Visit_Date",
        TARGET_COLUMN,
    ]
    missing_counts = {
        column: int(_missing_mask(data[column]).sum())
        for column in data.columns
        if _missing_mask(data[column]).any()
    }
    critical_missing = {
        column: missing_counts[column]
        for column in critical_missing_columns
        if missing_counts.get(column, 0)
    }
    if critical_missing:
        issues.append(
            {
                "severity": "error",
                "code": "critical_values_missing",
                "counts": critical_missing,
            }
        )

    conversion_errors: dict[str, int] = {}
    for column in NUMERIC_COLUMNS:
        original_present = ~_missing_mask(data[column])
        converted = pd.to_numeric(data[column], errors="coerce")
        invalid = original_present & (converted.isna() | ~np.isfinite(converted.fillna(0)))
        if invalid.any():
            conversion_errors[column] = int(invalid.sum())
        data[column] = converted
    if conversion_errors:
        issues.append(
            {
                "severity": "error",
                "code": "numeric_values_invalid",
                "counts": conversion_errors,
            }
        )

    parsed_dates = pd.to_datetime(data["Visit_Date"], errors="coerce")
    invalid_dates = int((~_missing_mask(data["Visit_Date"]) & parsed_dates.isna()).sum())
    if invalid_dates:
        issues.append({"severity": "error", "code": "visit_dates_invalid", "count": invalid_dates})
    data["Visit_Date"] = parsed_dates

    duplicate_visit_ids = int(data[VISIT_COLUMN].duplicated(keep=False).sum())
    duplicate_patient_visit_numbers = int(
        data.duplicated([PATIENT_COLUMN, "Visit_Number"], keep=False).sum()
    )
    if duplicate_visit_ids:
        issues.append(
            {"severity": "error", "code": "visit_id_not_unique", "count": duplicate_visit_ids}
        )
    if duplicate_patient_visit_numbers:
        issues.append(
            {
                "severity": "error",
                "code": "patient_visit_number_not_unique",
                "count": duplicate_patient_visit_numbers,
            }
        )

    invalid_visit_numbers = int(
        (
            data["Visit_Number"].isna()
            | (data["Visit_Number"] < 1)
            | (data["Visit_Number"] % 1 != 0)
        ).sum()
    )
    if invalid_visit_numbers:
        issues.append(
            {
                "severity": "error",
                "code": "visit_number_invalid",
                "count": invalid_visit_numbers,
            }
        )

    label_values = set(data[TARGET_COLUMN].dropna().astype(str).str.strip().unique())
    invalid_labels = sorted(label_values - VALID_CLASSES)
    if invalid_labels:
        issues.append(
            {
                "severity": "error",
                "code": "target_values_invalid",
                "values": invalid_labels,
            }
        )
    labels_per_patient = data.groupby(PATIENT_COLUMN, dropna=False)[TARGET_COLUMN].nunique(
        dropna=False
    )
    inconsistent_labels = int((labels_per_patient != 1).sum())
    if inconsistent_labels:
        issues.append(
            {
                "severity": "error",
                "code": "patient_target_inconsistent",
                "count": inconsistent_labels,
            }
        )

    synthetic_values = set(data[SYNTHETIC_COLUMN].dropna().astype(str).str.casefold())
    non_synthetic_rows = int((~data[SYNTHETIC_COLUMN].str.casefold().isin(SYNTHETIC_TRUE)).sum())
    if require_synthetic and non_synthetic_rows:
        issues.append(
            {
                "severity": "error",
                "code": "dataset_not_marked_synthetic",
                "count": non_synthetic_rows,
            }
        )

    chronology_issues = 0
    for _, group in data.groupby(PATIENT_COLUMN, sort=False, dropna=False):
        ordered = group.sort_values("Visit_Number", kind="stable")
        dates = ordered["Visit_Date"].dropna()
        days = ordered["Days_From_Baseline"].dropna()
        if not dates.is_monotonic_increasing or not days.is_monotonic_increasing:
            chronology_issues += 1
    if chronology_issues:
        issues.append(
            {
                "severity": "error",
                "code": "visit_chronology_not_monotonic",
                "patient_count": chronology_issues,
            }
        )

    patient_labels = data.groupby(PATIENT_COLUMN, sort=False)[TARGET_COLUMN].first()
    class_counts = {
        str(label): int(count)
        for label, count in patient_labels.value_counts(dropna=False).sort_index().items()
    }
    visit_counts = data.groupby(PATIENT_COLUMN, sort=False).size()
    class_by_visit_count: dict[str, dict[str, int]] = {}
    joined = data[[PATIENT_COLUMN, TARGET_COLUMN]].drop_duplicates(PATIENT_COLUMN)
    visit_lengths = visit_counts.rename("visit_count").reset_index()
    per_patient = joined.merge(visit_lengths, on=PATIENT_COLUMN, how="left")
    for count, group in per_patient.groupby("visit_count", sort=True):
        class_by_visit_count[str(int(count))] = {
            str(label): int(n)
            for label, n in group[TARGET_COLUMN].value_counts().sort_index().items()
        }

    observed_dates = data["Visit_Date"].dropna()
    report: dict[str, Any] = {
        "valid": not issues,
        "dataset_kind": "synthetic_demo"
        if synthetic_values <= SYNTHETIC_TRUE
        else "mixed_or_unverified",
        "label_generation_mechanism": "unknown; no generator found in repository or Git history",
        "target": TARGET_COLUMN,
        "sheet_name": SHEET_NAME,
        "row_count": int(len(data)),
        "patient_count": int(data[PATIENT_COLUMN].nunique(dropna=True)),
        "visit_id_count": int(data[VISIT_COLUMN].nunique(dropna=True)),
        "class_counts_by_patient": class_counts,
        "visits_per_patient": {
            "min": int(visit_counts.min()) if not visit_counts.empty else 0,
            "max": int(visit_counts.max()) if not visit_counts.empty else 0,
            "distribution": {
                str(int(count)): int(n)
                for count, n in visit_counts.value_counts().sort_index().items()
            },
            "class_counts_by_visit_count": class_by_visit_count,
        },
        "date_range": {
            "start": observed_dates.min().date().isoformat() if not observed_dates.empty else None,
            "end": observed_dates.max().date().isoformat() if not observed_dates.empty else None,
        },
        "missing_value_counts": missing_counts,
        "unknown_categories_preserved_as_values": ["Unknown", "Not_tested"],
        "patient_or_visit_identifier_columns_excluded_from_features": sorted(
            MODEL_EXCLUDED_COLUMNS
        ),
        "previous_suggested_split_used": False,
        "issues": issues,
    }
    if source_path is not None:
        report["source_file"] = source_path.name
        report["source_sha256"] = _sha256(source_path)
    return report


def load_and_validate_workbook(
    path: Path,
    *,
    sheet_name: str = SHEET_NAME,
    require_synthetic: bool = True,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load the target worksheet and fail closed when structural checks fail."""

    source = Path(path)
    if not source.is_file():
        raise DatasetValidationError(f"Dataset workbook not found: {source}")
    try:
        frame = pd.read_excel(
            source,
            sheet_name=sheet_name,
            engine="openpyxl",
            dtype={PATIENT_COLUMN: "string", VISIT_COLUMN: "string", TARGET_COLUMN: "string"},
        )
    except (OSError, ValueError, ImportError) as error:
        raise DatasetValidationError(f"Could not read the dataset workbook: {error}") from error
    report = validate_patient_visits(
        frame,
        source_path=source,
        require_synthetic=require_synthetic,
    )
    if not report["valid"]:
        codes = ", ".join(issue["code"] for issue in report["issues"])
        raise DatasetValidationError(f"Dataset validation failed: {codes}")
    return frame, report
