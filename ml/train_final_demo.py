"""Train and serialize the provisional LSTM on the 1,600 development patients."""

from __future__ import annotations

import hashlib
import json
import platform
import sys
from collections import Counter
from dataclasses import asdict
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from ml.models import NeuralModelConfig, build_neural_model
from ml.preprocessing import PatientFeaturePreprocessor
from ml.splits import load_evaluated_holdout_manifest, patient_labels
from ml.validation import load_and_validate_workbook

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DATASET = REPOSITORY_ROOT / "data" / "patient_visits.xlsx"
HOLDOUT_MANIFEST = REPOSITORY_ROOT / "data" / "audit" / "evaluated_400_patient_holdout.json"
EXPERIMENT_REPORT = (
    REPOSITORY_ROOT / "data" / "reports" / "phase4_nested_cv" / "nested_cv_report.json"
)
DEFAULT_OUTPUT = REPOSITORY_ROOT / "artifacts" / "lstm_demo"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _categorical_encoding_info(transformer: Any) -> dict[str, list[str]]:
    categorical = transformer.named_transformers_.get("categorical")
    if categorical is None or "encoder" not in categorical.named_steps:
        return {}
    encoder = categorical.named_steps["encoder"]
    columns = categorical.feature_names_in_
    return {
        str(column): [str(value) for value in categories]
        for column, categories in zip(columns, encoder.categories_, strict=True)
    }


def _transformer_encoding_info(preprocessor: PatientFeaturePreprocessor) -> dict[str, Any]:
    return {
        "patient_summary": _categorical_encoding_info(preprocessor.summary_transformer_),
        "static": _categorical_encoding_info(preprocessor.static_transformer_),
        "per_visit_sequence": _categorical_encoding_info(preprocessor.sequence_transformer_),
    }


def train_final_model(output_directory: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    output = Path(output_directory)
    output.mkdir(parents=True, exist_ok=True)
    visits, validation_report = load_and_validate_workbook(DATASET)
    excluded = load_evaluated_holdout_manifest(HOLDOUT_MANIFEST, visits, dataset_path=DATASET)
    labels = patient_labels(visits)
    development_ids = tuple(
        patient_id for patient_id in labels.index if patient_id not in set(excluded)
    )
    if len(development_ids) != 1600 or set(development_ids) & set(excluded):
        raise RuntimeError("Development cohort does not match the approved 1,600/400 partition")

    experiment = json.loads(EXPERIMENT_REPORT.read_text(encoding="utf-8"))
    if experiment["development_patients"] != len(development_ids):
        raise RuntimeError("Phase 4 experiment does not match the final training cohort")
    lstm_selections = experiment["inner_selection"]["lstm"]
    config_counts = Counter(
        json.dumps(item["selected_parameters"], sort_keys=True) for item in lstm_selections
    )
    selected_config_json, occurrences = config_counts.most_common(1)[0]
    selected_config = json.loads(selected_config_json)
    if occurrences != len(lstm_selections):
        raise RuntimeError("LSTM hyperparameter selection was not consistent across outer folds")
    epoch_counts = [int(item["selected_epochs_from_inner_cv"]) for item in lstm_selections]
    final_epochs = max(1, int(np.median(epoch_counts)))
    config = NeuralModelConfig(**selected_config)

    preprocessor = PatientFeaturePreprocessor().fit(visits, development_ids)
    batch = preprocessor.transform_sequences(visits, development_ids)
    if batch.labels is None or batch.sequences.shape[0] != len(development_ids):
        raise RuntimeError("Prepared training sequences do not align with development patients")
    if not np.array_equal(batch.patient_ids, development_ids):
        raise RuntimeError("Prepared sequence ordering differs from the development patient list")
    development_records = visits.loc[
        visits["Patient_ID"].astype(str).isin(set(development_ids))
    ].sort_values(["Patient_ID", "Visit_Number", "Visit_Date"], kind="stable")
    development_records_sha256 = hashlib.sha256(
        development_records.to_csv(index=False, lineterminator="\n").encode("utf-8")
    ).hexdigest()
    model = build_neural_model(
        "lstm",
        sequence_feature_count=batch.sequences.shape[-1],
        static_feature_count=batch.static_features.shape[-1],
        config=config,
    )
    print(
        f"Training LSTM on {len(development_ids)} development patients for {final_epochs} epochs",
        flush=True,
    )
    history = model.fit(batch, epochs=final_epochs)

    model_path = output / "lstm.keras"
    preprocessing_path = output / "preprocessing.joblib"
    model.save(model_path)
    joblib.dump(preprocessor, preprocessing_path)
    feature_names = {name: list(values) for name, values in preprocessor.feature_names().items()}
    aggregate_results = experiment["aggregate_results"]
    lstm_evaluation = next(row for row in aggregate_results if row["model"] == "lstm")
    metadata = {
        "artifact_schema_version": 1,
        "model_version": "neuropredict-ms-lstm-synthetic-demo-v1",
        "model_name": "lstm",
        "project": "NeuroPredict-MS",
        "intended_use": "Synthetic technical demonstration only; not clinical validation or diagnosis.",
        "trained_at_utc": datetime.now(UTC).isoformat(),
        "training": {
            "development_patient_count": len(development_ids),
            "class_counts": {
                label: int(labels.loc[list(development_ids)].eq(label).sum())
                for label in ("Non_MS", "MS")
            },
            "excluded_previously_evaluated_holdout_patient_count": len(excluded),
            "holdout_used": False,
            "epochs": final_epochs,
            "epoch_count_basis": "median of the five LSTM outer-fold epoch counts selected solely by inner-fold early stopping",
            "loss_by_epoch": [float(value) for value in history.history["loss"]],
            "loss_note": "Training loss only; not test accuracy or an independent evaluation.",
            "seed": config.seed,
            "patient_id_set_sha256": hashlib.sha256(
                "\n".join(development_ids).encode("utf-8")
            ).hexdigest(),
        },
        "training_dataset": {
            "file_name": DATASET.name,
            "kind": "synthetic_demo",
            "sha256": validation_report["source_sha256"],
            "development_records_sha256": development_records_sha256,
            "target": "MS_Class",
            "label_generation_mechanism": "unknown; no generator found in repository or Git history",
        },
        "model_config": asdict(config),
        "feature_names": feature_names,
        "model_input": {
            "sequence_shape_per_patient": [5, batch.sequences.shape[-1]],
            "mask_shape_per_patient": [5],
            "static_shape_per_patient": [batch.static_features.shape[-1]],
            "sequence_length": 5,
            "padding": "right padded with zeros",
            "mask": "boolean; true means recorded visit, false means padding",
            "visit_order": "ascending Visit_Number and Visit_Date",
            "probability_column_order": ["Non_MS", "MS"],
            "target_label_mapping": {"Non_MS": 0, "MS": 1},
        },
        "preprocessing": {
            "artifact": preprocessing_path.name,
            "fit_scope": "all and only the 1,600 approved development patients",
            "feature_names_and_order": feature_names,
            "categorical_encoder_categories": _transformer_encoding_info(preprocessor),
            "unknown_and_not_tested_preserved_as_distinct_values": True,
            "static_features_separate_from_visit_sequences": True,
        },
        "evaluation_metadata": {
            "evaluation_source": "data/reports/phase4_nested_cv/nested_cv_report.json",
            "provisional_selection": True,
            "lstm_outer_cv_metrics_mean_and_std": lstm_evaluation,
            "all_seven_model_comparison_results": aggregate_results,
            "model_selection_optimism": "The provisional LSTM was selected after comparing outer-fold model results. These results are not independent final test performance.",
            "independent_test_performance": None,
        },
        "software_versions": {
            "python": sys.version,
            "platform": platform.platform(),
            "numpy": version("numpy"),
            "pandas": version("pandas"),
            "scikit_learn": version("scikit-learn"),
            "tensorflow": version("tensorflow"),
            "keras": version("keras"),
            "joblib": version("joblib"),
        },
        "artifact_sha256": {
            model_path.name: _sha256(model_path),
            preprocessing_path.name: _sha256(preprocessing_path),
        },
    }
    metadata_path = output / "metadata.json"
    metadata_path.write_text(
        json.dumps(metadata, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    return metadata


if __name__ == "__main__":
    result = train_final_model()
    print(
        json.dumps(
            {
                "model_version": result["model_version"],
                "development_patients": result["training"]["development_patient_count"],
                "excluded_holdout_patients": result["training"][
                    "excluded_previously_evaluated_holdout_patient_count"
                ],
                "epochs": result["training"]["epochs"],
                "artifact_directory": str(DEFAULT_OUTPUT),
            },
            indent=2,
        )
    )
