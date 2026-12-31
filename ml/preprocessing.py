"""Training-fold-only patient summaries and masked sequence preparation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.validation import PATIENT_COLUMN, TARGET_COLUMN

STATIC_NUMERIC_COLUMNS = ("Age_At_Baseline_Years",)
STATIC_CATEGORICAL_COLUMNS = ("Sex",)
TEMPORAL_NUMERIC_COLUMNS = (
    "Visit_Number",
    "Days_From_Baseline",
    "MRI_Lesion_Count",
    "New_MRI_Lesions",
    "EDSS",
)
TEMPORAL_CATEGORICAL_COLUMNS = (
    "Fatigue",
    "Sensory_Symptom",
    "Visual_Symptom",
    "Motor_Symptom",
    "Brainstem_Cerebellar_Symptom",
    "Periventricular_Lesion",
    "Infratentorial_Lesion",
    "Spinal_Cord_Lesion",
    "OCB_Status",
)
STATIC_COLUMNS = STATIC_NUMERIC_COLUMNS + STATIC_CATEGORICAL_COLUMNS
TEMPORAL_COLUMNS = TEMPORAL_NUMERIC_COLUMNS + TEMPORAL_CATEGORICAL_COLUMNS
SUMMARY_SHARE_VALUES = ("Unknown", "Not_tested", "Yes", "No", "Positive", "Negative")
CURRENT_DATASET_MAX_VISITS = 5


@dataclass(frozen=True)
class SequenceBatch:
    """Padded sequence features plus a separate static feature matrix."""

    patient_ids: tuple[str, ...]
    sequences: np.ndarray
    mask: np.ndarray
    static_features: np.ndarray
    labels: np.ndarray | None


def _ordered_visits(frame: pd.DataFrame, patient_ids: Sequence[str]) -> pd.DataFrame:
    ids = tuple(str(value) for value in patient_ids)
    if len(ids) != len(set(ids)):
        raise ValueError("Patient IDs requested for transformation must be unique")
    missing = set(ids) - set(frame[PATIENT_COLUMN].astype(str))
    if missing:
        raise ValueError(f"Requested patients are absent from the visit frame: {len(missing)}")
    subset = frame.loc[frame[PATIENT_COLUMN].astype(str).isin(ids)].copy()
    subset[PATIENT_COLUMN] = subset[PATIENT_COLUMN].astype(str)
    subset["Visit_Date"] = pd.to_datetime(subset["Visit_Date"], errors="coerce")
    subset["Visit_Number"] = pd.to_numeric(subset["Visit_Number"], errors="coerce")
    if subset[["Visit_Date", "Visit_Number"]].isna().any().any():
        raise ValueError("Visit dates and visit numbers must be valid for sequence preparation")
    ordered = subset.sort_values([PATIENT_COLUMN, "Visit_Number", "Visit_Date"], kind="stable")
    if ordered.duplicated([PATIENT_COLUMN, "Visit_Number"]).any():
        raise ValueError("Patient visit numbers must be unique")
    for _, group in ordered.groupby(PATIENT_COLUMN, sort=False):
        if not group["Visit_Date"].is_monotonic_increasing:
            raise ValueError("Visit dates must be chronological by visit number")
    return ordered


def _static_patient_rows(frame: pd.DataFrame, patient_ids: Sequence[str]) -> pd.DataFrame:
    ordered = _ordered_visits(frame, patient_ids)
    rows = []
    for patient_id, group in ordered.groupby(PATIENT_COLUMN, sort=False):
        row: dict[str, object] = {PATIENT_COLUMN: patient_id}
        for column in STATIC_COLUMNS:
            distinct = group[column].dropna().astype(str).unique()
            if len(distinct) > 1:
                raise ValueError(f"Static feature {column} changes within patient {patient_id}")
            row[column] = group[column].dropna().iloc[0] if group[column].notna().any() else np.nan
        rows.append(row)
    return pd.DataFrame(rows).set_index(PATIENT_COLUMN).reindex([str(v) for v in patient_ids])


def _patient_summary_rows(frame: pd.DataFrame, patient_ids: Sequence[str]) -> pd.DataFrame:
    ordered = _ordered_visits(frame, patient_ids)
    static = _static_patient_rows(ordered, patient_ids)
    rows = []
    for patient_id, group in ordered.groupby(PATIENT_COLUMN, sort=False):
        row: dict[str, object] = {PATIENT_COLUMN: patient_id}
        for column in STATIC_COLUMNS:
            row[f"static__{column}"] = static.loc[patient_id, column]
        for column in TEMPORAL_NUMERIC_COLUMNS:
            values = pd.to_numeric(group[column], errors="coerce")
            row[f"{column}__first"] = values.iloc[0]
            row[f"{column}__last"] = values.iloc[-1]
            row[f"{column}__mean"] = values.mean()
            row[f"{column}__min"] = values.min()
            row[f"{column}__max"] = values.max()
            row[f"{column}__std"] = values.std(ddof=0) if values.notna().any() else np.nan
            row[f"{column}__change"] = values.iloc[-1] - values.iloc[0]
        for column in TEMPORAL_CATEGORICAL_COLUMNS:
            values = group[column].astype("string").str.strip()
            row[f"{column}__first"] = values.iloc[0]
            row[f"{column}__last"] = values.iloc[-1]
            for category in SUMMARY_SHARE_VALUES:
                row[f"{column}__share__{category}"] = float(values.eq(category).mean())
        rows.append(row)
    return pd.DataFrame(rows).set_index(PATIENT_COLUMN).reindex([str(v) for v in patient_ids])


def _numeric_pipeline() -> Pipeline:
    return Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())])


def _categorical_pipeline() -> Pipeline:
    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )


def _make_transformer(frame: pd.DataFrame) -> ColumnTransformer:
    numeric = [column for column in frame.columns if pd.api.types.is_numeric_dtype(frame[column])]
    categorical = [column for column in frame.columns if column not in numeric]
    transformers = []
    if numeric:
        transformers.append(("numeric", _numeric_pipeline(), numeric))
    if categorical:
        transformers.append(("categorical", _categorical_pipeline(), categorical))
    return ColumnTransformer(transformers, remainder="drop", verbose_feature_names_out=True)


def _normalize_categorical_missing(frame: pd.DataFrame) -> pd.DataFrame:
    normalized = frame.copy()
    for column in normalized.columns:
        if not pd.api.types.is_numeric_dtype(normalized[column]):
            normalized[column] = (
                normalized[column].astype(object).where(normalized[column].notna(), np.nan)
            )
    return normalized


class PatientFeaturePreprocessor:
    """Fit summary, static, and temporal transformations on training patients only."""

    def __init__(self) -> None:
        self.summary_transformer_: ColumnTransformer | None = None
        self.static_transformer_: ColumnTransformer | None = None
        self.sequence_transformer_: ColumnTransformer | None = None
        self._is_fitted = False

    def fit(
        self, frame: pd.DataFrame, train_patient_ids: Sequence[str]
    ) -> PatientFeaturePreprocessor:
        ids = tuple(str(value) for value in train_patient_ids)
        if not ids or len(ids) != len(set(ids)):
            raise ValueError("Training patient IDs must be non-empty and unique")
        ordered = _ordered_visits(frame, ids)
        summary = _normalize_categorical_missing(_patient_summary_rows(ordered, ids))
        static = _normalize_categorical_missing(_static_patient_rows(ordered, ids))
        visit_values = _normalize_categorical_missing(ordered.loc[:, TEMPORAL_COLUMNS].copy())
        self.summary_transformer_ = _make_transformer(summary).fit(summary)
        self.static_transformer_ = _make_transformer(static).fit(static)
        self.sequence_transformer_ = _make_transformer(visit_values).fit(visit_values)
        self._summary_columns = tuple(summary.columns)
        self._static_columns = tuple(static.columns)
        self._visit_columns = tuple(visit_values.columns)
        self._is_fitted = True
        return self

    def _check_fitted(self) -> None:
        if not self._is_fitted:
            raise RuntimeError("PatientFeaturePreprocessor must be fitted first")

    def transform_tabular(self, frame: pd.DataFrame, patient_ids: Sequence[str]) -> pd.DataFrame:
        """Return one transformed feature row per patient, with no ID or target column."""

        self._check_fitted()
        ids = tuple(str(value) for value in patient_ids)
        summary = _normalize_categorical_missing(
            _patient_summary_rows(frame, ids).reindex(columns=self._summary_columns)
        )
        transformed = self.summary_transformer_.transform(summary)
        names = self.summary_transformer_.get_feature_names_out()
        return pd.DataFrame(transformed, index=pd.Index(ids, name=PATIENT_COLUMN), columns=names)

    def transform_sequences(
        self,
        frame: pd.DataFrame,
        patient_ids: Sequence[str],
        *,
        max_visits: int = CURRENT_DATASET_MAX_VISITS,
    ) -> SequenceBatch:
        """Create chronological right-padded sequences and a boolean Keras mask."""

        self._check_fitted()
        if max_visits < 1:
            raise ValueError("max_visits must be positive")
        ids = tuple(str(value) for value in patient_ids)
        ordered = _ordered_visits(frame, ids)
        lengths = ordered.groupby(PATIENT_COLUMN, sort=False).size()
        if lengths.max() > max_visits:
            raise ValueError("max_visits is smaller than at least one patient's history")
        visit_values = _normalize_categorical_missing(ordered.loc[:, self._visit_columns])
        all_values = self.sequence_transformer_.transform(visit_values)
        feature_count = all_values.shape[1]
        sequences = np.zeros((len(ids), max_visits, feature_count), dtype=np.float32)
        mask = np.zeros((len(ids), max_visits), dtype=bool)
        static_rows = _normalize_categorical_missing(
            _static_patient_rows(ordered, ids).reindex(columns=self._static_columns)
        )
        static_values = self.static_transformer_.transform(static_rows).astype(np.float32)
        id_to_position = {patient_id: position for position, patient_id in enumerate(ids)}
        labels_per_patient = None
        label_values = None
        if TARGET_COLUMN in frame:
            labels = frame[[PATIENT_COLUMN, TARGET_COLUMN]].copy()
            labels[PATIENT_COLUMN] = labels[PATIENT_COLUMN].astype(str)
            labels_per_patient = labels.drop_duplicates(PATIENT_COLUMN).set_index(PATIENT_COLUMN)[
                TARGET_COLUMN
            ]
            label_values = np.empty(len(ids), dtype=object)
        offset = 0
        for patient_id, group in ordered.groupby(PATIENT_COLUMN, sort=False):
            position = id_to_position[patient_id]
            length = len(group)
            sequences[position, :length, :] = all_values[offset : offset + length]
            mask[position, :length] = True
            if labels_per_patient is not None:
                label_values[position] = labels_per_patient.loc[patient_id]
            offset += length
        return SequenceBatch(ids, sequences, mask, static_values, label_values)

    def feature_names(self) -> dict[str, tuple[str, ...]]:
        """Expose fitted transformed-column names for audit and model metadata."""

        self._check_fitted()
        return {
            "tabular": tuple(self.summary_transformer_.get_feature_names_out()),
            "static": tuple(self.static_transformer_.get_feature_names_out()),
            "sequence": tuple(self.sequence_transformer_.get_feature_names_out()),
        }
