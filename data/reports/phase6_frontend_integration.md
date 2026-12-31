# Phase 6: Frontend integration and end-to-end verification

## Delivered

- Replaced the static research-prediction placeholder with a React/TypeScript dashboard using the existing Tailwind theme, `Card`, `Button`, Lucide icons, route shell, and Vite setup.
- Added an in-memory baseline and 2–5 visit form matching `PredictionRequest` and `VisitInput` in `backend/app/predictions.py`. It sends the backend snake-case fields, generates consecutive visit numbers, omits blank optional values, and preserves `Unknown` and `Not_tested` as distinct values.
- Added chronological date and elapsed-day validation, numeric bounds, dynamic visit addition/removal, accessible labels and alert/status messages, pending state and duplicate-submit prevention.
- Connected to `POST /api/v1/predictions/ms-classification`; the result view shows class, both probabilities, a visual comparison, model version, output interpretation, and the full demonstration disclaimer. API failures are rendered as generic messages; internal model paths and raw error details are not shown.
- Added opt-in exact-origin CORS configuration using backend-only `NEUROPREDICT_MS_CORS_ORIGINS`. Local Vite proxy remains the default same-origin path. CORS does not allow credentials.
- Updated root/frontend/backend documentation and added `docs/application_architecture.md`.

## Verification

- Frontend: `npm test` passed (6 files, 43 tests); contrast checks passed (6 checks). Tests cover the exact request body, blank optional field omission, visit add/remove, invalid/missing chronology, numeric bounds, loading/duplicate submit, success, HTTP failures, safe network failure, and non-persistence in local/session storage.
- Frontend: `npm run typecheck`, `npm run lint`, and `npm run build` passed on Node 24.22.2.
- Python: `.venv-ml\Scripts\python.exe -m pytest backend\tests ml\tests data\tests` passed (59 passed, 6 skipped). The skipped tests require local-only source workbooks.
- Live API: started FastAPI on port 8010 with the saved artifact. A dummy two-visit request returned `Non_MS` with `P(Non_MS)=0.8571` and `P(MS)=0.1429` and model version `neuropredict-ms-lstm-synthetic-demo-v1`. This is an end-to-end API/model smoke check, not an accuracy estimate.
- Live API validation: a request with reverse chronological visit dates returned HTTP 422.
- CORS: preflight from an allowlisted local frontend origin returned HTTP 200 and `Access-Control-Allow-Origin` for that exact origin.

## Keras mask warning

TensorFlow 2.20/Keras 3 reports that recurrent layers received mask metadata they do not propagate downstream. The trained model also accepts an explicit boolean mask input, and the runtime supplies it to the recurrent layers. Existing serialization/padding-perturbation tests passed, including predictions remaining equal after changing padded timestep values. The warning is therefore recorded as Keras mask-metadata propagation, not treated as proof that the explicit runtime mask is absent. No trained artifact or architecture was changed to suppress the warning. The warning still appears at API startup and in tests; removing it safely would require a behavior-equivalence review and is not necessary for this integration.

## Outstanding limitation

The project owner reviewed the running application in a browser. In the later handoff audit, automated browser control was attempted again and the Windows Computer Use service returned “Computer Use was not approved to use Google Chrome.” No screenshot was captured and no automated desktop/mobile visual test is claimed. Component tests, production build, live API/model smoke test, and CORS/422 checks did run. No clinical validation or independent test accuracy is claimed.

## Handoff verification update

- The dashboard now reports API process availability, prediction-demo readiness, and full-application readiness separately. A connected model marks the synthetic prediction demo ready while database/authentication keep the full application not ready.
- In a clean temporary Python 3.12.10 environment, the three existing lock files installed sequentially and `pip check` passed. The full `data/tests`, `backend/tests`, and `ml/tests` run passed 59 tests with 6 expected skips. Ruff lint and format checks passed across backend, data scripts/tests, and ML.
- Frontend checks passed on Node 24.22.2: 44 Vitest tests, 6 contrast checks, typecheck, ESLint, and production build.
- GitHub Actions now installs the three locks sequentially, includes the ML tests, and checks Ruff across `ml/`. A hosted workflow run is still pending because this work has not been pushed.
- The model bundle is 214,335 bytes and is not ignored; it is intended to be committed directly. The local 400-ID holdout manifest is now ignored. No GitHub push was performed.
