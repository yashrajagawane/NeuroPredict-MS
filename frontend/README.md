# NeuroPredict-MS frontend

React, TypeScript, Vite, and Tailwind provide registration/login, verified-session route protection, synthetic patient and visit management, persistent LSTM prediction/history, and model metadata. The browser calls FastAPI; it never receives a database URL or database credential.

## Local development

Use the repository-pinned Node.js version from `.nvmrc`, then run:

```powershell
npm ci
npm run dev
```

Start FastAPI in another terminal from the repository root. Vite proxies `/api/v1` to `http://127.0.0.1:8000` by default. Set `VITE_API_BASE_URL` only when the API is at another origin and configure the backend's exact CORS origins.

`VITE_NEON_AUTH_URL` is the public branch-specific Managed Better Auth URL. It is not a database credential. The frontend uses the official `@neon/neon-js/auth` React quickstart client. Session tokens are sent as bearer tokens to FastAPI, which verifies them against branch-specific JWKS and checks issuer, audience, expiry, algorithm, and subject. The local `.env.local` contains the verified development Auth URL and must not be committed.

## Features and data handling

- Email/password registration, login, code-or-link email verification/resend, session restoration, logout, and protected workspace routes. Neon verification links require a custom email provider; verification codes work with the shared provider.
- Patient CRUD/search and chronological visit CRUD. Patient deletion requires explicit browser confirmation and the API's `confirm: true` body.
- Patient-specific saved prediction requests and immutable prediction history.
- Authenticated model metadata view. The server shows registration and activation controls only to allowlisted administrators.
- The legacy stateless prediction form remains available at `/research-prediction/transient`.

The UI is a synthetic academic demonstration. Do not enter real patient information. Patient inputs are sent to the backend only after the user submits; the app does not store them in browser local storage.

Run checks with `npm run typecheck`, `npm run lint`, `npm test`, and `npm run build`. Neon Auth and database workflows cannot be fully exercised until separate approval enables the service and migrations are applied.
