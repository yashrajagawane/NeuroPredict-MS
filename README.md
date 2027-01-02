<a id="top"></a>
<h1 align="center">
  <img src="docs/assets/neuropredict.svg" alt="NeuroPredict-MS — Multiple sclerosis classification on synthetic data" width="100%">
</h1>

<p align="center">
  <a href="https://github.com/yashrajagawane/NeuroPredict-MS/actions/workflows/ci.yml"><img src="https://github.com/yashrajagawane/NeuroPredict-MS/actions/workflows/ci.yml/badge.svg?branch=main" alt="Project checks on main"></a>
  &nbsp; <a href="LICENSE">MIT license</a>
  &nbsp;·&nbsp; <a href="output/pdf/NeuroPredict_MS_Panel_Report.pdf"><strong>Project report (PDF)</strong></a>
  &nbsp;·&nbsp; <a href="data/reports/phase4_nested_cv/experiment_report.md">Research results</a>
</p>

<p align="center">
  <a href="#application-tour">Application tour</a> &nbsp; / &nbsp;
  <a href="#model-performance">Model performance</a> &nbsp; / &nbsp;
  <a href="#quick-start">Quick start</a> &nbsp; / &nbsp;
  <a href="#architecture">Architecture</a> &nbsp; / &nbsp;
  <a href="#development">Development</a>
</p>

**NeuroPredict-MS** takes a synthetic patient's baseline and two to five recorded visits, then uses a trained LSTM to classify the history as **MS** or **Non-MS**. You can run one prediction locally, trace a saved result back to its original inputs, or compare seven models on the same patient groups.

> [!IMPORTANT]
> **Academic demonstration only.** The data are synthetic and the original label-generation method is unknown. The model classifies recorded status (`MS_Class`). It cannot establish a diagnosis, predict future MS onset, or guide treatment. Never enter real patient data.

## Application tour

![The research prediction form shows a synthetic baseline, the first visit, and a two-visit LSTM result of 78.3% Non-MS and 21.7% MS.](docs/assets/prediction.png)

*The [two-visit example](#try-a-prediction) produced this result through the local FastAPI endpoint. The percentages describe one model output. Accuracy measures agreement with labels across many examples.*

| In the workspace | What you can do |
| --- | --- |
| **Patients** | Register, search and edit fictional profiles belonging to your account. |
| **Visit history** | Review changes in symptoms, MRI findings, oligoclonal band status and EDSS across dated visits. |
| **Research prediction** | Select a patient, check the visit sequence and choose **Predict and save result**. |
| **Prediction history** | Reopen the exact input snapshot, probabilities, timestamp, model version and file checksums, even after subsequent visit edits. |
| **Model registry** | Inspect model provenance. Administrators can register, activate or deactivate a version. |
| **Model performance** | Explore the recorded comparison, confusion matrix and ROC curves without retraining. |

## Model performance

The LSTM averaged **79.1% accuracy** across five outer validation folds, with a standard deviation of **1.3 percentage points**. The hybrid RNN + LSTM averaged **79.0%**. The LSTM had less variation across folds, but the small difference in means does not establish statistical superiority.

| Synthetic workbook | Development set | Evaluation | Model families |
| :---: | :---: | :---: | :---: |
| **2,000 patients** | **1,600 patients** | **5 × 4 folds** | **7 models** |
| 8,365 visits | 800 per class | Outer × inner | 4 traditional · 3 recurrent |

**How to read the results.** Every visit from a patient stayed in the same partition. The pipeline fit preprocessing on training patients only and used the inner folds for tuning and early stopping. It excluded 400 previously evaluated patients. Choosing the LSTM after comparing the outer folds can make its reported performance look optimistic. There is **no independent final test** or clinical validation.

![Pooled LSTM confusion matrix with 639 correct Non-MS and 627 correct MS classifications alongside ROC curves for all seven models.](docs/assets/evaluation.png)

At the fixed **0.5 threshold**, the pooled predictions matched **1,266 of 1,600** synthetic labels. The LSTM classified 161 Non-MS examples as MS and 173 MS examples as Non-MS. The curves pool out-of-fold predictions, so their areas can differ slightly from the fold averages below.

### Seven models on the same folds

| Model | Mean accuracy | Fold SD¹ | F1 | ROC-AUC |
| :--- | ---: | ---: | ---: | ---: |
| **LSTM · selected for the demo** | **79.1%** | **1.3** | **0.790** | **0.861** |
| Hybrid RNN + LSTM | 79.0% | 2.6 | 0.785 | 0.860 |
| Simple RNN | 78.8% | 3.2 | 0.785 | 0.861 |
| RBF support vector machine | 78.6% | 1.8 | 0.788 | 0.859 |
| Logistic regression | 78.5% | 2.8 | 0.783 | 0.859 |
| Histogram gradient boosting | 77.4% | 2.3 | 0.776 | 0.855 |
| Random forest | 76.9% | 2.1 | 0.770 | 0.859 |

¹ Standard deviation of accuracy in percentage points across the five outer folds. F1 and ROC-AUC are also fold means. The saved LSTM was subsequently fit on all 1,600 development patients.

[Experiment report](data/reports/phase4_nested_cv/experiment_report.md) · [Comparison CSV](data/reports/phase4_nested_cv/model_comparison.csv) · [Fold results](data/reports/phase4_nested_cv/fold_level_results.csv) · [Full JSON](data/reports/phase4_nested_cv/nested_cv_report.json)

<details>
<summary><strong>Explore precision–recall, calibration and training curves</strong></summary>

| Precision–recall | Calibration |
| :---: | :---: |
| [![Precision–recall curves on synthetic data](data/reports/phase4_nested_cv/precision_recall_curves.png)](data/reports/phase4_nested_cv/precision_recall_curves.png) | [![Calibration curves on synthetic data](data/reports/phase4_nested_cv/calibration_curves.png)](data/reports/phase4_nested_cv/calibration_curves.png) |

**LSTM fold means** · Sensitivity 78.4% · Specificity 79.9% · Precision 79.6% · PR-AUC 0.867 · Brier score 0.152

Training histories for [Simple RNN](data/reports/phase4_nested_cv/training_history_simple_rnn.png), [LSTM](data/reports/phase4_nested_cv/training_history_lstm.png) and [Hybrid RNN + LSTM](data/reports/phase4_nested_cv/training_history_hybrid_rnn_lstm.png).

[Full-size ROC curves](data/reports/phase4_nested_cv/roc_curves.png) · [All confusion matrices](data/reports/phase4_nested_cv/confusion_matrices.png)

</details>

## Quick start

| Choose your path | Requirements | What you get |
| --- | --- | --- |
| [Local inference](#run-the-api) | Python 3.12 | Interactive API docs and the saved LSTM. No account, database or training run required. |
| [Signed-in workspace](#run-the-workspace) | API, Node.js 24.22.2, Neon PostgreSQL and Neon Auth | React interface, patient records, saved predictions and model administration. |

### Run the API

Clone the repository and run these commands in PowerShell. The [API lock file](requirements-api.lock) includes TensorFlow and the inference dependencies.

```powershell
git clone https://github.com/yashrajagawane/NeuroPredict-MS.git
cd NeuroPredict-MS
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-api.lock
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

On macOS or Linux, create the environment with `python3.12 -m venv .venv` and activate it with `source .venv/bin/activate`. Run the same install and Uvicorn commands.

Open [API docs](http://127.0.0.1:8000/docs) and [service checks](http://127.0.0.1:8000/api/v1/health/ready). Look for `"model": "connected"`. The public readiness endpoint always returns `"status": "not_ready"` because it cannot verify a signed-in session or active registry entry. This does not block local inference.

### Try a prediction

In the API docs, expand **POST `/api/v1/predictions/ms-classification`**, select **Try it out**, paste the example below and click **Execute**. This endpoint does not save the record.

<details>
<summary><strong>Show the two-visit JSON request used in the preview</strong></summary>

```json
{
  "age_at_baseline_years": 37,
  "sex": "Female",
  "visits": [
    {
      "visit_number": 1,
      "visit_date": "2021-01-01",
      "days_from_baseline": 0,
      "fatigue": "Unknown",
      "sensory_symptom": "No",
      "mri_lesion_count": 3,
      "ocb_status": "Not_tested",
      "edss": 1
    },
    {
      "visit_number": 2,
      "visit_date": "2021-07-01",
      "days_from_baseline": 181,
      "fatigue": "Yes",
      "sensory_symptom": "No",
      "mri_lesion_count": 4,
      "new_mri_lesions": 1,
      "periventricular_lesion": "Yes",
      "ocb_status": "Positive",
      "edss": 1.5
    }
  ]
}
```

Source · [API test fixture](backend/tests/test_prediction.py) · [Request and response schemas](backend/app/predictions.py)

</details>

A successful request returns HTTP **200** with `predicted_class`, `probabilities.Non_MS`, `probabilities.MS`, `model_version` and `intended_use`. The included LSTM returned **78.3% Non-MS** and **21.7% MS** for this example.

### Run the workspace

1. Follow the [Neon setup guide](docs/neon-database-setup.md) for the managed identity schema, restricted application role, migrations and grants. The [operator runbook](docs/SKYDIVE_NEON_EXECUTION_GUIDE.md) describes the original development environment. Use only infrastructure you administer.
2. Configure the ignored files below for your own branch. Preserve existing settings. Set the trusted frontend origin to `http://localhost:5174`.
3. Stop the API from the quick start and restart it with the backend environment loaded.

| Local file | Configuration |
| --- | --- |
| [`.env.local` template](backend/.env.example) at the repository root | Pooled `DATABASE_URL` for `neuropredict_ms_app`, direct `DATABASE_URL_DIRECT` for migrations, Auth issuer, audience, JWKS URL, CORS and administrator UUIDs. |
| [`frontend/.env.local` template](frontend/.env.example) | Public `VITE_NEON_AUTH_URL` and `VITE_API_BASE_URL=/api/v1`. Vite forwards API requests to port 8000. |

**Terminal 1** · Repository root, with the Python environment active

```powershell
. ./scripts/load-local-env.ps1
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2** · Repository root

```powershell
cd frontend
npm ci
npm run dev -- --host localhost --port 5174 --strictPort
```

Open [the workspace](http://localhost:5174), sign in and check **Overview**. For a new registry, an authorized administrator must choose **Model registry → Register and activate** before a patient prediction can be saved. The active version and checksums must match the loaded bundle.

> [!TIP]
> If the API works but saved predictions fail, check the signed-in workspace status and the active model first. See [connection troubleshooting](docs/neon-connection-troubleshooting.md) and the [verification checklist](docs/neon-final-verification-checklist.md).

## Architecture

```mermaid
flowchart LR
    UI["React + TypeScript"] <-->|Session| Auth["Neon Auth"]
    UI -->|Bearer token| API["FastAPI"]
    Demo["Stateless API request"] -->|Two to five visits| API
    API -->|Validated inputs| Model["Fitted preprocessing + LSTM"]
    Model -->|Class probabilities| API
    API <-->|Authenticated records| DB[("Neon PostgreSQL")]
```

**How the sequence becomes a prediction**

1. **Order the visits.** The API validates consecutive visit numbers and chronological dates. The model uses elapsed time and observations. Identifiers, raw dates and the label stay out of the feature vector.
2. **Prepare the inputs.** The saved preprocessor produces 33 encoded features per visit and three static features per patient. A mask marks the real visits in a five-step sequence. `Unknown` and `Not_tested` remain distinct.
3. **Classify the history.** A 32-unit LSTM processes the sequence. Its output joins the static features before a 16-unit dense layer and sigmoid output. The API returns both class probabilities.
4. **Preserve the evidence.** For a saved prediction, FastAPI verifies ownership and the active model, then stores the exact input, output, version, checksums and timestamp. Model files stay outside PostgreSQL.

[Preprocessing](ml/preprocessing.py) · [Model definitions](ml/models.py) · [Inference runtime](ml/runtime.py) · [Bundle metadata](artifacts/lstm_demo/metadata.json) · [Prediction persistence](backend/app/routers/prediction_history.py)

<details>
<summary><strong>API routes and access boundaries</strong></summary>

All paths below are relative to `/api/v1`.

| Access | Routes | Purpose |
| --- | --- | --- |
| Public | `GET /health/live`, `GET /health/ready` | Process and integration checks |
| Public | `POST /predictions/ms-classification` | Stateless inference |
| Signed in | `GET /me`, `GET /health/workspace` | Identity, workspace access and active model checks |
| Record owner | `/patients`, `/patients/{id}/visits` | Patient and visit management |
| Record owner | `POST /patients/{id}/predictions`, `GET /predictions` | Save a result and read history |
| Signed in | `GET /models` | Model metadata |
| Administrator | `POST /models/register-current`, `PATCH /models/{version}/activate`, `PATCH /models/{version}/deactivate` | Registry changes |

FastAPI verifies the signed token and derives the user UUID and administrator status on the server. PostgreSQL row-level security uses transaction-local identity. Keep credentials and tokens out of Git and all `VITE_` variables. Use the restricted role for application requests.

[Token verification](backend/app/auth.py) · [Database sessions](backend/app/db.py) · [Schema and policies](migrations/versions/20261231_0001_application_schema.py)

</details>

## Development

The [GitHub Actions workflow](.github/workflows/ci.yml) runs Python and frontend checks on pushes and pull requests to `main`. Use the same lock files locally.

<details>
<summary><strong>Run the Python and frontend checks</strong></summary>

From the repository root, with the API dependencies installed and the virtual environment active, install the remaining locks in order.

```powershell
python -m pip install -r requirements-ml.lock
python -m pip install -r requirements-dev.lock
python -m pip check
python -m unittest discover -s data/tests -v
python -m pytest data/tests backend/tests ml/tests
python -m ruff check backend data/scripts data/tests ml migrations
python -m ruff format --check backend data/scripts data/tests ml migrations
```

The [PostgreSQL isolation test](backend/tests/test_postgres_rls.py) requires `NEUROPREDICT_TEST_DATABASE_URL` pointing to a disposable local test database. CI supplies PostgreSQL. Never point the test at a shared Neon database.

```powershell
cd frontend
npm ci
npm run typecheck
npm run lint
npm test
npm run build
npm audit
```

</details>

<details>
<summary><strong>What can I reproduce from a clean checkout?</strong></summary>

The [saved model bundle](artifacts/lstm_demo/) includes the Keras model, fitted preprocessor and metadata. The runtime checks file hashes, feature order and input dimensions. The [synthetic workbook](data/patient_visits.xlsx), [validation summary](data/reports/synthetic_dataset_validation.md), [fold summary](data/audit/nested_patient_cv_plan.json) and [evaluation outputs](data/reports/phase4_nested_cv/) are also included.

Running inference and reviewing the reported results requires no private split data. Repeating the exact [nested experiment](ml/run_experiment.py) requires the original local exclusion manifest, `data/audit/evaluated_400_patient_holdout.json`. Git excludes the patient membership list. A new random split would be a different experiment.

</details>

### Documentation map

| Topic | Start here |
| --- | --- |
| Application | [Frontend](frontend/README.md) · [Backend](backend/README.md) · [Architecture](docs/application_architecture.md) |
| Machine learning | [Data guide](data/README.md) · [Implementation status](ML_IMPLEMENTATION_STATUS.md) · [Final model report](data/reports/final_model_and_backend_integration.md) |
| Engineering | [Development environment](DEVELOPMENT.md) · [Neon configuration](docs/neon-database-setup.md) · [Database scripts](docs/sql/) |
| Historical research | [Original CIS-to-MS proposal](PROJECT_MASTER_PLAN.md) · [Cohort readiness review](data/reports/final_dataset_readiness_review.md) |

The earlier proposal studied future conversion from clinically isolated syndrome to MS. The current demonstration uses synthetic records only. The historical clinical cohorts did not contribute to training.

---

Code is available under the [MIT License](LICENSE). Third-party datasets and publications retain their own terms.

<p align="right"><a href="#top">Back to top ↑</a></p>
