# NeuroPredict-MS application architecture

## Phase 6 application path

```text
Browser (React 19 + TypeScript + Vite + Tailwind CSS)
  └─ in-memory form state; POST /api/v1/predictions/ms-classification
       └─ Vite same-origin proxy in local development
            └─ FastAPI request validation and conversion to the saved feature schema
                 └─ LSTMRuntime loads the serialized LSTM and fitted preprocessing bundle
                      └─ class, probabilities, model version returned to browser
```

The prediction page is `frontend/src/features/prediction/PredictionDashboard.tsx`. Its request types and fetch wrapper are in `prediction-api.ts`. The page renders two to five ordered visit groups, accepts optional baseline age and sex, omits blank optional clinical fields, and keeps values in React memory only. On submit it sends the backend's snake-case schema and renders only the current response. No input or result is persisted by the frontend.

The API contract is implemented in `backend/app/predictions.py`. It validates enumerated values, visit count, consecutive visit numbers, date order, and numeric ranges before building the model input. `backend/app/main.py` loads the saved runtime and may enable exact-origin CORS using `NEUROPREDICT_MS_CORS_ORIGINS`; credentials are not allowed. Local Vite proxies `/api/v1` to `127.0.0.1:8000`.

`/health/ready` reports whole-application readiness. It remains `not_ready`
while database and authentication are `not_configured`, even when the model is
loaded. The overview reports prediction-demo readiness separately from full
application readiness.

## Model and interpretation

The API loads the provisional LSTM and saved preprocessing from `artifacts/lstm_demo/`. The API response contains `predicted_class`, `probabilities.Non_MS`, `probabilities.MS`, and `model_version`. Browser labels format the numeric outputs as percentages. They are model outputs, not verified clinical risk estimates. The model was trained and evaluated with synthetic data; the old 400-patient partition was excluded, and no independent final test performance or clinical validation is claimed. The model selection from outer-fold comparison carries selection optimism; the LSTM was not shown statistically superior to the other model families.

The complete bundle is 214,335 bytes (about 209 KiB). It contains no patient ID
list and is small enough to commit directly with source. Do not publish the
local `data/audit/evaluated_400_patient_holdout.json`: it contains synthetic
holdout patient IDs and is gitignored. The tracked synthetic workbook and
deterministic training scripts support retraining if separately approved; the
inference runtime does not need the workbook.

## Local setup

1. Install Python 3.12 and install `requirements-api.lock`, `requirements-ml.lock`, and `requirements-dev.lock` sequentially from the repository root. Shared transitive exact pins differ across these locks, so resolving them together fails; the sequential environment was verified with `pip check`.
2. Install the pinned Node version from `.nvmrc`; run `npm ci` in `frontend/`.
3. Start the API from the repository root with `python -m uvicorn backend.app.main:app --reload`.
4. Start the frontend in another terminal with `npm run dev` from `frontend/`, then open the Vite URL (normally `http://localhost:5173`).
5. The Vite proxy forwards `/api/v1` to `http://127.0.0.1:8000`. `VITE_API_BASE_URL` is optional and defaults to `/api/v1`.

For a separate frontend origin, set backend `NEUROPREDICT_MS_CORS_ORIGINS` to exact comma-separated origins (scheme, host, and port). Set `VITE_API_BASE_URL` before the production frontend build if the API is not reverse-proxied at `/api/v1`. No frontend variable contains secrets. `NEUROPREDICT_MS_MODEL_DIR` is an optional backend-only path override for the artifact bundle. A deployment must package the bundle, use HTTPS, and configure platform liveness separately from full-application readiness.

## Scope and limitations

- Synthetic academic demonstration only; never use for diagnosis or treatment decisions.
- No account system, authorization, patient database, or prediction history.
- Inputs are transmitted to the configured API; this interface does not persist them. Use synthetic examples only and do not send real patient data.
- Browser-side checks improve usability; FastAPI validation remains authoritative.
- API and frontend availability do not imply clinical readiness or independent model validation.
