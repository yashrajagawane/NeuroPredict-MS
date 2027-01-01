<a id="readme-top"> </a>

<div align="center">

# NeuroPredict-MS

### A longitudinal MS vs Non-MS technical demonstration

**Deep Learning Approach for Prediction of Multiple Sclerosis Using Hybrid RNN & LSTM**

[![Project checks](https://github.com/yashrajagawane/NeuroPredict-MS/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/yashrajagawane/NeuroPredict-MS/actions/workflows/ci.yml)

**Synthetic data demonstration · No clinical decisions · Not clinical validation**

</div>

> [!IMPORTANT]
> **This project is not a diagnostic or treatment system.** The currently approved ML demonstration uses an existing synthetic longitudinal dataset and `MS_Class` to classify MS vs Non-MS. Its label-generation mechanism is unknown and its performance cannot establish clinical validity. Do not use it to diagnose, triage, or guide treatment.

> [!NOTE]
> The project owner has superseded the earlier future CIS-to-MS objective for the active ML demonstration. The existing clinical-cohort documents remain historical context unless explicitly revised. A provisional LSTM was trained on the 1,600 development patients and is available through a research-only API endpoint. The 400-patient prior holdout was excluded. There is no independent final test evaluation; the synthetic experiment is not clinical validation.

## Explore

[At a glance](#implementation-at-a-glance) · [Objective](#research-objective) · [Readiness](#research-readiness) · [Latest changes](#latest-implementation-updates) · [Application](#application-modules) · [Architecture](#target-architecture) · [Approved stack](#approved-technology-stack) · [Data safeguards](#data-and-model-safeguards) · [Quick start](#quick-start) · [Troubleshooting](#troubleshooting) · [Checks](#quality-checks) · [Engineering review](#code-review-and-guarded-data-utilities) · [Accessibility](#accessibility-and-open-reviews) · [FAQ](#frequently-asked-questions) · [Project guide](#project-guide) · [Privacy](#privacy-and-license)

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Implementation at a glance

| Area | Current state |
|---|---|
| Research goal | MS vs Non-MS classification using all recorded visits per synthetic patient |
| Dataset | `data/patient_visits.xlsx`; 8,365 visits from 2,000 synthetic patients; validation passed |
| Acquired interim cohorts | Mexican: 273 source rows / 272 unique source IDs; Lithuanian: 138 unique patients; kept separate |
| Model | Provisional LSTM; seven-model nested-CV comparison retained; no independent final test |
| Application | React + FastAPI; Neon Managed Better Auth and PostgreSQL integration is locally implemented and awaits authorized branch configuration/migration |
| Clinical workflows | Authenticated owner-scoped synthetic patient and visit CRUD, saved LSTM predictions, immutable history, and model registry routes are implemented locally |
| Project progress | ML phases 1–6 remain complete; Neon integration code is in local development and is not remotely enabled or migrated |

The synthetic workbook is a technical demonstration dataset. See the [dataset validation report](data/reports/synthetic_dataset_validation.md) for schema, class balance, fingerprint, and limitations.
See the [Phase 5 model and backend report](data/reports/final_model_and_backend_integration.md) for the provisional LSTM bundle and demonstration API.
See the [Phase 6 report](data/reports/phase6_frontend_integration.md) for frontend integration, test results, and verification limits.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Research objective

The active ML objective is classifying **MS vs Non-MS** with `MS_Class`, using all chronologically recorded visits for each patient. This is a synthetic technical demonstration, not future conversion prediction and not clinical validation.

The application accepts baseline details and two to five recorded longitudinal visits and classifies the recorded patient status. It is a synthetic-data technical demonstration, not a future conversion estimate, verified clinical risk estimate, diagnosis, or treatment recommendation.

The provisional application model is a saved LSTM. The nested-CV comparison of seven model families remains in the Phase 4 report. LSTM is selected for demonstration, without a claim of statistical superiority; selection from outer-fold results carries optimism. The complete synthetic model has no independent test evaluation and is not clinically validated.

### Superseded clinical conversion design

The following CIS-to-MS horizon and adjudication questions belong to the earlier proposed clinical research task. They do not define the currently implemented synthetic MS vs Non-MS classification demo.

| Decision | Current state |
|---|---|
| Index date | Not selected |
| Prediction horizon | Not selected |
| Baseline CIS confirmation and criteria | Requires approved source evidence and review |
| Conversion event and date | Not verified in the interim extracts |
| Adequate non-conversion follow-up | Not available per patient |

Any future prediction example must use only information available at its index date and must predict a defined future interval. A final diagnosis or post-index observation cannot be used to construct the input.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Research readiness

| Workstream | Verified status |
|---|---|
| Research cohort | No approved eligible longitudinal cohort |
| Fixed-horizon labels | None verified |
| Approved model inputs | None approved |
| Repeated dated observations | None available in the acquired downloads |
| Model | Internal synthetic nested-CV results only; no clinical validation |
| Application | Research-only shell plus an integrated synthetic-demo prediction route |
| Training decision | Synthetic demonstration model trained; no clinical model training or validation |

The Mexican cohort has 273 source rows and 272 unique source identifiers; one duplicate source identifier is retained and group codes remain unmapped. The Lithuanian cohort has 138 unique patient records; its final MS grouping has no patient-level conversion dates or adequate-follow-up information. The cohorts remain separate and support descriptive interim work only.

The aspirational target of 2,000 patients does not authorize duplication, fabrication, or artificial class balancing. See the [dataset readiness review](data/reports/final_dataset_readiness_review.md) for historical clinical-source evidence. Current implementation status is in [ML_IMPLEMENTATION_STATUS.md](ML_IMPLEMENTATION_STATUS.md); [PROJECT_MASTER_PLAN.md](PROJECT_MASTER_PLAN.md) is the archived clinical/enterprise roadmap.

Any future supervised research on real clinical data would require approved patient linkage, chronology, outcome adjudication, follow-up, permission, and leakage checks. That future-work gate does not describe or block the current synthetic demonstration. A patient-count target alone is not evidence of adequate power, representativeness, or generalization.

### Source handling

The Mexican and Lithuanian extracts retain different target meanings and are not harmonized into a combined training set. Preserve original files unchanged, retain source-to-processed mappings, document exclusions and transformations, and verify usage terms before any academic reuse.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Latest implementation updates

The active application supports a stateless demonstration prediction and authenticated persistent synthetic-record workflows. It does not use acquired interim cohorts as training data:

| Area | Update |
|---|---|
| Longitudinal utilities | Sequence checks ignore post-index visits before checking required pre-index feature completeness. No clinical sequences were generated. |
| Navigation accessibility | Added a focusable skip-link destination, a visible mobile drawer close control, and focus restoration after drawer dismissal. |
| Route coverage | Tests exercise workspace navigation, the active prediction dashboard, validation, result/error states, and unknown-route handling. |
| Dependency maintenance | Patched frontend dependency issues; pinned Vite and TypeScript ESLint updates plus a minimatch override now produce a clean npm audit. |
| Project tracking | Current demo status is recorded in `ML_IMPLEMENTATION_STATUS.md`; the historical clinical/enterprise roadmap is labeled as superseded. |

The original Phase 6 application added a transient prediction workflow. Subsequent local Neon integration now includes authenticated persistent synthetic records; remote Neon configuration and migration remain pending. See [quality checks](#quality-checks) for verification and known limitations.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Application modules

The React application includes synthetic patient and visit workflows, authenticated saved predictions, prediction history, model metadata, and the preserved stateless LSTM demo. Persistent workflows require approved Neon configuration and migration.

| Module | Current state |
|---|---|
| User authentication | Neon Managed Better Auth integration implemented; remote enablement, verification-mail settings, and trusted domains are pending |
| Patient registration and management | Owner-scoped CRUD implemented; database migration and role grants are pending |
| Patient visit history | Chronological owner-scoped CRUD implemented; database migration and role grants are pending |
| Clinical data management | Synthetic-only visit editor uses the saved model's existing schema |
| Research prediction | Authenticated patient prediction persists result/snapshot; stateless public compatibility route remains |
| Prediction history and results | Authenticated owner-scoped list includes immutable input snapshot and checksums |
| Model registry | Authenticated metadata; admin-allowlisted register/activate controls |

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Target architecture

The active demonstration request path is:

```mermaid
flowchart LR
    UI[React + TypeScript + Neon Auth SDK] -->|Bearer JWT| API[FastAPI + JWT verification]
    API --> RT[Saved LSTM + fitted preprocessing]
    API --> DB[(Neon PostgreSQL, owner scope + RLS)]
    RT --> UI
```

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

The separate offline research pipeline is:

```mermaid
flowchart LR
    D[Synthetic demonstration workbook] --> V[Validation]
    V --> S[Patient-level nested CV]
    S --> M[4 traditional and 3 recurrent models]
    M --> E[Comparison and internal evaluation]
    E --> L[Provisional LSTM + fitted preprocessing]
    L --> I[FastAPI demonstration inference]
```

The synthetic demonstration uses the saved provisional LSTM described in Phase 4 and Phase 5. The existing stateless prediction endpoint remains public for compatibility. Persistent patient workflows require verified Neon Auth and a migrated application schema; no remote Neon changes have been made by this implementation.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Approved technology stack

| Layer | Approved technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, React Router, TanStack Query, React Hook Form, Zod, Recharts, Lucide React |
| Backend | Python 3.12, FastAPI, SQLAlchemy ORM, Alembic, Pydantic |
| Database and identity | Neon PostgreSQL, Neon Managed Better Auth, SQLAlchemy, Alembic, PostgreSQL Row Level Security (RLS) |
| Data and ML | Pandas, NumPy, scikit-learn, TensorFlow/Keras, Matplotlib, Seaborn |
| Engineering | pytest, Git/GitHub, VS Code, Jupyter Notebook |

React, TypeScript, Vite, Tailwind, React Router, TanStack Query, Lucide, Neon Auth SDK, FastAPI, SQLAlchemy, Alembic, Pydantic, PostgreSQL RLS policies, Pandas, NumPy, scikit-learn, TensorFlow/Keras, pytest, Ruff, and pinned frontend tooling are implemented. React Hook Form, Zod, Recharts, and Seaborn are not required by the current application. Supabase was an obsolete historical proposal and is not used.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Data and model safeguards

A future eligible cohort must provide genuine patient-linked repeated observations, reliable timestamps, confirmed baseline CIS, verified future outcomes, adequate follow-up, and permitted research use. The index date and horizon must be justified from the actual cohort and reviewed appropriately.

### Intended longitudinal structure

| Table | Grain | Purpose |
|---|---|---|
| Patients | One row per patient | Verified static characteristics, when supported by the approved source |
| Visits | One row per genuine visit | Dated observations linked to the patient and kept in chronological order |
| Outcomes | One row per patient/index/horizon | Adjudicated future outcome, follow-up, criteria, and certainty |

The exact columns depend on the approved data dictionary. Templates do not represent patient records and must never be populated with fictional values.

### Reusable utilities versus current data readiness

The repository contains reusable validation, patient-level splitting, and sequence-preparation utilities for a future cohort that meets the documented contracts. They are guarded: valid linked patient, visit, and outcome tables, a verified binary target, a defined index/horizon, and usable pre-index observations are required. The current Mexican and Lithuanian interim extracts do not meet those conditions, so the utilities have not produced clinical splits or model inputs.

The utilities do not perform learned imputation, scaling, feature selection, or outcome guessing. Any such transformations must be designed for the approved cohort and fitted only on training patients after the cohort and evaluation protocol have passed review.

### Future training readiness checklist

Every gate below is a requirement for a future approved research cohort, not a claim that the current data have passed it.

1. Confirm documented source provenance, permission scope, and secure storage before processing a cohort.
2. Verify one-to-one patient identifiers and genuine dated repeated visits; resolve duplicate and chronology issues explicitly.
3. Confirm baseline CIS status, diagnostic criteria, and the agreed prediction index date using source evidence.
4. Define the prediction horizon and adjudicate conversion and adequate follow-up; retain censored or uncertain outcomes separately.
5. Include only measurements available at or before the prediction index; exclude direct outcome and post-index information.
6. Split by patient so every record from a patient remains in one partition; preserve a final test partition for evaluation.
7. Fit imputation, scaling, encoding, and feature selection on training patients only, then apply the fitted transformations elsewhere.
8. Compare the proposed hybrid network with appropriate simpler baselines and report class prevalence and cohort limitations.
9. Report clinically relevant metrics, uncertainty, calibration where appropriate, and limitations; do not rely on accuracy alone.
10. Version the validated model together with preprocessing, feature schema, evaluation evidence, and its research-use limitations.

- Keep patients, visits, and outcomes linked in normalized tables; preserve true dates and observation order.
- Keep all records from a patient within one evaluation partition.
- Exclude identifiers, conversion dates, final diagnosis, post-index measurements, and future follow-up from predictors.
- Keep unknown or insufficiently followed outcomes separate; never infer non-conversion.
- Preserve provenance and raw sources; never invent or duplicate patients, visits, labels, or measurements.
- Report missingness, duplicates, identifier integrity, chronology, ranges, label certainty, follow-up, and leakage risks; do not silently discard records or outliers.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

Raw and patient-level processed files are excluded from Git. Use approved local storage and never upload restricted records to unapproved services.

## Quick start

### Requirements

- Python **3.12**
- Node.js **24.22.2** and its bundled npm
- Git

See [DEVELOPMENT.md](DEVELOPMENT.md) for environment and secret-handling details.

### 1. Start the API

From the repository root, install the three pinned dependency sets in order. They share a few transitive packages with different exact pins, so install them as separate commands:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-api.lock
python -m pip install -r requirements-ml.lock
python -m pip install -r requirements-dev.lock
python -m uvicorn backend.app.main:app --reload
```

On macOS/Linux, use Python 3.12 and activate `.venv/bin/activate`.

### 2. Start the frontend

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Vite proxies `/api/v1` to `http://127.0.0.1:8000` by default. Set backend-only `NEUROPREDICT_MS_MODEL_DIR` only when the bundle is elsewhere. For a different-origin frontend, set `VITE_API_BASE_URL` at frontend build time and `NEUROPREDICT_MS_CORS_ORIGINS` in the API environment. The health card separately reports prediction-demo readiness and full-application readiness. The legacy stateless inference route needs no database; authenticated persistent workflows need Neon Auth and the application schema. Remote Neon setup remains approval-gated and has not been performed.

### API health routes

- `GET /api/v1/health/live` — process liveness.
- `GET /api/v1/health/ready` — readiness and explicit integration states.
- `POST /api/v1/predictions/ms-classification` — synthetic-data demonstration inference for two to five chronological visits.

Authenticated routes include `/api/v1/me`, `/api/v1/patients`, patient visit routes under `/api/v1/patients/{id}/visits`, patient prediction routes under `/api/v1/patients/{id}/predictions`, `/api/v1/predictions`, and `/api/v1/models`. The older stateless `POST /api/v1/predictions/ms-classification` remains available without authentication.

### What can be exercised today

| Capability | Available behavior |
|---|---|
| Frontend | Authenticated patient/visit/history workflow is implemented; it requires the approved Neon branch/Auth setup before login. |
| API | Check health and run the public stateless synthetic LSTM endpoint without a database |
| Automated checks | Run the local Python and frontend suites |
| Data utilities | Audit or validate only when required permitted source files are available locally |
| Model training | Demonstration training complete on the synthetic dataset; no independent final test |

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Troubleshooting

| Symptom | Check |
|---|---|
| Frontend reports API unavailable | Start the FastAPI process on port 8000; Vite proxies `/api/v1` there. |
| Readiness shows database or authentication unavailable | Expected until authorized Neon Managed Auth setup and database migrations are completed. The stateless model route can still work when the model is loaded. |
| Frontend dependency command fails | Confirm Node.js 24.22.2 is active, then run `npm ci` from the frontend directory. |
| Local source audit cannot find a workbook | Confirm the permitted original source file is present in the expected Git-ignored local data path. Do not download restricted files automatically. |

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Quality checks

Run from the repository root:

```powershell
python -m unittest discover -s data/tests -v
python -m pytest data/tests backend/tests ml/tests
python -m ruff check backend data/scripts data/tests ml migrations
python -m ruff format --check backend data/scripts data/tests ml migrations
```

Run from `frontend/`:

```powershell
npm run typecheck
npm run lint
npm test
npm run build
npm audit
```

### Latest recorded local verification

| Check | Result | Environment note |
|---|---|---|
| Python pytest | 59 passed, 6 skipped | Clean temporary Python 3.12.10 environment with all three pinned lock files. Skips need local-only interim workbooks. |
| Data `unittest` | 28 tests; 6 skipped | Clean temporary Python 3.12.10 environment. |
| Ruff lint and format | Passed; 32 files already formatted | Checked `backend`, `data/scripts`, `data/tests`, and `ml` in the clean environment. |
| Frontend typecheck, ESLint, contrast, Vitest | Passed; Vitest 43/43 | Node 24.22.2, matching the declared range. |
| Frontend production build | Passed | Node 24.22.2. |
| npm audit | Not verified in this audit | The local registry request stalled; do not treat a previous audit as current. |

These are local checks, not a hosted GitHub Actions result. Passing software tests does not establish clinical validity, dataset suitability, model performance, or production readiness.

GitHub Actions runs the locked Python and frontend checks on pushes and pull requests to `main`. Passing software checks does not demonstrate clinical validity, model performance, dataset suitability, or production readiness.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Code review and guarded data utilities

The data and application code has been reviewed for edge cases without changing or adding any source patient records. The current safeguards include:

- Longitudinal contract checks reject missing required fields in any row, blank or invalid dates, unrepresentable horizons, contradictory conversion dates, inadequate Class 0 follow-up, and cohorts without both validated outcome classes.
- Prediction horizons are evaluated as calendar months. Class 0 and Class 1 require follow-up and conversion evidence to agree with the declared index and horizon; unknown or censored outcomes remain distinct.
- Model-data operations bind to the exact patient, visit, and outcome records that passed assessment. Patient splits are deterministic and class-stratified when each outcome class has at least three eligible patients; too-small classes are refused instead of silently producing empty partitions.
- Sequence generation includes only validated binary outcomes, orders observations by date, excludes post-index visits before checking feature completeness, and refuses identifier, outcome, timestamp, absent, or blank pre-index feature columns. Missing-value imputation and scaling are not performed by this utility.
- Split manifests cannot overwrite input tables, are restricted to `data/secure/` when written inside the repository, require explicit overwrite intent, and are published atomically.
- The frontend rejects inconsistent API readiness responses and API URLs that are empty, external, malformed, credential-bearing, or traverse outside the configured API prefix.

These are software safeguards, not proof that a clinical cohort is suitable. The acquired public cohorts still do not qualify for the superseded future CIS-to-MS task. No clinical split or clinical sequence has been created, and training on those real-world cohorts remains **NO-GO**. The separate synthetic `MS_Class` demonstration pipeline and its patient-level folds are implemented and reported above.

Unit tests use explicitly synthetic in-memory fixtures; they do not represent patient data or research results.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Accessibility and open reviews

The application has keyboard-operable navigation, a visible in-drawer close action, a focusable skip-link destination, route-change heading focus, visible focus styling, contrast checks, and reduced-motion behavior. Automated browser viewport testing and saved screenshots remain outstanding.

| Review area | Evidence or status |
|---|---|
| Keyboard navigation | Automated tests cover drawer close and dismissal behavior, focus restoration, and route navigation. |
| Routes and navigation | Tests cover all six application modules, active-page semantics, and the unknown-route fallback. |
| Contrast and motion | The project contrast checker and reduced-motion styling are implemented and locally checked. |
| Browser zoom | Native browser zoom testing remains pending; viewport-width checks are not a substitute. |
| Screen reader | Review with an actual screen reader remains pending. |
| Clinical-user review | Representative clinician feedback remains pending until reviewers participate. |
| Certification | No accessibility certification or complete conformance claim is made. |

Clinical cohort access, ethics and governance, endpoint adjudication, index/horizon selection, authentication policy, and live patient workflows remain gated by the decisions in the master plan. Do not bypass these gates with synthetic clinical data or misleading success states.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Frequently asked questions

**Can I run a prediction now?** The backend exposes a synthetic-data demonstration endpoint. Its output is not a diagnosis, clinical validation, or real-world performance estimate.

**Can I use the interim cohorts for longitudinal training?** No. Their available files do not contain the required dated patient-linked visits and verified fixed-horizon outcomes.

**Does a healthy API status mean the system is ready for clinical use?** No. The current health routes report only process and integration status; they do not expose patient workflows or establish clinical readiness.

**Where is the current implementation status?** In [ML_IMPLEMENTATION_STATUS.md](ML_IMPLEMENTATION_STATUS.md). [PROJECT_MASTER_PLAN.md](PROJECT_MASTER_PLAN.md) preserves the superseded clinical/enterprise roadmap.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Project guide

| Start here | Use it for |
|---|---|
| [ML_IMPLEMENTATION_STATUS.md](ML_IMPLEMENTATION_STATUS.md) | Current synthetic demo phase status |
| [PROJECT_MASTER_PLAN.md](PROJECT_MASTER_PLAN.md) | Historical clinical/enterprise roadmap, explicitly superseded |
| [Handoff pack](MS_Prediction_Project_Handoff/README.md) | Requirements, architecture, workflows, safety, and acceptance criteria |
| [Dataset readiness review](data/reports/final_dataset_readiness_review.md) | Source suitability and the current NO-GO decision |
| [Data documentation](data/README.md) | Dataset structure, validation tools, provenance, and guarded pipeline |
| [Development guide](DEVELOPMENT.md) | Supported runtimes, setup, secrets, and local checks |
| [Frontend guide](frontend/README.md) | Frontend-specific setup and scope |
| [Backend guide](backend/README.md) | Health API and backend setup |
| [Dependency reassessment](PROJECT_DEPENDENCY_REASSESSMENT.md) | Work that can proceed independently of clinical data |

For the current source inventory and safe interim-extract commands, use the [data guide](data/README.md). Do not run source preparation against records unless the files are approved for the intended local processing.

<details>
<summary><strong>Repository structure</strong></summary>

```text
.
├── .github/workflows/ci.yml   Locked Python and frontend checks
├── backend/                   FastAPI health and synthetic-demo prediction API
│   ├── app/main.py            Health and model-runtime startup
│   ├── app/predictions.py     Validated MS vs Non-MS inference route
│   └── tests/                  Health and prediction tests
├── artifacts/lstm_demo/       Saved LSTM, fitted preprocessing, checksummed metadata
├── ml/                        Patient-level training, evaluation, and runtime code
├── data/
│   ├── audit/                 Public-source audit artifacts
│   ├── contract/              Proposed longitudinal schemas and access specifications
│   ├── reports/               Provenance, quality, readiness, and modeling reports
│   ├── scripts/               Source audit, validation, split, and guarded input utilities
│   ├── templates/             Empty patients, visits, and outcomes CSV templates
│   └── tests/                 Source audit and interim preparation tests
├── frontend/                  React + TypeScript + Vite application
│   ├── scripts/                Contrast validation
│   └── src/                    Routes, active prediction dashboard, UI, and tests
├── MS_Prediction_Project_Handoff/  Product, data, safety, architecture, and roadmap specs
├── output/                    Approved technology-stack assessment
├── PROJECT_DEPENDENCY_REASSESSMENT.md
├── PROJECT_MASTER_PLAN.md     Historical superseded roadmap
├── ML_IMPLEMENTATION_STATUS.md Current synthetic-demo status
├── DEVELOPMENT.md             Environment and development guidance
├── pyproject.toml              Python tooling configuration
└── requirements-*.lock        Locked Python dependencies
```

Raw and patient-level processed data paths are Git-ignored and are not part of the tracked repository tree. See `.gitignore` and the [data guide](data/README.md) before working with any locally approved source files.

</details>

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Privacy and license

Never commit patient-level data, credentials, database URLs, API keys, or access tokens. Neon database credentials remain backend-only; only the branch Auth URL is public to the browser. The browser does not connect directly to the database. All persistent routes require verified JWTs, backend ownership checks, and transaction-local RLS context. Readiness indicators describe service configuration, not clinical readiness.

Repository code is distributed under the [MIT License](LICENSE). That license does not grant rights to third-party datasets, publications, or clinical records; source-specific and institutional terms apply.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

---

**Research prediction only — not a medical diagnosis. Do not use this project to make treatment decisions.**
