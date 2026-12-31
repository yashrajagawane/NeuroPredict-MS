# Backend and demonstration model runtime

The FastAPI service exposes health routes and a synthetic-data MS vs Non-MS
demonstration prediction route. This is not a diagnostic or clinical-validation
system.

- `GET /api/v1/health/live` reports that this process can answer requests.
- `GET /api/v1/health/ready` reports database, authentication, and model loading. Overall readiness remains `not_ready` while database/authentication are not configured; this does not block the synthetic prediction route when the model is connected.
- `POST /api/v1/predictions/ms-classification` accepts a baseline age/sex and 2–5 chronological visit records. Missing numeric/categorical measurements are imputed by the saved preprocessing; visit number and date are required.
- The response contains the predicted class, `Non_MS` and `MS` probabilities, model version, and a synthetic-demo disclaimer. It does not expose model artifact paths.
- The React frontend calls this route for a transient demonstration request. No patient persistence, authentication, database, or prediction history is enabled.

Install the pinned API runtime and developer/test dependencies in Python 3.12, sequentially because shared transitive packages have different exact pins across lock files:

```powershell
python -m pip install -r requirements-api.lock
python -m pip install -r requirements-dev.lock
python -m pip check
```

Run locally from the repository root:

```powershell
python -m uvicorn backend.app.main:app --reload
```

The app loads the checksummed bundle at `artifacts/lstm_demo/`. Set
`NEUROPREDICT_MS_MODEL_DIR` to a different local artifact directory when needed.
If the bundle is missing or fails integrity checks, readiness reports the model
unavailable and prediction returns a generic HTTP 503 response.

The route is for synthetic technical demonstration only. Do not submit real
patient data or use a response for diagnosis or treatment. For a frontend served
from a different origin, set `NEUROPREDICT_MS_CORS_ORIGINS` to a comma-separated
list of exact allowed origins. The local Vite proxy is same-origin and needs no
CORS setting. Requests do not log submitted clinical fields.

Run the API tests with the API and development requirements installed:

```powershell
python -m pytest backend/tests
```

For the complete data, backend, and ML test suite, use all three lock files in
the order shown in the root README, then run
`python -m pytest data/tests backend/tests ml/tests`.

Do not connect this scaffold to real patient data. Database, authorization, data governance, clinical workflows, and validated model gates remain prerequisites for their respective endpoints.
