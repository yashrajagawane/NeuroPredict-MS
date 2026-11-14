# NeuroPredict-MS

### Researching future CIS-to-MS conversion with longitudinal data

**Deep Learning Approach for Prediction of Multiple Sclerosis Using Hybrid RNN & LSTM**

[![Project checks](https://github.com/yashrajagawane/NeuroPredict-MS/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/yashrajagawane/NeuroPredict-MS/actions/workflows/ci.yml)

<p align="center">
  <strong>Longitudinal research · Patient-first data stewardship · Transparent readiness gates</strong>
</p>

NeuroPredict-MS is a final-year research and education project exploring whether genuine, patient-linked clinical histories can support future conversion prediction from Clinically Isolated Syndrome (CIS) to Multiple Sclerosis (MS).

> **Research prototype only.** This project is not a medical diagnostic or treatment system. No validated prediction model or patient-data workflow is currently available.

## Navigate this guide

[Research objective](#research-objective) · [Readiness](#current-research-status) · [Application](#doctor-facing-application-modules) · [Architecture](#system-architecture) · [Data safeguards](#dataset-integrity-and-modeling-gates) · [Repository](#repository-guide) · [Quick start](#prerequisites) · [Checks](#quality-checks) · [Roadmap](#roadmap-and-open-reviews)


## Research objective

The intended research question is whether information available at a defined index time can help estimate a patient's later conversion from confirmed CIS to MS over a clinically justified future period.

This is a future-outcome task. It is not cross-sectional classification of people who already have MS versus healthy controls. The index date, prediction horizon, eligibility rules, diagnostic criteria, and outcome adjudication require suitable longitudinal evidence and clinical review before model development.

The proposed neural architecture is **SimpleRNN → LSTM → Dense output layer**. Its suitability will be evaluated only after a valid cohort, labels, and temporal input structure are established.


## Current research status

| **Research status** | **Data status** | **Application status** |
|:---:|:---:|:---:|
| NO-GO for model training | No eligible longitudinal cohort | Static research prototype |

This status reflects the evidence recorded in the project reports. It is a deliberate scientific gate, not a model result.

**Training decision: NO-GO.** The acquired public cohorts are preserved as separate interim research datasets; they do not support the approved future-conversion prediction task.

| Cohort | Verified interim profile | Key limitation |
|---|---|---|
| Mexican CIS cohort | 273 source rows; 272 unique source identifiers, with one duplicate identifier retained | Group codes are not mapped to approved future-conversion labels; no genuine dated visit history is available in the acquired table. |
| Lithuanian CIS cohort | 138 unique patient records | The final MS grouping has no patient-level conversion dates or adequate-follow-up information to define a fixed-horizon outcome. |

Across the available downloads there are **zero approved model input features, zero valid fixed-horizon future-conversion labels, and zero genuine repeated visit records** for the intended task. The cohorts are not merged. The aspirational 2,000-patient target does not justify duplication or fabrication.

See the [dataset readiness review](data/reports/final_dataset_readiness_review.md) and [master plan](PROJECT_MASTER_PLAN.md) for evidence and current blockers.


## Research and medical safety

- The application and analyses are for research and education only; they must not be used to diagnose MS, recommend treatment, or make clinical decisions.
- No training, performance claim, or patient-specific prediction is supported by the current interim data.
- Uncertain or insufficiently followed outcomes must remain unknown; they are not automatically non-conversions.
- Patient records, clinical values, visit histories, conversion dates, labels, and prediction results must never be invented or duplicated.
- Clinical and model-dependent actions remain unavailable until their data, validation, authorization, and governance requirements are met.


## Doctor-facing application modules

The final application is expected to include six connected modules. The current React frontend provides static layouts and explicit unavailable states only.

1. **Doctor access** — authentication and authorization are not configured.
2. **Patient registration and management** — layout preview only; controls do not persist records.
3. **Patient visit history** — empty state; no patient timeline is loaded.
4. **Clinical data management** — disabled fields pending an approved data dictionary and authorized workflow.
5. **Research prediction** — unavailable; no model, class, or probability is connected.
6. **Prediction history and results** — empty state; no results or audit records exist.


## System architecture

```mermaid
flowchart TD
    subgraph App[Doctor-facing research application]
        UI[React + TypeScript]
        API[FastAPI]
        ORM[SQLAlchemy]
        DB[(Supabase PostgreSQL + RLS)]
        UI --> API --> ORM --> DB
    end
    subgraph ML[Separate offline research pipeline]
        DATA[Approved longitudinal cohort] --> VALIDATE[Validation and leakage review]
        VALIDATE --> SPLIT[Patient-level split]
        SPLIT --> BASELINE[Baseline models]
        BASELINE --> HYBRID[Hybrid SimpleRNN–LSTM, if justified]
        HYBRID --> EVAL[Evaluation and versioned artifact]
        EVAL --> API
    end
```

The diagram shows the **approved target design**. The database, authentication, patient APIs, model training, and inference are not currently connected or enabled.

### Application path

    React + TypeScript browser app
                ↓
           FastAPI API
                ↓
          SQLAlchemy ORM
                ↓
   Supabase PostgreSQL with RLS

This is the approved target architecture, not a description of a fully connected deployment. The present API exposes only non-sensitive liveness and readiness endpoints. Supabase, authentication, patient persistence, and clinical routes are not active.

### Separate research pipeline

    Approved cohort → data validation → preprocessing → patient-level evaluation split
                   → baseline models → hybrid model when justified → evaluation
                   → versioned artifact → authorized inference through FastAPI

Offline training remains separate from application inference. The current dataset does not pass the training gates.


## Approved technology stack

The application, data engineering, and research-model layers have separate responsibilities. Technologies below are approved choices; a listed technology is not necessarily installed or active yet.

| Area | Approved choices |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, React Router, TanStack Query, React Hook Form, Zod, Recharts, Lucide React |
| Backend | Python 3.12, FastAPI, SQLAlchemy ORM, Alembic, Pydantic |
| Database and identity | Supabase PostgreSQL, Supabase Auth, PostgreSQL Row Level Security (RLS) |
| Data and machine learning | Pandas, NumPy, scikit-learn, TensorFlow/Keras, Matplotlib, Seaborn |
| Development and tests | pytest, Git/GitHub, VS Code, Jupyter Notebook |

Only a subset is currently implemented. Do not introduce a different primary database, backend framework, or frontend framework without discussing the change first.


## Dataset integrity and modeling gates

The intended future cohort must contain genuine patient-linked repeated observations, reliable measurement dates, confirmed baseline CIS, verified future conversion outcomes, adequate follow-up, and permitted research use. The prediction index and horizon must be set from cohort evidence and clinical/statistical review.

The data pipeline is designed around separate patient, visit, and outcome tables. Visits must retain their real timing and chronology. Patient-level splits must keep every record from a patient within a single partition, and learned preprocessing must be fitted on training patients only.

Never use patient identifiers as model features, or leak conversion dates, final diagnosis, future follow-up, post-index measurements, or other outcome-revealing information into predictors. Raw and processed patient-level data are excluded from Git; keep them in approved local storage and preserve provenance.


## Repository guide

Start with the master plan for current phase status. Use the handoff pack for product and clinical requirements, and the data reports for source-specific evidence.

| Path | Purpose |
|---|---|
| **PROJECT_MASTER_PLAN.md** | Authoritative phase tracker, dependencies, evidence, and project status. |
| **MS_Prediction_Project_Handoff/** | Product, data, model, architecture, safety, and acceptance specifications. |
| **data/raw/** | Local-only original cohort source files; ignored by Git. |
| **data/processed/** | Local-only interim or future approved processed data; ignored by Git. |
| **data/scripts/** and **data/tests/** | Reusable audit, preparation, validation, and guarded modeling utilities with tests. |
| **data/reports/** | Provenance, cohort suitability, feature, quality, label, and readiness reports. |
| **backend/** | FastAPI health-only service scaffold and tests. |
| **frontend/** | React/TypeScript/Vite application shell, static screens, and frontend tests. |
| **DEVELOPMENT.md** | Runtime setup, package installation, secrets, and developer checks. |
| **PROJECT_DEPENDENCY_REASSESSMENT.md** | Independent work that can proceed while clinical-data dependencies are pending. |


## Prerequisites

### Supported runtimes

- Python **3.12** for backend and data tooling, as pinned by the repository.
- Node.js **24.22.2** and its bundled npm for the frontend, as recorded in the root version files.
- Git for version control.

Use isolated Python environments. The frontend lockfile should be installed with **npm ci**. Follow [DEVELOPMENT.md](DEVELOPMENT.md) for the complete setup and secret-handling guidance. Installing these tools does not make the clinical data eligible for model training.


## Run the API locally

### Terminal 1 — API health scaffold

From the repository root, create and activate a Python 3.12 virtual environment, then install the locked API and developer dependencies:

    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements-api.lock -r requirements-dev.lock

On macOS or Linux, use the Python 3.12 executable and activate the environment at .venv/bin/activate instead. Start the health-only API from the repository root:

    python -m uvicorn backend.app.main:app --reload

The current routes are /api/v1/health/live and /api/v1/health/ready. The readiness response explicitly reports database, authentication, and model integrations as unavailable. No patient or prediction routes exist.


## Run the frontend locally

### Terminal 2 — Static web application

In a separate terminal, use the pinned Node.js version, then run:

    cd frontend
    npm ci
    npm run dev

Vite serves the static application and proxies /api/v1 to the local FastAPI server at http://127.0.0.1:8000. The overview displays liveness/readiness only. No patient records or prediction outputs are loaded. See [frontend/README.md](frontend/README.md) for frontend-specific notes.


## Quality checks

### Python

Run the Python checks from the repository root:

    python -m unittest discover -s data/tests -v
    python -m pytest
    python -m ruff check backend data/scripts data/tests
    python -m ruff format --check backend data/scripts data/tests

### Frontend

Run the frontend checks from the frontend directory:

    npm run typecheck
    npm run lint
    npm test
    npm run build
    npm audit

GitHub Actions runs the locked Python and frontend checks on pushes and pull requests to main. Passing software checks does not establish clinical validity, dataset suitability, or production readiness.


## Roadmap and open reviews

### Ready for independent development

Static application work, accessible navigation, health-only API contracts, and test infrastructure can progress without clinical records. Each remains subject to its phase acceptance criteria.

### Waiting on external evidence and governance

Training, clinical feature approval, outcome definitions, patient workflows, database activation, authentication, and clinical usability acceptance require the specific source, institutional, and reviewer decisions documented in the master plan.

Development follows the [64-phase master plan](PROJECT_MASTER_PLAN.md). The current work advances static application screens, frontend accessibility, and non-sensitive API health integration while the longitudinal cohort remains pending.

Accessibility work includes responsive layouts, contrast checks, keyboard navigation, focus handling, and reduced-motion behavior. Native browser zoom testing, real screen-reader review, and representative clinical-user feedback remain outstanding. No accessibility certification is claimed.

The main research blocker is access to an approved longitudinal cohort with genuine dated visits and verified future outcomes. Index date, prediction horizon, endpoint adjudication, data governance, authentication policy, and live clinical persistence also require their documented reviews. Do not bypass these dependencies by simulating data or enabling unsupported workflows.


## Privacy, contribution, and license

Before changing the project, read [PROJECT_MASTER_PLAN.md](PROJECT_MASTER_PLAN.md) and the relevant handoff specifications. Preserve source provenance, separate incompatible cohorts, add focused tests for code changes, and update project documentation when implementation evidence changes.

Never commit patient-level data, credentials, API keys, database URLs, or access tokens. Keep Supabase service-role credentials on the backend only; never put secrets in frontend VITE_ variables or browser code. Do not upload confidential records to unapproved services.

The repository code is distributed under the [MIT License](LICENSE). That license does **not** grant rights to third-party datasets, publications, or clinical records; each source's own access and use terms apply.

---

**Research prediction only — not a medical diagnosis. Do not use this project to make treatment decisions.**


## Build responsibly

Contribute evidence-backed improvements, preserve the research question, and keep unsupported clinical behavior unavailable. Read the master plan before starting a project phase, and update status only when its acceptance evidence has actually been verified.



### Accessibility review

The project includes responsive layouts, keyboard navigation, visible focus, contrast checks, and reduced-motion handling. Native browser zoom testing, real screen-reader review, and representative clinical-user feedback are still pending. No conformance certification is claimed.



### Data and licensing

Raw source files and patient-linked processed exports are excluded from Git. Keep them in approved local storage. The repository MIT license applies to repository code; dataset access, publication reuse, and clinical-record permissions are governed separately by their respective providers and institutions.



### Health endpoints

- `/api/v1/health/live` reports that the API process can respond.
- `/api/v1/health/ready` reports readiness and explicitly unavailable integrations.

A live process does not mean the application is ready for patient use.



### Launch sequence

Start the API in one terminal and the Vite development server in another. The frontend health card should show API process status separately from database, authentication, and model readiness. This is a local foundation check, not a production deployment.



### Suggested reading order

1. [Master plan](PROJECT_MASTER_PLAN.md) for phase status and dependencies.
2. [Handoff pack](MS_Prediction_Project_Handoff/README.md) for product and technical requirements.
3. [Dataset readiness review](data/reports/final_dataset_readiness_review.md) for the current training decision.
4. [Development guide](DEVELOPMENT.md) for environment setup and local checks.



### Evaluation integrity

When an approved cohort exists, split by patient so all observations for one person remain in one partition. Preserve visit order, restrict inputs to information available by the prediction index, and fit any learned preprocessing using training patients only. Keep the final test data untouched during model selection.



### Implementation boundary

The approved architecture is a future design. Current FastAPI routes are limited to process liveness and readiness. The frontend proxy supports those health routes only. Supabase credentials, tables, Row Level Security policies, patient endpoints, and inference are not active.



### Current screen behavior

The dashboard reports service health only. Registration and clinical entry controls are disabled; visit and prediction histories are empty; the prediction screen returns no class or probability. Authentication and persistence are not configured.



### Why training is gated

The available extracts do not contain linked dated visit sequences, conversion dates, or adequate follow-up needed to define a defensible fixed-horizon target. No patient-level record is created from a template, and no uncertain outcome is recoded as a non-conversion.



### Intended use

This repository supports an academic research prototype and software engineering work. It is not intended for clinical diagnosis, triage, treatment selection, or individual patient care. Do not interpret application status or future research outputs as medical advice.



## Project at a glance

- **Research task:** future conversion from confirmed CIS to MS.
- **Data:** two separate public interim cohorts; neither is valid for the intended longitudinal target.
- **Model:** SimpleRNN → LSTM → Dense is proposed, not trained.
- **Application:** six static modules; patient workflows and prediction remain unavailable.

