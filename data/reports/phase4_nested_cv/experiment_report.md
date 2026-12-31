# Phase 4 Nested CV Experiment Report

**Dataset:** synthetic technical demonstration. These results are not clinical accuracy or evidence of real-world generalization.

**Dataset SHA-256:** `3ec9e4e4a8f99e783cd1357ede1803f7ee0c1d413ab2104415366730cc518e01`
**Patients:** 1600 development; 400 previously evaluated holdout patients excluded
**Splits:** 5 outer folds × 4 inner folds; patient-level, stratified; seed 42
**Probability columns:** `[P(Non_MS), P(MS)]`; threshold 0.5
**Selection:** per model family, mean inner ROC-AUC, then balanced accuracy, then lower Brier score.

## Aggregate outer-fold results

Values are mean ± standard deviation over the five outer folds. Pooled outer-fold OOF confusion matrices and metrics are in `nested_cv_report.json`.

| Model | Accuracy | Balanced accuracy | Precision | Sensitivity | Specificity | F1 | ROC-AUC | PR-AUC | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| logistic_regression | 0.785 ± 0.028 | 0.785 ± 0.028 | 0.792 ± 0.036 | 0.775 ± 0.022 | 0.795 ± 0.040 | 0.783 ± 0.026 | 0.859 ± 0.025 | 0.867 ± 0.033 | 0.153 ± 0.016 |
| random_forest | 0.769 ± 0.021 | 0.769 ± 0.021 | 0.765 ± 0.023 | 0.776 ± 0.021 | 0.761 ± 0.026 | 0.770 ± 0.021 | 0.859 ± 0.021 | 0.860 ± 0.030 | 0.157 ± 0.009 |
| hist_gradient_boosting | 0.774 ± 0.023 | 0.774 ± 0.023 | 0.771 ± 0.023 | 0.781 ± 0.030 | 0.767 ± 0.024 | 0.776 ± 0.024 | 0.855 ± 0.022 | 0.858 ± 0.030 | 0.155 ± 0.014 |
| rbf_svm | 0.786 ± 0.018 | 0.786 ± 0.018 | 0.780 ± 0.019 | 0.795 ± 0.016 | 0.776 ± 0.020 | 0.788 ± 0.017 | 0.859 ± 0.025 | 0.865 ± 0.031 | 0.153 ± 0.014 |
| simple_rnn | 0.788 ± 0.032 | 0.788 ± 0.032 | 0.793 ± 0.029 | 0.778 ± 0.042 | 0.797 ± 0.029 | 0.785 ± 0.034 | 0.861 ± 0.025 | 0.865 ± 0.027 | 0.152 ± 0.016 |
| lstm | 0.791 ± 0.013 | 0.791 ± 0.013 | 0.796 ± 0.016 | 0.784 ± 0.028 | 0.799 ± 0.024 | 0.790 ± 0.015 | 0.861 ± 0.022 | 0.867 ± 0.026 | 0.152 ± 0.013 |
| hybrid_rnn_lstm | 0.790 ± 0.026 | 0.790 ± 0.026 | 0.806 ± 0.036 | 0.766 ± 0.047 | 0.814 ± 0.044 | 0.785 ± 0.029 | 0.860 ± 0.020 | 0.863 ± 0.026 | 0.152 ± 0.012 |

## Recommendation

**Internal development candidate: lstm.** It ranked first under the predeclared ordering: mean outer-fold balanced accuracy, then mean ROC-AUC, then lower mean Brier score, then lower balanced-accuracy standard deviation. Its mean balanced accuracy was 0.791 ± 0.013; mean ROC-AUC was 0.861 ± 0.022; mean Brier score was 0.152 ± 0.013.

This ranks candidates for further internal review only. Choosing a winner after comparing outer-fold results introduces model-selection optimism; these same scores are not an independent final test result. The excluded 400-patient holdout was not accessed by this experiment.

## Traditional ML versus Hybrid RNN + LSTM

Hybrid RNN + LSTM achieved mean outer-fold balanced accuracy 0.790 ± 0.026, ROC-AUC 0.860 ± 0.020, and Brier score 0.152 ± 0.012. The strongest traditional candidate by mean balanced accuracy was rbf_svm, with 0.786 ± 0.018 balanced accuracy, ROC-AUC 0.859 ± 0.025, and Brier score 0.153 ± 0.014.

The recommended LSTM exceeded rbf_svm by 0.006 mean balanced-accuracy points. This small observed difference does not establish statistical superiority; five folds and synthetic labels limit that conclusion.

All model families used the same patient partitions. Neural models received the same preprocessor outputs as the other models where applicable: chronological visit arrays and masks, plus static patient features in a separate input. Inner folds alone selected hyperparameters and early-stopping epochs; outer validation patients were not used for those decisions.

## Keras mask warning investigation

Keras 3 emitted a warning that built-in SimpleRNN/LSTM layers do not propagate mask metadata downstream. The model passes the mask explicitly to every recurrent layer; the hybrid sends it directly to both recurrent layers. Padding perturbation tests passed for all three neural architectures, confirming that padded values did not affect their predictions. The warning is recorded as metadata propagation behavior, not a missing mask input.

## Calibration and stability

Brier score is reported per fold and as mean ± standard deviation; lower values indicate better probability calibration error. ROC, precision-recall, calibration, confusion-matrix, and neural training-history plots accompany this report. Calibration estimates are internal and synthetic-data-specific.

## Artifacts

- `fold_level_results.csv`
- `model_comparison.csv`
- `nested_cv_report.json`
- `roc_curves.png`
- `precision_recall_curves.png`
- `confusion_matrices.png`
- `calibration_curves.png`
- `training_history_simple_rnn.png`
- `training_history_lstm.png`
- `training_history_hybrid_rnn_lstm.png`
- `experiment_report.md`

No clinical claims or accuracy-target claims are made. The synthetic label-generation mechanism remains unknown.
