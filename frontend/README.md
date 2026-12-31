# NeuroPredict MS frontend

This React/TypeScript/Vite application includes the responsive research workspace and an in-memory MS vs Non-MS demonstration form connected to the FastAPI model route.

## Local development

Use the pinned Node.js version from the repository root `.nvmrc` (Node 24.22.2), then from this directory:

```powershell
npm ci
npm run dev
```

Start the FastAPI API in a second terminal from the repository root. The default
Vite proxy expects it on `http://127.0.0.1:8000`; the complete setup commands
and pinned Python lock order are in the root [README](../README.md).

Available checks are `npm run typecheck`, `npm run lint`, `npm test`, and `npm run build`.

`VITE_API_BASE_URL` is a public API base URL; the default is `/api/v1`, and Vite proxies it to `http://127.0.0.1:8000`. In production, either proxy `/api/v1` on the same origin or set this variable to the full API base URL at build time and configure the backend `NEUROPREDICT_MS_CORS_ORIGINS` allowlist. The prediction-demo status depends on API and model availability; overall application status also reports the intentionally absent database and authentication services. Never put secrets, tokens, credentials, or patient information in a `VITE_` variable.

## Current scope

- No Supabase Auth client or login form is active.
- The prediction form sends baseline age/sex and two to five dated visit records to `POST /api/v1/predictions/ms-classification`.
- Inputs remain in page memory only; the frontend does not write them to local storage or a database.
- The results display model output probabilities and version. They are not verified clinical risk estimates.
- This application uses a synthetic dataset and is developed for academic demonstration and research purposes only. Its predictions are not clinically validated and must not be used for medical diagnosis or treatment decisions.

The `/patients`, `/visits`, `/clinical-data`, `/login`, and
`/prediction-history` routes remain explicitly unavailable/empty previews. They
do not collect, authenticate, or persist patient information. Automated
component tests mock the API; use the backend test suite and a browser review
for full-system checks. The browser suite does not currently include Playwright
or Cypress.
