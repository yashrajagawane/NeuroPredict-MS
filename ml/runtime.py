"""Load a serialized demonstration LSTM and run validated sequence inference."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml.models import NeuralModelAdapter, NeuralModelConfig
from ml.preprocessing import CURRENT_DATASET_MAX_VISITS, PatientFeaturePreprocessor, SequenceBatch

ARTIFACT_DIRECTORY = "artifacts/lstm_demo"


class ModelArtifactError(RuntimeError):
    """Raised when the model artifact bundle cannot safely be loaded."""


class ModelInputError(ValueError):
    """Raised when an inference history violates the fitted model contract."""


def default_artifact_directory() -> Path:
    configured = os.getenv("NEUROPREDICT_MS_MODEL_DIR")
    if configured:
        return Path(configured).expanduser().resolve()
    return Path(__file__).resolve().parents[1] / ARTIFACT_DIRECTORY


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_artifact_path(directory: Path, name: str) -> Path:
    if Path(name).name != name:
        raise ModelArtifactError("Model artifact manifest contains an invalid file name")
    return directory / name


def _verify_artifact(directory: Path, manifest: dict[str, Any], name: str) -> Path:
    path = _safe_artifact_path(directory, name)
    if not path.is_file():
        raise ModelArtifactError("A required model artifact is unavailable")
    expected = manifest.get("artifact_sha256", {}).get(name)
    if not isinstance(expected, str) or _sha256(path) != expected:
        raise ModelArtifactError("A model artifact failed its integrity check")
    return path


class LSTMRuntime:
    """Fitted preprocessing and LSTM bundle with a fixed binary output contract."""

    def __init__(
        self,
        model: NeuralModelAdapter,
        preprocessor: PatientFeaturePreprocessor,
        metadata: dict[str, Any],
    ) -> None:
        self.model = model
        self.preprocessor = preprocessor
        self.metadata = metadata

    @classmethod
    def load(cls, directory: Path | None = None) -> LSTMRuntime:
        artifact_directory = Path(directory or default_artifact_directory()).resolve()
        try:
            metadata_path = artifact_directory / "metadata.json"
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise ModelArtifactError("Model artifacts are unavailable or invalid") from error
        if metadata.get("artifact_schema_version") != 1 or metadata.get("model_name") != "lstm":
            raise ModelArtifactError("Model artifact metadata is incompatible")
        model_path = _verify_artifact(artifact_directory, metadata, "lstm.keras")
        preprocessor_path = _verify_artifact(artifact_directory, metadata, "preprocessing.joblib")
        try:
            preprocessor = joblib.load(preprocessor_path)
            if not isinstance(preprocessor, PatientFeaturePreprocessor):
                raise ModelArtifactError("Fitted preprocessing artifact is incompatible")
            config = NeuralModelConfig(**metadata["model_config"])
            model = NeuralModelAdapter.load(model_path, name="lstm", config=config)
        except Exception as error:
            raise ModelArtifactError("Model artifacts could not be loaded") from error
        runtime = cls(model, preprocessor, metadata)
        try:
            runtime._verify_input_dimensions()
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            raise ModelArtifactError(
                "Model and preprocessing artifacts are incompatible"
            ) from error
        return runtime

    def _verify_input_dimensions(self) -> None:
        names = self.preprocessor.feature_names()
        expected = {
            "sequence": len(names["sequence"]),
            "static": len(names["static"]),
        }
        shapes = {
            tensor.name.split(":")[0]: tuple(tensor.shape) for tensor in self.model.model.inputs
        }
        if (
            shapes.get("sequence", (None, None, None))[-1] != expected["sequence"]
            or shapes.get("static", (None, None))[-1] != expected["static"]
        ):
            raise ModelArtifactError("Model and preprocessing feature dimensions do not match")
        if self.metadata.get("feature_names") != {key: list(value) for key, value in names.items()}:
            raise ModelArtifactError("Saved feature ordering does not match fitted preprocessing")

    def prepare(self, visits: pd.DataFrame) -> SequenceBatch:
        required = {"Patient_ID", "Visit_ID", "Visit_Number", "Visit_Date"}
        missing = required - set(visits.columns)
        if missing:
            raise ModelInputError("Required visit fields are missing")
        if "MS_Class" in visits:
            raise ModelInputError("Target labels are not accepted for inference")
        patient_ids = visits["Patient_ID"].astype(str).unique()
        if len(patient_ids) != 1:
            raise ModelInputError("One patient's visit history is required per prediction")
        ordered = visits.sort_values(["Visit_Number", "Visit_Date"], kind="stable")
        visit_count = len(ordered)
        if not 2 <= visit_count <= CURRENT_DATASET_MAX_VISITS:
            raise ModelInputError("Visit history must contain between 2 and 5 visits")
        numbers = pd.to_numeric(ordered["Visit_Number"], errors="coerce").tolist()
        if numbers != list(range(1, visit_count + 1)):
            raise ModelInputError("Visit numbers must be consecutive and start at one")
        dates = pd.to_datetime(ordered["Visit_Date"], errors="coerce")
        if dates.isna().any() or not dates.is_monotonic_increasing:
            raise ModelInputError("Visit dates must be valid and chronological")
        if "Days_From_Baseline" in ordered:
            days = pd.to_numeric(ordered["Days_From_Baseline"], errors="coerce").dropna()
            if (days < 0).any() or not days.is_monotonic_increasing:
                raise ModelInputError("Days from baseline must be nonnegative and chronological")
        try:
            return self.preprocessor.transform_sequences(
                ordered, patient_ids, max_visits=CURRENT_DATASET_MAX_VISITS
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ModelInputError("Clinical visit fields are invalid for this model") from error

    def predict(self, visits: pd.DataFrame) -> dict[str, Any]:
        batch = self.prepare(visits)
        try:
            probabilities = self.model.predict_proba(batch)
        except (ValueError, TypeError, RuntimeError) as error:
            raise ModelInputError("Clinical visit fields are invalid for this model") from error
        if probabilities.shape != (1, 2) or not np.isfinite(probabilities).all():
            raise ModelArtifactError("Model returned an invalid probability output")
        if np.any(probabilities < 0) or np.any(probabilities > 1):
            raise ModelArtifactError("Model returned an out-of-range probability")
        non_ms_probability, ms_probability = (float(value) for value in probabilities[0])
        if not np.isclose(non_ms_probability + ms_probability, 1.0, atol=1e-5):
            raise ModelArtifactError("Model probability outputs do not sum to one")
        prediction = "MS" if ms_probability >= 0.5 else "Non_MS"
        return {
            "predicted_class": prediction,
            "probabilities": {"Non_MS": non_ms_probability, "MS": ms_probability},
            "model_version": self.metadata["model_version"],
        }
