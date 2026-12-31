# Final Model Training and Backend Integration

**Phase 5 status:** complete. This is a synthetic-data technical demonstration,
not clinical validation or a diagnostic system.

## Provisional model

LSTM is the provisional application model. All five Phase 4 outer folds selected
the same configuration: 32 LSTM units, 16 dense units, dropout 0.2, L2
regularization `1e-4`, Adam learning rate `1e-3`, batch size 32, and maximum 60
inner-fit epochs. Inner-fold best-epoch counts selected for the five outer fits
were 5, 8, 6, 7, and 4. The final fit used their median: six fixed epochs.

Final training used all 1,600 development patients with preprocessing fitted
on those same development patients. The exact previously evaluated 400-patient
holdout was excluded. No final training score is reported as test performance.
The original workbook was not modified.

## Evaluation context

These are Phase 4 nested-CV internal development results, not an independent
final test. LSTM was selected after comparing model families using outer-fold
results, so selection optimism applies. The LSTM’s observed difference from
the Hybrid RNN + LSTM is small and does not show statistical superiority.

| Model | Accuracy mean ± SD | Balanced accuracy mean ± SD | ROC-AUC mean ± SD | PR-AUC mean ± SD | Brier mean ± SD |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 78.5% ± 2.8 | 78.5% ± 2.8 | 0.859 ± 0.025 | 0.867 ± 0.033 | 0.153 ± 0.016 |
| Random Forest | 76.9% ± 2.1 | 76.9% ± 2.1 | 0.859 ± 0.021 | 0.860 ± 0.030 | 0.157 ± 0.009 |
| Histogram Gradient Boosting | 77.4% ± 2.3 | 77.4% ± 2.3 | 0.855 ± 0.022 | 0.858 ± 0.030 | 0.155 ± 0.014 |
| RBF SVM | 78.6% ± 1.8 | 78.6% ± 1.8 | 0.859 ± 0.025 | 0.865 ± 0.031 | 0.153 ± 0.014 |
| Simple RNN | 78.8% ± 3.2 | 78.8% ± 3.2 | 0.861 ± 0.025 | 0.865 ± 0.027 | 0.152 ± 0.016 |
| LSTM | **79.1% ± 1.3** | **79.1% ± 1.3** | 0.861 ± 0.022 | **0.867 ± 0.026** | **0.152 ± 0.013** |
| Hybrid RNN + LSTM | 79.0% ± 2.6 | 79.0% ± 2.6 | 0.860 ± 0.020 | 0.863 ± 0.026 | 0.152 ± 0.012 |

The complete report, including precision, sensitivity, specificity, F1,
confusion matrices, per-fold results, and plots, is in
[`phase4_nested_cv/experiment_report.md`](phase4_nested_cv/experiment_report.md).
The other six model implementations and all seven comparison results remain
available.

## Serialized artifacts

The runtime bundle is `artifacts/lstm_demo/`:

- `lstm.keras` — trained architecture and weights.
- `preprocessing.joblib` — fitted preprocessing components.
- `metadata.json` — model and preprocessing feature order, category vocabularies,
  target mapping, sequence settings, selected hyperparameters, training subset
  fingerprint, package versions, Phase 4 evaluation metadata, and SHA-256
  hashes for both binary artifacts.

The metadata fingerprints both the original workbook version and the canonical
development-record subset. It records 1,600 training patients and 400 excluded
holdout patients. It contains no patient ID list. Loading verifies binary
artifact hashes and input-feature dimensions without retraining.

## Backend route

Run from the repository root in Python 3.12 after installing the pinned API
dependencies:

```powershell
python -m pip install -r requirements-api.lock -r requirements-dev.lock
python -m uvicorn backend.app.main:app --reload
```

The route is `POST /api/v1/predictions/ms-classification`. It accepts baseline
age and sex plus 2–5 visits. Visit number/date are required; numeric and
categorical clinical measurements may be omitted and are processed by the
saved training-time imputers. Invalid fields, impossible visit order, and
missing required fields return a generic validation response. Model paths and
artifact loading details are not returned by the API.

Probability outputs are ordered and named `Non_MS` and `MS`, and sum to one.
The predicted class uses a fixed 0.5 threshold. No database, authentication,
patient storage, history, or frontend integration is included in this phase.

## Limitations

- The dataset is synthetic and the label-generation mechanism is unknown.
- Outer-fold results are not an independent test; the chosen model has
  comparison-related selection optimism.
- The final fit’s training loss is not accuracy or a generalization estimate.
- TensorFlow 2.20/Keras 3 emits mask-metadata propagation warnings. Each
  recurrent layer receives the boolean mask explicitly, and tests against the
  saved model verify padded values do not change predictions.
- No cross-platform runtime or deployment validation has been performed.
- This endpoint is not for real patient records, diagnosis, triage, or treatment.
