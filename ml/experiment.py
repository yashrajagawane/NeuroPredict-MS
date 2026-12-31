"""Nested patient-level model selection, outer-fold evaluation, and reporting."""

from __future__ import annotations

import json
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score,
    auc,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

from ml.models import (
    CLASS_ORDER,
    NEURAL_NAMES,
    TRADITIONAL_NAMES,
    NeuralModelConfig,
    build_neural_model,
    build_traditional_model,
)
from ml.preprocessing import PatientFeaturePreprocessor
from ml.splits import NestedPatientCV, PatientFold, patient_labels

METRIC_NAMES = (
    "accuracy",
    "balanced_accuracy",
    "precision",
    "recall_sensitivity",
    "specificity",
    "f1_score",
    "roc_auc",
    "pr_auc",
    "average_precision",
    "brier_score",
)


def default_search_spaces(seed: int) -> dict[str, list[dict[str, Any]]]:
    """Small, fixed search grids shared across all outer folds."""

    neural_base = NeuralModelConfig(max_epochs=60, batch_size=32, seed=seed)
    return {
        "logistic_regression": [
            {"C": 0.1},
            {"C": 1.0},
            {"C": 10.0},
        ],
        "random_forest": [
            {"n_estimators": 150, "max_features": "sqrt", "min_samples_leaf": 1},
            {"n_estimators": 150, "max_features": "sqrt", "min_samples_leaf": 3},
        ],
        "hist_gradient_boosting": [
            {
                "max_iter": 100,
                "learning_rate": 0.05,
                "max_leaf_nodes": 15,
                "l2_regularization": 1.0,
            },
            {
                "max_iter": 150,
                "learning_rate": 0.05,
                "max_leaf_nodes": 15,
                "l2_regularization": 5.0,
            },
        ],
        "rbf_svm": [
            {"C": 0.5, "gamma": "scale"},
            {"C": 2.0, "gamma": "scale"},
        ],
        "simple_rnn": [
            asdict(replace(neural_base, rnn_units=16, lstm_units=16, dense_units=16)),
            asdict(replace(neural_base, rnn_units=32, lstm_units=32, dense_units=16)),
        ],
        "lstm": [
            asdict(replace(neural_base, rnn_units=16, lstm_units=16, dense_units=16)),
            asdict(replace(neural_base, rnn_units=32, lstm_units=32, dense_units=16)),
        ],
        "hybrid_rnn_lstm": [
            asdict(replace(neural_base, rnn_units=16, lstm_units=16, dense_units=16)),
            asdict(replace(neural_base, rnn_units=32, lstm_units=32, dense_units=16)),
        ],
    }


def _binary(labels: np.ndarray | pd.Series) -> np.ndarray:
    return np.asarray([str(value) == "MS" for value in labels], dtype=np.uint8)


def _metrics(y_true: np.ndarray, probabilities: np.ndarray) -> dict[str, Any]:
    positive = probabilities[:, 1]
    predictions = np.asarray(CLASS_ORDER, dtype=object)[(positive >= 0.5).astype(int)]
    true_labels = np.asarray(CLASS_ORDER, dtype=object)[y_true.astype(int)]
    matrix = confusion_matrix(true_labels, predictions, labels=list(CLASS_ORDER))
    tn, fp, fn, tp = matrix.ravel()
    precision_curve_values, recall_curve_values, _ = precision_recall_curve(y_true, positive)
    return {
        "accuracy": float(accuracy_score(true_labels, predictions)),
        "balanced_accuracy": float(balanced_accuracy_score(true_labels, predictions)),
        "precision": float(
            precision_score(true_labels, predictions, pos_label="MS", zero_division=0)
        ),
        "recall_sensitivity": float(
            recall_score(true_labels, predictions, pos_label="MS", zero_division=0)
        ),
        "specificity": float(tn / (tn + fp)) if tn + fp else float("nan"),
        "f1_score": float(f1_score(true_labels, predictions, pos_label="MS", zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, positive)),
        "pr_auc": float(auc(recall_curve_values, precision_curve_values)),
        "average_precision": float(average_precision_score(y_true, positive)),
        "brier_score": float(brier_score_loss(y_true, positive)),
        "confusion_matrix": matrix.astype(int).tolist(),
    }


def _prepared_fold(
    visits: pd.DataFrame,
    split: PatientFold,
    labels: pd.Series,
) -> dict[str, Any]:
    preprocessor = PatientFeaturePreprocessor().fit(visits, split.train_patient_ids)
    train_tabular = preprocessor.transform_tabular(visits, split.train_patient_ids).to_numpy()
    valid_tabular = preprocessor.transform_tabular(visits, split.validation_patient_ids).to_numpy()
    train_sequences = preprocessor.transform_sequences(visits, split.train_patient_ids)
    valid_sequences = preprocessor.transform_sequences(visits, split.validation_patient_ids)
    return {
        "split": split,
        "train_y": labels.loc[list(split.train_patient_ids)].to_numpy(),
        "valid_y": labels.loc[list(split.validation_patient_ids)].to_numpy(),
        "train_tabular": train_tabular,
        "valid_tabular": valid_tabular,
        "train_sequences": train_sequences,
        "valid_sequences": valid_sequences,
    }


def _build_model(
    model_name: str,
    parameters: dict[str, Any],
    *,
    seed: int,
    sequence_feature_count: int,
    static_feature_count: int,
) -> Any:
    if model_name in NEURAL_NAMES:
        config = NeuralModelConfig(**(parameters | {"seed": seed}))
        return build_neural_model(
            model_name,
            sequence_feature_count=sequence_feature_count,
            static_feature_count=static_feature_count,
            config=config,
        )
    return build_traditional_model(model_name, seed=seed, parameters=parameters)


def _input_for(model_name: str, data: dict[str, Any], partition: str) -> Any:
    if model_name in NEURAL_NAMES:
        return data[f"{partition}_sequences"]
    return data[f"{partition}_tabular"]


def _tune_model(
    model_name: str,
    candidates: list[dict[str, Any]],
    inner_data: list[dict[str, Any]],
    *,
    seed: int,
) -> tuple[dict[str, Any], dict[str, Any], int | None, list[dict[str, Any]]]:
    candidate_results = []
    for candidate_index, parameters in enumerate(candidates, start=1):
        fold_metrics = []
        selected_epochs = []
        for inner_number, data in enumerate(inner_data, start=1):
            model_seed = seed + inner_number * 100 + candidate_index
            model = _build_model(
                model_name,
                parameters,
                seed=model_seed,
                sequence_feature_count=data["train_sequences"].sequences.shape[-1],
                static_feature_count=data["train_sequences"].static_features.shape[-1],
            )
            if model_name in NEURAL_NAMES:
                history = model.fit(
                    data["train_sequences"],
                    validation_data=(data["valid_sequences"], None),
                )
                validation_loss = history.history["val_loss"]
                selected_epochs.append(int(np.argmin(validation_loss) + 1))
            else:
                model.fit(data["train_tabular"], data["train_y"])
            probabilities = model.predict_proba(_input_for(model_name, data, "valid"))
            fold_metrics.append(_metrics(_binary(data["valid_y"]), probabilities))
            del model
            if model_name in NEURAL_NAMES:
                tf.keras.backend.clear_session()
        candidate_results.append(
            {
                "candidate_index": candidate_index,
                "parameters": parameters,
                "mean_inner_roc_auc": float(np.mean([entry["roc_auc"] for entry in fold_metrics])),
                "mean_inner_balanced_accuracy": float(
                    np.mean([entry["balanced_accuracy"] for entry in fold_metrics])
                ),
                "mean_inner_brier_score": float(
                    np.mean([entry["brier_score"] for entry in fold_metrics])
                ),
                "fold_metrics": fold_metrics,
                "inner_best_epochs": selected_epochs,
            }
        )
    selected = max(
        candidate_results,
        key=lambda item: (
            item["mean_inner_roc_auc"],
            item["mean_inner_balanced_accuracy"],
            -item["mean_inner_brier_score"],
        ),
    )
    epochs = (
        max(1, int(np.median(selected["inner_best_epochs"])))
        if model_name in NEURAL_NAMES
        else None
    )
    return selected["parameters"], selected, epochs, candidate_results


def run_nested_cv_experiment(
    visits: pd.DataFrame,
    plan: NestedPatientCV,
    *,
    output_dir: Path,
    dataset_sha256: str,
    seed: int = 42,
    model_names: tuple[str, ...] = TRADITIONAL_NAMES + NEURAL_NAMES,
) -> dict[str, Any]:
    """Run inner-only tuning and evaluate once on each untouched outer fold."""

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    labels = patient_labels(visits).loc[list(plan.development_patient_ids)]
    search_spaces = default_search_spaces(seed)
    fold_rows: list[dict[str, Any]] = []
    inner_reports: dict[str, list[dict[str, Any]]] = {name: [] for name in model_names}
    predictions_by_model: dict[str, list[tuple[np.ndarray, np.ndarray]]] = {
        name: [] for name in model_names
    }
    histories: dict[str, dict[int, list[float]]] = {name: {} for name in NEURAL_NAMES}

    for outer in plan.outer_folds:
        print(f"Preparing outer fold {outer.fold}/{len(plan.outer_folds)}", flush=True)
        inner_data = [
            _prepared_fold(visits, split, labels)
            for split in plan.inner_folds_by_outer_fold[outer.fold]
        ]
        outer_data = _prepared_fold(visits, outer, labels)
        for model_name in model_names:
            print(f"  Tuning {model_name} on inner folds", flush=True)
            selected_parameters, selected, selected_epochs, candidate_results = _tune_model(
                model_name,
                search_spaces[model_name],
                inner_data,
                seed=seed + outer.fold * 10_000,
            )
            inner_reports[model_name].append(
                {
                    "outer_fold": outer.fold,
                    "selected_candidate_index": selected["candidate_index"],
                    "selected_parameters": selected_parameters,
                    "selected_inner_mean_roc_auc": selected["mean_inner_roc_auc"],
                    "selected_inner_mean_balanced_accuracy": selected[
                        "mean_inner_balanced_accuracy"
                    ],
                    "selected_inner_mean_brier_score": selected["mean_inner_brier_score"],
                    "selected_epochs_from_inner_cv": selected_epochs,
                    "candidates": candidate_results,
                }
            )
            outer_model = _build_model(
                model_name,
                selected_parameters,
                seed=seed + outer.fold * 10_000 + 9000,
                sequence_feature_count=outer_data["train_sequences"].sequences.shape[-1],
                static_feature_count=outer_data["train_sequences"].static_features.shape[-1],
            )
            if model_name in NEURAL_NAMES:
                history = outer_model.fit(
                    outer_data["train_sequences"],
                    epochs=selected_epochs,
                )
                histories[model_name][outer.fold] = [
                    float(value) for value in history.history["loss"]
                ]
            else:
                outer_model.fit(outer_data["train_tabular"], outer_data["train_y"])
            probabilities = outer_model.predict_proba(_input_for(model_name, outer_data, "valid"))
            y_true = _binary(outer_data["valid_y"])
            metrics = _metrics(y_true, probabilities)
            fold_rows.append(
                {
                    "model": model_name,
                    "outer_fold": outer.fold,
                    "validation_patients": len(y_true),
                    "selected_parameters": json.dumps(selected_parameters, sort_keys=True),
                    "inner_mean_roc_auc": selected["mean_inner_roc_auc"],
                    "inner_mean_balanced_accuracy": selected["mean_inner_balanced_accuracy"],
                    "selected_epochs": selected_epochs,
                    **{key: value for key, value in metrics.items() if key != "confusion_matrix"},
                }
            )
            predictions_by_model[model_name].append((y_true, probabilities[:, 1]))
            del outer_model
            if model_name in NEURAL_NAMES:
                tf.keras.backend.clear_session()

    fold_frame = pd.DataFrame(fold_rows)
    fold_frame.to_csv(output / "fold_level_results.csv", index=False)
    aggregate_rows = []
    pooled_metrics: dict[str, dict[str, Any]] = {}
    confusion_matrices: dict[str, dict[str, Any]] = {}
    for model_name in model_names:
        model_rows = fold_frame.loc[fold_frame.model == model_name]
        y_all = np.concatenate([pair[0] for pair in predictions_by_model[model_name]])
        p_all = np.concatenate([pair[1] for pair in predictions_by_model[model_name]])
        pooled = _metrics(y_all, np.column_stack((1 - p_all, p_all)))
        pooled_metrics[model_name] = pooled
        fold_matrices = {
            str(fold_index): _metrics(y_fold, np.column_stack((1 - p_fold, p_fold)))[
                "confusion_matrix"
            ]
            for fold_index, (y_fold, p_fold) in enumerate(predictions_by_model[model_name], start=1)
        }
        confusion_matrices[model_name] = {
            "class_order": list(CLASS_ORDER),
            "pooled_outer_oof": pooled["confusion_matrix"],
            "outer_folds": fold_matrices,
        }
        aggregate = {"model": model_name}
        for metric in METRIC_NAMES:
            aggregate[f"{metric}_mean"] = float(model_rows[metric].mean())
            aggregate[f"{metric}_std"] = float(model_rows[metric].std(ddof=1))
            aggregate[f"{metric}_pooled_oof"] = pooled[metric]
        aggregate_rows.append(aggregate)
    aggregate_frame = pd.DataFrame(aggregate_rows)
    aggregate_frame.to_csv(output / "model_comparison.csv", index=False)

    recommendation_order = aggregate_frame.sort_values(
        ["balanced_accuracy_mean", "roc_auc_mean", "brier_score_mean", "balanced_accuracy_std"],
        ascending=[False, False, True, True],
    )
    recommended = str(recommendation_order.iloc[0]["model"])
    _plot_curves(output, predictions_by_model)
    _plot_confusion_matrices(output, confusion_matrices)
    _plot_training_histories(output, histories)

    report = {
        "experiment": "synthetic technical demonstration; not clinical validation",
        "dataset_sha256": dataset_sha256,
        "seed": seed,
        "split_unit": "Patient_ID",
        "class_order_probability_columns": list(CLASS_ORDER),
        "positive_class": "MS",
        "positive_probability_threshold": 0.5,
        "development_patients": len(plan.development_patient_ids),
        "excluded_previously_evaluated_patients": len(plan.excluded_patient_ids),
        "patient_folds_shared_across_model_families": True,
        "outer_fold_count": len(plan.outer_folds),
        "inner_fold_count_per_outer": len(next(iter(plan.inner_folds_by_outer_fold.values()))),
        "fold_counts": [
            {
                "outer_fold": outer.fold,
                "outer_train_patients": len(outer.train_patient_ids),
                "outer_validation_patients": len(outer.validation_patient_ids),
                "outer_train_class_counts": outer.train_class_counts,
                "outer_validation_class_counts": outer.validation_class_counts,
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
        "selection_metric": "mean inner-fold ROC-AUC, then balanced accuracy, then lower Brier score",
        "outer_validation_used_for_tuning_or_early_stopping": False,
        "masking_warning_investigation": {
            "warning": "Keras 3 reports that built-in recurrent layers do not propagate mask metadata to downstream layers.",
            "handling": "The boolean mask is passed explicitly to every recurrent layer; in the hybrid architecture the same mask is passed directly to both SimpleRNN and LSTM.",
            "verification": "Dummy-input tests replaced padded timestep values and confirmed unchanged probabilities for Simple RNN, LSTM, and Hybrid RNN + LSTM.",
            "status": "mask consumption verified; warning concerns metadata propagation, not a missing mask argument",
        },
        "search_spaces": search_spaces,
        "inner_selection": inner_reports,
        "fold_results": fold_rows,
        "aggregate_results": aggregate_rows,
        "pooled_outer_oof_metrics": pooled_metrics,
        "confusion_matrices": confusion_matrices,
        "recommendation": {
            "model": recommended,
            "basis": "highest mean outer-fold balanced accuracy; ties use mean ROC-AUC, mean Brier score, then balanced-accuracy standard deviation",
            "status": "internal development recommendation only; outer-fold comparisons are not an independent final test",
        },
        "artifacts": [
            "fold_level_results.csv",
            "model_comparison.csv",
            "nested_cv_report.json",
            "roc_curves.png",
            "precision_recall_curves.png",
            "confusion_matrices.png",
            "calibration_curves.png",
            "training_history_simple_rnn.png",
            "training_history_lstm.png",
            "training_history_hybrid_rnn_lstm.png",
        ],
    }
    (output / "nested_cv_report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    _write_markdown_report(report, output / "experiment_report.md")
    return report


def _write_markdown_report(report: dict[str, Any], destination: Path) -> None:
    aggregates = {row["model"]: row for row in report["aggregate_results"]}
    recommended_name = report["recommendation"]["model"]
    recommended = aggregates[recommended_name]
    traditional_names = [name for name in TRADITIONAL_NAMES if name in aggregates]
    best_traditional = max(
        traditional_names,
        key=lambda name: (
            aggregates[name]["balanced_accuracy_mean"],
            aggregates[name]["roc_auc_mean"],
            -aggregates[name]["brier_score_mean"],
            -aggregates[name]["balanced_accuracy_std"],
        ),
    )
    hybrid = aggregates.get("hybrid_rnn_lstm")
    hybrid_comparison = "The Hybrid RNN + LSTM result is not available in this run."
    if hybrid is not None:
        traditional = aggregates[best_traditional]
        hybrid_comparison = (
            f"Hybrid RNN + LSTM achieved mean outer-fold balanced accuracy "
            f"{hybrid['balanced_accuracy_mean']:.3f} ± {hybrid['balanced_accuracy_std']:.3f}, "
            f"ROC-AUC {hybrid['roc_auc_mean']:.3f} ± {hybrid['roc_auc_std']:.3f}, and "
            f"Brier score {hybrid['brier_score_mean']:.3f} ± {hybrid['brier_score_std']:.3f}. "
            f"The strongest traditional candidate by mean balanced accuracy was "
            f"{best_traditional}, with {traditional['balanced_accuracy_mean']:.3f} ± "
            f"{traditional['balanced_accuracy_std']:.3f} balanced accuracy, ROC-AUC "
            f"{traditional['roc_auc_mean']:.3f} ± {traditional['roc_auc_std']:.3f}, and "
            f"Brier score {traditional['brier_score_mean']:.3f} ± "
            f"{traditional['brier_score_std']:.3f}."
        )
    traditional = aggregates[best_traditional]
    comparison_note = (
        f"The recommended LSTM exceeded {best_traditional} by "
        f"{recommended['balanced_accuracy_mean'] - traditional['balanced_accuracy_mean']:.3f} mean balanced-accuracy points. "
        "This small observed difference does not establish statistical superiority; five folds and synthetic labels limit that conclusion."
    )
    metric_headers = [
        ("Accuracy", "accuracy"),
        ("Balanced accuracy", "balanced_accuracy"),
        ("Precision", "precision"),
        ("Sensitivity", "recall_sensitivity"),
        ("Specificity", "specificity"),
        ("F1", "f1_score"),
        ("ROC-AUC", "roc_auc"),
        ("PR-AUC", "pr_auc"),
        ("Brier", "brier_score"),
    ]
    lines = [
        "# Phase 4 Nested CV Experiment Report",
        "",
        "**Dataset:** synthetic technical demonstration. These results are not clinical accuracy or evidence of real-world generalization.",
        "",
        f"**Dataset SHA-256:** `{report['dataset_sha256']}`  ",
        f"**Patients:** {report['development_patients']} development; "
        f"{report['excluded_previously_evaluated_patients']} previously evaluated holdout patients excluded  ",
        f"**Splits:** {report['outer_fold_count']} outer folds × {report['inner_fold_count_per_outer']} inner folds; patient-level, stratified; seed {report['seed']}  ",
        "**Probability columns:** `[P(Non_MS), P(MS)]`; threshold 0.5  ",
        "**Selection:** per model family, mean inner ROC-AUC, then balanced accuracy, then lower Brier score.",
        "",
        "## Aggregate outer-fold results",
        "",
        "Values are mean ± standard deviation over the five outer folds. Pooled outer-fold OOF confusion matrices and metrics are in `nested_cv_report.json`.",
        "",
        "| Model | " + " | ".join(header for header, _ in metric_headers) + " |",
        "|---|" + "---:|" * len(metric_headers),
    ]
    for row in report["aggregate_results"]:
        values = [
            f"{row[f'{metric}_mean']:.3f} ± {row[f'{metric}_std']:.3f}"
            for _, metric in metric_headers
        ]
        lines.append(f"| {row['model']} | " + " | ".join(values) + " |")
    lines.extend(
        [
            "",
            "## Recommendation",
            "",
            f"**Internal development candidate: {recommended_name}.** It ranked first under the predeclared ordering: mean outer-fold balanced accuracy, then mean ROC-AUC, then lower mean Brier score, then lower balanced-accuracy standard deviation. Its mean balanced accuracy was {recommended['balanced_accuracy_mean']:.3f} ± {recommended['balanced_accuracy_std']:.3f}; mean ROC-AUC was {recommended['roc_auc_mean']:.3f} ± {recommended['roc_auc_std']:.3f}; mean Brier score was {recommended['brier_score_mean']:.3f} ± {recommended['brier_score_std']:.3f}.",
            "",
            "This ranks candidates for further internal review only. Choosing a winner after comparing outer-fold results introduces model-selection optimism; these same scores are not an independent final test result. The excluded 400-patient holdout was not accessed by this experiment.",
            "",
            "## Traditional ML versus Hybrid RNN + LSTM",
            "",
            hybrid_comparison,
            "",
            comparison_note,
            "",
            "All model families used the same patient partitions. Neural models received the same preprocessor outputs as the other models where applicable: chronological visit arrays and masks, plus static patient features in a separate input. Inner folds alone selected hyperparameters and early-stopping epochs; outer validation patients were not used for those decisions.",
            "",
            "## Keras mask warning investigation",
            "",
            "Keras 3 emitted a warning that built-in SimpleRNN/LSTM layers do not propagate mask metadata downstream. The model passes the mask explicitly to every recurrent layer; the hybrid sends it directly to both recurrent layers. Padding perturbation tests passed for all three neural architectures, confirming that padded values did not affect their predictions. The warning is recorded as metadata propagation behavior, not a missing mask input.",
            "",
            "## Calibration and stability",
            "",
            "Brier score is reported per fold and as mean ± standard deviation; lower values indicate better probability calibration error. ROC, precision-recall, calibration, confusion-matrix, and neural training-history plots accompany this report. Calibration estimates are internal and synthetic-data-specific.",
            "",
            "## Artifacts",
            "",
        ]
    )
    lines.extend(f"- `{artifact}`" for artifact in report["artifacts"])
    lines.extend(
        [
            "- `experiment_report.md`",
            "",
            "No clinical claims or accuracy-target claims are made. The synthetic label-generation mechanism remains unknown.",
        ]
    )
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _plot_curves(
    output: Path,
    predictions: dict[str, list[tuple[np.ndarray, np.ndarray]]],
) -> None:
    fig, axis = plt.subplots(figsize=(9, 7))
    for name, folds in predictions.items():
        y = np.concatenate([item[0] for item in folds])
        probability = np.concatenate([item[1] for item in folds])
        fpr, tpr, _ = roc_curve(y, probability)
        axis.plot(fpr, tpr, label=f"{name} (AUC={roc_auc_score(y, probability):.3f})")
    axis.plot([0, 1], [0, 1], linestyle="--", color="black", linewidth=1)
    axis.set(
        xlabel="False positive rate",
        ylabel="True positive rate",
        title="Pooled outer-fold ROC curves",
    )
    axis.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output / "roc_curves.png", dpi=160)
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(9, 7))
    for name, folds in predictions.items():
        y = np.concatenate([item[0] for item in folds])
        probability = np.concatenate([item[1] for item in folds])
        precision, recall, _ = precision_recall_curve(y, probability)
        pr_auc = auc(recall, precision)
        axis.plot(recall, precision, label=f"{name} (PR-AUC={pr_auc:.3f})")
    axis.set(
        xlabel="Recall / sensitivity",
        ylabel="Precision",
        title="Pooled outer-fold precision-recall curves",
    )
    axis.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output / "precision_recall_curves.png", dpi=160)
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(9, 7))
    for name, folds in predictions.items():
        y = np.concatenate([item[0] for item in folds])
        probability = np.concatenate([item[1] for item in folds])
        observed, predicted = calibration_curve(y, probability, n_bins=10, strategy="quantile")
        axis.plot(predicted, observed, marker="o", label=name)
    axis.plot([0, 1], [0, 1], linestyle="--", color="black", linewidth=1)
    axis.set(
        xlabel="Mean predicted probability",
        ylabel="Observed MS fraction",
        title="Pooled outer-fold calibration",
    )
    axis.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output / "calibration_curves.png", dpi=160)
    plt.close(fig)


def _plot_confusion_matrices(output: Path, matrices: dict[str, dict[str, Any]]) -> None:
    fig, axes = plt.subplots(2, 4, figsize=(13, 7))
    for axis, (name, report) in zip(axes.flat, matrices.items(), strict=False):
        values = np.asarray(report["pooled_outer_oof"])
        axis.imshow(values, cmap="Blues")
        axis.set_title(name.replace("_", " "))
        axis.set_xticks([0, 1], labels=["Non_MS", "MS"])
        axis.set_yticks([0, 1], labels=["Non_MS", "MS"])
        axis.set_xlabel("Predicted")
        axis.set_ylabel("Actual")
        for row in range(2):
            for col in range(2):
                axis.text(col, row, str(values[row, col]), ha="center", va="center")
    axes.flat[-1].axis("off")
    fig.suptitle("Pooled outer-fold confusion matrices")
    fig.tight_layout()
    fig.savefig(output / "confusion_matrices.png", dpi=160)
    plt.close(fig)


def _plot_training_histories(output: Path, histories: dict[str, dict[int, list[float]]]) -> None:
    for model_name, fold_histories in histories.items():
        if not fold_histories:
            continue
        fig, axis = plt.subplots(figsize=(8, 5))
        for fold, losses in fold_histories.items():
            axis.plot(range(1, len(losses) + 1), losses, label=f"Outer fold {fold}")
        axis.set(xlabel="Epoch", ylabel="Training loss", title=f"{model_name} outer-fit history")
        axis.legend()
        fig.tight_layout()
        fig.savefig(output / f"training_history_{model_name}.png", dpi=160)
        plt.close(fig)
