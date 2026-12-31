# Model Architecture Implementation

**Phase 3 record:** model factories, common interfaces, and smoke tests were
implemented. Phase 5 has since trained the provisional LSTM demonstration
model. The other six factories and all seven Phase 4 results remain available.

## Traditional models

All four classifiers consume the Phase 2 patient-level feature table, with
shape `[patients, transformed_patient_features]`:

| Factory name | Estimator | Default configuration |
|---|---|---|
| `logistic_regression` | Scaled Logistic Regression | `C=1`, `lbfgs`, `max_iter=1000` |
| `random_forest` | Random Forest | 300 trees, `min_samples_leaf=2`, balanced class weights, one worker |
| `hist_gradient_boosting` | Histogram Gradient Boosting | 150 iterations, learning rate 0.05, 15 leaf nodes, L2=1 |
| `rbf_svm` | Scaled RBF SVM | `C=1`, `gamma=scale`, probability estimation enabled |

Each can be customized with a `TraditionalModelConfig` and/or per-model
parameter overrides. The adapter exposes `fit`, `predict_proba`, `predict`,
`save`, and `load`.

## Neural models

Neural factories accept a dictionary of three inputs:

| Input | Shape | Meaning |
|---|---|---|
| `sequence` | `[batch, timesteps, temporal_features]`, float32 | Transformed chronological visit sequence |
| `mask` | `[batch, timesteps]`, bool | True for real visits; False for right padding |
| `static` | `[batch, static_features]`, float32 | One row per patient's static values |

The three architectures are:

- Simple RNN → dropout → concatenate static values → regularized Dense → sigmoid.
- LSTM → dropout → concatenate static values → regularized Dense → sigmoid.
- Simple RNN (`return_sequences=True`) → LSTM → dropout → concatenate static values → regularized Dense → sigmoid.

The mask is explicitly supplied to each recurrent layer. Static age/sex
features are joined after the recurrent encoder and never repeated over visit
steps. Each network emits one `P(MS)` sigmoid value per patient. The adapter
returns two columns in the shared order `[P(Non_MS), P(MS)]`.

Defaults are 32 RNN units, 32 LSTM units, 16 dense units, dropout 0.2, L2
regularization `1e-4`, Adam learning rate `1e-3`, batch size 32, at most 100
epochs, and validation-loss early stopping with patience 8 and best-weight
restoration. All settings are configurable in `NeuralModelConfig`. Python,
NumPy, and TensorFlow seeds are set; TensorFlow deterministic ops are enabled.
Neural fitting requires explicit fold-local validation data.

TensorFlow 2.20/Keras 3 emits a nonfatal warning that its recurrent layers do
not propagate mask metadata downstream. The adapter explicitly passes the same
boolean mask to every recurrent layer, so the hybrid LSTM receives it directly.
Smoke tests alter values in padded steps and confirm predictions remain
unchanged for all three architectures.

## Artifacts and limitations

Traditional adapters use joblib serialization. Neural adapters use native
`.keras` files and load them with compilation disabled for inference. Phase 5
packages the trained LSTM, fitted preprocessing, model metadata, and backend
runtime as described below. Hardware/library differences can still affect
bitwise reproducibility; cross-platform training has not been tested.

## Reproduction

```powershell
.\.venv-ml\Scripts\python.exe -m pytest ml\tests -q
.\.venv-ml\Scripts\ruff.exe check ml
.\.venv-ml\Scripts\ruff.exe format --check ml
```

Smoke tests use small generated dummy arrays only. The workbook and patient
split manifests are not modified or used for fitting in this phase.

## Phase 5 final demonstration bundle

The provisional model is the 32-unit LSTM selected consistently in all five
Phase 4 outer folds, with a 16-unit dense layer, dropout 0.2, L2 `1e-4`, and
Adam learning rate `1e-3`. The final fit used all 1,600 development patients
for six fixed epochs, the median of the five inner-selected outer-fit epoch
counts `[5, 8, 6, 7, 4]`. The previously evaluated 400 patients were excluded.
Preprocessing was refit on only those 1,600 patients. Training loss is stored
as a training diagnostic, never called test accuracy.

The full nested-CV results remain in
[`phase4_nested_cv/experiment_report.md`](phase4_nested_cv/experiment_report.md).
LSTM mean outer-fold accuracy was 79.1% ± 1.3%, ROC-AUC 0.861 ± 0.022,
PR-AUC 0.867 ± 0.026, and Brier score 0.152 ± 0.013. Hybrid RNN + LSTM remains
an alternative (79.0% ± 2.6% accuracy, ROC-AUC 0.860 ± 0.020, Brier score
0.152 ± 0.012). The difference is small and does not establish statistical
superiority. Comparing models on outer folds and selecting LSTM introduces
model-selection optimism; these scores are not an independent final test.
They describe only the synthetic dataset, whose label-generation mechanism
remains unknown.

The checksummed runtime bundle is in `artifacts/lstm_demo/`:

- `lstm.keras` — trained LSTM weights and architecture.
- `preprocessing.joblib` — fitted numeric imputers/scalers and categorical encoders.
- `metadata.json` — feature order, fitted category vocabularies, label mapping,
  sequence/padding settings, training subset fingerprint, package versions,
  model-selection metadata, seven-model comparison metrics, and artifact hashes.

The FastAPI endpoint is `POST /api/v1/predictions/ms-classification`. It accepts
2–5 chronologically ordered visits, validates the request, applies the saved
preprocessor, and returns `MS` and `Non_MS` probabilities plus a demonstration
disclaimer. No frontend integration, patient storage, authentication, or
clinical workflow is enabled.
