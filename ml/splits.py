"""Reproducible patient-level nested cross-validation split utilities."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from sklearn.model_selection import StratifiedKFold

from ml.validation import PATIENT_COLUMN, TARGET_COLUMN, VALID_CLASSES


def load_evaluated_holdout_manifest(
    path: Path, visits: pd.DataFrame, *, dataset_path: Path | None = None
) -> tuple[str, ...]:
    """Load and verify the exact patient IDs from the already evaluated 400 set."""

    manifest_path = Path(path)
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError("Could not read the evaluated holdout manifest") from error
    if manifest.get("synthetic_only") is not True:
        raise ValueError("The evaluated holdout manifest must be synthetic-only")
    if dataset_path is not None:
        digest = hashlib.sha256(Path(dataset_path).read_bytes()).hexdigest()
        if digest != manifest.get("source_dataset_sha256"):
            raise ValueError("The evaluated holdout manifest is for a different dataset version")
    patient_ids = tuple(sorted({str(value) for value in manifest.get("patient_ids", [])}))
    if len(patient_ids) != manifest.get("patient_count"):
        raise ValueError("The evaluated holdout manifest patient count is inconsistent")
    labels = patient_labels(visits)
    missing = set(patient_ids) - set(labels.index)
    if missing:
        raise ValueError("The evaluated holdout manifest contains unknown patient IDs")
    if _class_counts(labels.loc[list(patient_ids)]) != manifest.get("patient_class_counts"):
        raise ValueError("The evaluated holdout manifest class counts do not match the dataset")
    return patient_ids


@dataclass(frozen=True)
class PatientFold:
    """One inner or outer patient-level train/validation split."""

    fold: int
    train_patient_ids: tuple[str, ...]
    validation_patient_ids: tuple[str, ...]
    train_class_counts: dict[str, int]
    validation_class_counts: dict[str, int]


@dataclass(frozen=True)
class NestedPatientCV:
    """One immutable fold plan shared across all model families."""

    seed: int
    outer_folds: tuple[PatientFold, ...]
    inner_folds_by_outer_fold: dict[int, tuple[PatientFold, ...]]
    development_patient_ids: tuple[str, ...]
    excluded_patient_ids: tuple[str, ...]
    source_patient_sha256: str


def patient_labels(frame: pd.DataFrame) -> pd.Series:
    """Return one validated target label per patient, indexed by patient ID."""

    required = {PATIENT_COLUMN, TARGET_COLUMN}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Missing patient split columns: {sorted(missing)}")
    data = frame[[PATIENT_COLUMN, TARGET_COLUMN]].copy()
    if data.isna().any().any():
        raise ValueError("Patient IDs and target labels cannot be missing")
    data[PATIENT_COLUMN] = data[PATIENT_COLUMN].astype(str)
    data[TARGET_COLUMN] = data[TARGET_COLUMN].astype(str)
    label_counts = data.groupby(PATIENT_COLUMN, sort=True)[TARGET_COLUMN].nunique()
    if (label_counts != 1).any():
        raise ValueError("Each patient must have exactly one consistent target label")
    labels = data.drop_duplicates(PATIENT_COLUMN).set_index(PATIENT_COLUMN)[TARGET_COLUMN]
    invalid = sorted(set(labels) - VALID_CLASSES)
    if invalid:
        raise ValueError(f"Unsupported patient target labels: {invalid}")
    return labels.sort_index()


def _class_counts(labels: pd.Series) -> dict[str, int]:
    return {label: int(labels.eq(label).sum()) for label in sorted(VALID_CLASSES)}


def _make_folds(
    labels: pd.Series,
    *,
    n_splits: int,
    seed: int,
) -> tuple[PatientFold, ...]:
    if labels.value_counts().min() < n_splits:
        raise ValueError("Each class must have at least n_splits patients")
    splitter = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    patients = labels.index.to_numpy()
    y = labels.to_numpy()
    folds = []
    for fold_number, (train_rows, validation_rows) in enumerate(
        splitter.split(patients, y), start=1
    ):
        train_ids = tuple(sorted(patients[train_rows].tolist()))
        validation_ids = tuple(sorted(patients[validation_rows].tolist()))
        folds.append(
            PatientFold(
                fold=fold_number,
                train_patient_ids=train_ids,
                validation_patient_ids=validation_ids,
                train_class_counts=_class_counts(labels.loc[list(train_ids)]),
                validation_class_counts=_class_counts(labels.loc[list(validation_ids)]),
            )
        )
    return tuple(folds)


def build_nested_patient_cv(
    visits: pd.DataFrame,
    *,
    excluded_patient_ids: set[str] | tuple[str, ...] | list[str],
    n_outer_splits: int = 5,
    n_inner_splits: int = 4,
    seed: int = 42,
) -> NestedPatientCV:
    """Build nested stratified folds over non-excluded patients only.

    The returned patient IDs can select all visits for those patients. Visit
    rows are never passed to a row-level splitter.
    """

    labels = patient_labels(visits)
    excluded = tuple(sorted({str(patient_id) for patient_id in excluded_patient_ids}))
    unknown_excluded = set(excluded) - set(labels.index)
    if unknown_excluded:
        raise ValueError(f"Excluded patients are absent from the dataset: {len(unknown_excluded)}")
    development = labels.drop(index=list(excluded), errors="ignore")
    if development.empty:
        raise ValueError("No development patients remain after holdout exclusion")
    outer_folds = _make_folds(development, n_splits=n_outer_splits, seed=seed)
    inner_folds = {
        outer.fold: _make_folds(
            development.loc[list(outer.train_patient_ids)],
            n_splits=n_inner_splits,
            seed=seed + outer.fold,
        )
        for outer in outer_folds
    }
    digest = hashlib.sha256("\n".join(development.index).encode("utf-8")).hexdigest()
    return NestedPatientCV(
        seed=seed,
        outer_folds=outer_folds,
        inner_folds_by_outer_fold=inner_folds,
        development_patient_ids=tuple(development.index),
        excluded_patient_ids=excluded,
        source_patient_sha256=digest,
    )


def nested_cv_summary(plan: NestedPatientCV) -> dict[str, Any]:
    """Return a summary suitable for reports, without patient identifiers."""

    return {
        "seed": plan.seed,
        "split_unit": PATIENT_COLUMN,
        "development_patients": len(plan.development_patient_ids),
        "excluded_previously_evaluated_patients": len(plan.excluded_patient_ids),
        "development_patient_sha256": plan.source_patient_sha256,
        "outer_folds": [
            {
                "fold": outer.fold,
                "train_patients": len(outer.train_patient_ids),
                "validation_patients": len(outer.validation_patient_ids),
                "train_class_counts": outer.train_class_counts,
                "validation_class_counts": outer.validation_class_counts,
                "inner_folds": [
                    {
                        "fold": inner.fold,
                        "train_patients": len(inner.train_patient_ids),
                        "validation_patients": len(inner.validation_patient_ids),
                        "train_class_counts": inner.train_class_counts,
                        "validation_class_counts": inner.validation_class_counts,
                    }
                    for inner in plan.inner_folds_by_outer_fold[outer.fold]
                ],
            }
            for outer in plan.outer_folds
        ],
    }
