<a id="readme-top"> </a>

<div align="center">

# NeuroPredict-MS

### A longitudinal CIS-to-MS research prototype

**Deep Learning Approach for Prediction of Multiple Sclerosis Using Hybrid RNN & LSTM**

[![Project checks](https://github.com/yashrajagawane/NeuroPredict-MS/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/yashrajagawane/NeuroPredict-MS/actions/workflows/ci.yml)

**Research only · No clinical decisions · No fabricated patient data**

</div>

> [!IMPORTANT]
> **This project is not a diagnostic or treatment system.** It has no validated model, no approved longitudinal training cohort, and no live patient-data workflow. Do not use it to diagnose, triage, or guide treatment.

## Explore

[At a glance](#implementation-at-a-glance) · [Objective](#research-objective) · [Readiness](#research-readiness) · [Latest changes](#latest-implementation-updates) · [Application](#application-modules) · [Architecture](#target-architecture) · [Approved stack](#approved-technology-stack) · [Data safeguards](#data-and-model-safeguards) · [Quick start](#quick-start) · [Troubleshooting](#troubleshooting) · [Checks](#quality-checks) · [Engineering review](#code-review-and-guarded-data-utilities) · [Accessibility](#accessibility-and-open-reviews) · [FAQ](#frequently-asked-questions) · [Project guide](#project-guide) · [Privacy](#privacy-and-license)

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Implementation at a glance

| Area | Current state |
|---|---|
| Research goal | Future CIS-to-MS conversion prediction from genuine longitudinal records |
| Eligible training cohort | None approved; longitudinal training remains **NO-GO** |
| Acquired interim cohorts | Mexican: 273 source rows / 272 unique source IDs; Lithuanian: 138 unique patients; kept separate |
| Model | SimpleRNN → LSTM → Dense is proposed; no model has been trained |
| Application | Six static research modules; only non-sensitive health/readiness API routes are active |
| Clinical workflows | Authentication, patient persistence, clinical submission, and prediction are unavailable |
| Project progress | See the [master phase tracker](PROJECT_MASTER_PLAN.md); phases remain in progress where acceptance criteria are unmet |

The cohort counts describe the audited public extracts, not eligible future-conversion patients. See [research readiness](#research-readiness) and the linked evidence reports for details.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Research objective

Study whether information available at a defined index time can help predict **future conversion from confirmed Clinically Isolated Syndrome (CIS) to Multiple Sclerosis (MS)** over a clinically justified horizon.

This is a future-outcome prediction problem. It is **not** cross-sectional classification of patients who already have MS versus healthy controls. The index date, horizon, cohort rules, diagnostic criteria, and outcome adjudication remain unresolved pending suitable longitudinal evidence and clinical review.

The proposed model is **SimpleRNN → LSTM → Dense output**. It is a research hypothesis, not an implemented or validated model. Model training is gated until the data and target are established.

### Prediction design gates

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
| Model | Not trained; no performance results |
| Application | Static research-only shell; clinical workflows unavailable |
| Training decision | **NO-GO** |

The Mexican cohort has 273 source rows and 272 unique source identifiers; one duplicate source identifier is retained and group codes remain unmapped. The Lithuanian cohort has 138 unique patient records; its final MS grouping has no patient-level conversion dates or adequate-follow-up information. The cohorts remain separate and support descriptive interim work only.

The aspirational target of 2,000 patients does not authorize duplication, fabrication, or artificial class balancing. See the [dataset readiness review](data/reports/final_dataset_readiness_review.md) and [phase tracker](PROJECT_MASTER_PLAN.md) for the evidence and current blockers.

Training can be reconsidered only after an approved cohort has passed patient-linkage, chronology, outcome-adjudication, follow-up, permission, and leakage checks. A patient-count target alone is not evidence of adequate power, representativeness, or generalization.

### Source handling

The Mexican and Lithuanian extracts retain different target meanings and are not harmonized into a combined training set. Preserve original files unchanged, retain source-to-processed mappings, document exclusions and transformations, and verify usage terms before any academic reuse.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Latest implementation updates

The latest verified work advances reusable software foundations without treating the interim cohorts as training data:

| Area | Update |
|---|---|
| Longitudinal utilities | Sequence checks ignore post-index visits before checking required pre-index feature completeness. No clinical sequences were generated. |
| Navigation accessibility | Added a focusable skip-link destination, a visible mobile drawer close control, and focus restoration after drawer dismissal. |
| Route coverage | Tests exercise the six static application modules, active navigation, and safe handling of unknown routes. |
| Dependency maintenance | Patched transitive frontend dependencies to `cross-spawn` 7.1.2 and `minimatch` 11.0.10; the clean-install audit reported zero vulnerabilities. |
| Project tracking | Updated the README and phase tracker with evidence and unresolved limitations; no phase was marked complete solely for these changes. |

These updates do not enable patient persistence, clinical data entry, authenticated workflows, model inference, or training. See [quality checks](#quality-checks) for the verification environment and its limitations.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Application modules

The doctor-facing application is a mandatory project deliverable. The current React application provides static layouts and explicit unavailable states; it is not connected to clinical records.

| Module | Current state |
|---|---|
| Doctor authentication and authorization | Not configured |
| Patient registration and management | Preview only; no persistence |
| Patient visit history | Empty state; no timelines loaded |
| Clinical data management | Disabled pending approved fields and workflow |
| Research prediction | Unavailable; no class or probability |
| Prediction history and results | Empty state; no records or results |

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Target architecture

The approved application design is:

```mermaid
flowchart LR
    UI[React + TypeScript] --> API[FastAPI]
    API --> ORM[SQLAlchemy ORM]
    ORM --> DB[(Supabase PostgreSQL + RLS)]
```

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

The separate offline research pipeline is:

```mermaid
flowchart LR
    D[Approved cohort] --> V[Validation and leakage review]
    V --> P[Preprocessing]
    P --> S[Patient-level split]
    S --> B[Baseline models]
    B --> H[SimpleRNN → LSTM, if justified]
    H --> E[Evaluation and versioned artifact]
    E --> I[Authorized FastAPI inference]
```

These diagrams describe the **target design**, not deployed services. The current API exposes only non-sensitive liveness and readiness endpoints. Supabase, authentication, patient persistence, clinical APIs, model training, and inference are not active.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Approved technology stack

| Layer | Approved technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, React Router, TanStack Query, React Hook Form, Zod, Recharts, Lucide React |
| Backend | Python 3.12, FastAPI, SQLAlchemy ORM, Alembic, Pydantic |
| Database and identity | Supabase PostgreSQL, Supabase Auth, PostgreSQL Row Level Security (RLS) |
| Data and ML | Pandas, NumPy, scikit-learn, TensorFlow/Keras, Matplotlib, Seaborn |
| Engineering | pytest, Git/GitHub, VS Code, Jupyter Notebook |

Only a subset is currently implemented. Do not introduce a different primary database or application framework without discussing it first.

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

From the repository root, create a Python environment and install the locked API and developer dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-api.lock -r requirements-dev.lock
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

Vite proxies `/api/v1` to `http://127.0.0.1:8000`. The health card reports process availability separately from unavailable database, authentication, and model integrations. No patient records are loaded.

### API health routes

- `GET /api/v1/health/live` — process liveness.
- `GET /api/v1/health/ready` — readiness and explicit integration states.

There are no patient, visit, clinical-data, authentication, or prediction endpoints.

### What can be exercised today

| Capability | Available behavior |
|---|---|
| Frontend | Browse six static modules and their empty or unavailable states |
| API | Check process liveness and service readiness |
| Automated checks | Run the local Python and frontend suites |
| Data utilities | Audit or validate only when required permitted source files are available locally |
| Model training | Not enabled; blocked by cohort and target readiness |

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Troubleshooting

| Symptom | Check |
|---|---|
| Frontend reports API unavailable | Start the FastAPI process on port 8000; Vite proxies `/api/v1` there. |
| Readiness shows database, authentication, or model unavailable | Expected in this scaffold; these integrations are not configured. |
| Frontend dependency command fails | Confirm Node.js 24.22.2 is active, then run `npm ci` from the frontend directory. |
| Local source audit cannot find a workbook | Confirm the permitted original source file is present in the expected Git-ignored local data path. Do not download restricted files automatically. |

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Quality checks

Run from the repository root:

```powershell
python -m unittest discover -s data/tests -v
python -m pytest
python -m ruff check backend data/scripts data/tests
python -m ruff format --check backend data/scripts data/tests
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
| Python pytest | 32/32 passed | Most recent repository rerun: CPython 3.13.5; project target is Python 3.12. |
| Data `unittest` | 28/28 passed | Most recent repository rerun: CPython 3.13.5. |
| Ruff lint and format | Commands are documented above; not rerun in the most recent shell | Ruff was unavailable there. Earlier verification was recorded in the master plan. |
| Frontend typecheck, ESLint, contrast, Vitest | Passed; Vitest 35/35 | Node 22.22.3 was used; package requires `>=24.22.2 <25`. |
| Frontend production build | Passed | Same Node runtime limitation applies. |
| npm audit | Passed; 0 vulnerabilities | Clean install resolved patched `cross-spawn` 7.1.2 and `minimatch` 11.0.10. |

These are local checks, not a new hosted CI result. Passing software tests does not establish clinical validity, dataset suitability, model performance, or production readiness.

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

These are software safeguards, not proof that any clinical cohort is suitable. The acquired public cohorts still do not qualify for the intended future CIS-to-MS task; no clinical split manifest or model sequence has been created, and training remains **NO-GO**.

Unit tests use explicitly synthetic in-memory fixtures; they do not represent patient data or research results.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Accessibility and open reviews

The static application has keyboard-operable navigation, a visible in-drawer close action, a focusable skip-link destination, route-change heading focus, visible focus styling, contrast checks, and reduced-motion behavior.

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

**Can I run a prediction now?** No. There is no trained or validated model, and the current interface displays an unavailable state.

**Can I use the interim cohorts for longitudinal training?** No. Their available files do not contain the required dated patient-linked visits and verified fixed-horizon outcomes.

**Does a healthy API status mean the system is ready for clinical use?** No. The current health routes report only process and integration status; they do not expose patient workflows or establish clinical readiness.

**Where is the authoritative project status?** In [PROJECT_MASTER_PLAN.md](PROJECT_MASTER_PLAN.md).

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Project guide

| Start here | Use it for |
|---|---|
| [PROJECT_MASTER_PLAN.md](PROJECT_MASTER_PLAN.md) | Authoritative phases, dependencies, blockers, and progress |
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
├── backend/                   FastAPI health-only scaffold
│   ├── app/main.py            Liveness and readiness routes
│   └── tests/                  Health and readiness contract tests
├── data/
│   ├── audit/                 Public-source audit artifacts
│   ├── contract/              Proposed longitudinal schemas and access specifications
│   ├── reports/               Provenance, quality, readiness, and modeling reports
│   ├── scripts/               Source audit, validation, split, and guarded input utilities
│   ├── templates/             Empty patients, visits, and outcomes CSV templates
│   └── tests/                 Source audit and interim preparation tests
├── frontend/                  React + TypeScript + Vite application
│   ├── scripts/                Contrast validation
│   └── src/                    Routes, static modules, UI, and frontend tests
├── MS_Prediction_Project_Handoff/  Product, data, safety, architecture, and roadmap specs
├── output/                    Approved technology-stack assessment
├── PROJECT_DEPENDENCY_REASSESSMENT.md
├── PROJECT_MASTER_PLAN.md     Authoritative phase tracker
├── DEVELOPMENT.md             Environment and development guidance
├── pyproject.toml              Python tooling configuration
└── requirements-*.lock        Locked Python dependencies
```

Raw and patient-level processed data paths are Git-ignored and are not part of the tracked repository tree. See `.gitignore` and the [data guide](data/README.md) before working with any locally approved source files.

</details>

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

## Privacy and license

Never commit patient-level data, credentials, database URLs, API keys, or access tokens. Supabase service-role credentials must remain backend-only and must never appear in frontend variables or browser code. The browser must not connect directly to confidential clinical storage; future patient access must be mediated by authorized backend routes and approved database policies. Readiness indicators describe service configuration, not clinical readiness.

Repository code is distributed under the [MIT License](LICENSE). That license does not grant rights to third-party datasets, publications, or clinical records; source-specific and institutional terms apply.

<p align="right"><a href="#readme-top">Back to top ↑</a></p>

---

**Research prediction only — not a medical diagnosis. Do not use this project to make treatment decisions.**
