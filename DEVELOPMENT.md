# Development environment

This repository contains the synthetic MS vs Non-MS research demonstration and
its React/FastAPI application. The model-development code is reproducible from
the pinned Python 3.12 dependency files; the browser app calls the saved LSTM
bundle through FastAPI. Database and authentication work remain out of scope.

## Runtime and package managers

- Python **3.12** for backend and data/ML work (`.python-version` selects the
  supported 3.12 minor line; use the latest patch available for the platform.
  The local Windows check was run on 3.12.10. Create
  isolated environments with the standard-library `venv` module and install
  Python packages with `pip`.
- Node.js **24.22.2 LTS** for the React/Vite frontend (`.nvmrc`); use the npm
  version bundled with that Node release. `frontend/package-lock.json` pins
  frontend dependencies.
- Python developer dependencies are declared in `requirements-dev.in` and
  resolved/pinned in `requirements-dev.lock`.
- ML and dataset-validation dependencies are declared in `requirements-ml.in`
  and fully resolved in `requirements-ml.lock`. TensorFlow's platform support
  should be checked on each target OS before deployment.
- The API lock includes its FastAPI runtime plus the pinned NumPy, Pandas,
  scikit-learn, TensorFlow, and joblib versions needed to load the synthetic
  demonstration model.

## Local setup

Install a supported Python 3.12 runtime, then from the repository root run the
three locked dependency sets in order. The locks have different exact pins for
some shared transitive packages; a single pip invocation across all locks
cannot resolve them together.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-api.lock
python -m pip install -r requirements-ml.lock
python -m pip install -r requirements-dev.lock
python -m pip check
python -m unittest discover -s .\data\tests -v
python -m pytest data\tests backend\tests ml\tests
python -m ruff check backend data\scripts data\tests ml
python -m ruff format --check backend data\scripts data\tests ml
```

On macOS or Linux, use `python3.12 -m venv .venv` and activate
`.venv/bin/activate`. Do not install dependencies globally. Raw and processed
patient-level data remain excluded by `.gitignore`.

With the environment above active, a focused synthetic workbook validation can be run from the repository root:

```powershell
python -m ml.validate_dataset --report data\audit\synthetic_dataset_validation.json
python -m pytest ml\tests data\tests -q
python -m ruff check ml
python -m ruff format --check ml
```

## Configuration and secrets

`.env.example` contains placeholders only. The current backend reads
`NEUROPREDICT_MS_MODEL_DIR` and `NEUROPREDICT_MS_CORS_ORIGINS` from its process
environment; it does not load `.env` itself. Vite reads `VITE_API_BASE_URL`
from `frontend/.env*` at build/start time. Keep server-only values out of
`VITE_` variables, browser bundles, commits, and logs. No Supabase credentials
are used by this demo.

## Code quality and logs

Ruff checks Python formatting and the configured `E4`, `E7`, `E9`, `F`, and `I` lint
rules. Run tests with both the existing `unittest` command and pytest. Use the
standard-library `logging` module for application and pipeline diagnostics;
do not log patient values, identifiers, credentials, or row contents. CI is
read-only and runs on pushes and pull requests to `main`.

The GitHub workflow installs the API, ML, and developer lock files in
sequence, checks `pip`, runs data/backend/ML tests, and lints/formats the `ml/`
package as well. Tests requiring local-only interim workbooks skip with an
explicit reason. The approved synthetic training workbook is tracked; do not
replace or modify it during these project handoff steps.

## Current limitations

The saved provisional LSTM and fitted preprocessing are used for synthetic
demonstration inference. The synthetic label-generation mechanism is unknown;
cross-validation is internal development evidence, not independent test or
clinical validation. Patient management, authentication, persistence, and
prediction history are not implemented. The artifact bundle must accompany the
API source checkout for inference to start.
