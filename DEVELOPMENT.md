# Development environment

This repository contains the synthetic MS vs Non-MS research demonstration and
its React/FastAPI application. The model-development code is reproducible from
the pinned Python 3.12 dependency files; the browser app calls the saved LSTM
bundle through FastAPI. Neon Managed Better Auth and PostgreSQL integration are implemented locally; remote enablement and migration remain approval-gated.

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
- The API lock includes FastAPI, SQLAlchemy, Alembic, psycopg, JWT verification,
  and the pinned NumPy, Pandas, scikit-learn, TensorFlow, and joblib versions
  needed to load the synthetic demonstration model.

## Local setup

Install a supported Python 3.12 runtime, then from the repository root install the three locks together. Their shared pins are coordinated by `requirements-combined-constraints.lock`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-api.lock -r requirements-ml.lock -r requirements-dev.lock
python -m pip check
python -m unittest discover -s .\data\tests -v
python -m pytest data\tests backend\tests ml\tests
python -m ruff check backend data\scripts data\tests ml
python -m ruff format --check backend data\scripts data\tests ml
```
To refresh the locks, use Python 3.12 with pip-tools available. Resolve the shared constraints first, then compile each input against them; review the diffs and repeat the combined install and `pip check`.

```powershell
pip-compile --upgrade --strip-extras --index-url https://pypi.org/simple --no-emit-index-url --no-emit-trusted-host -o requirements-combined-constraints.lock requirements-api.in requirements-ml.in requirements-dev.in
pip-compile --upgrade --no-strip-extras --index-url https://pypi.org/simple --no-emit-index-url --no-emit-trusted-host -c requirements-combined-constraints.lock -o requirements-api.lock requirements-api.in
pip-compile --upgrade --no-strip-extras --index-url https://pypi.org/simple --no-emit-index-url --no-emit-trusted-host -c requirements-combined-constraints.lock -o requirements-ml.lock requirements-ml.in
pip-compile --upgrade --no-strip-extras --index-url https://pypi.org/simple --no-emit-index-url --no-emit-trusted-host -c requirements-combined-constraints.lock -o requirements-dev.lock requirements-dev.in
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

`.env.example` contains placeholders only. Backend values include pooled
`DATABASE_URL`, direct unpooled `DATABASE_URL_DIRECT` for migrations,
branch-specific `NEON_AUTH_JWKS_URL` and `NEON_AUTH_ISSUER`, the server-side
`NEUROPREDICT_MS_ADMIN_USER_IDS` allowlist, model path, pool sizing, and CORS.
The backend does not load `.env` itself. Vite reads `VITE_API_BASE_URL` and
public `VITE_NEON_AUTH_URL` from `frontend/.env*`. Never put database
credentials or admin IDs in `VITE_` variables.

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
demonstration inference. Local code includes Neon Better Auth, owner-scoped
CRUD/history, registry, Alembic migrations, and RLS. The remote branch has not
been inspected through credentials in this workspace, Auth has not been
enabled, and migrations have not been run. Runtime role grants also require
authorized setup. The synthetic label-generation mechanism is unknown;
cross-validation is internal development evidence, not independent test or
clinical validation.
