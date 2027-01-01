# Neon integration local implementation report

## Result

The authorized local implementation is complete. The existing LSTM model and
public stateless inference behavior are unchanged. Neon Auth, database, and
production operations were not performed remotely.

## Stages completed

1. **Read-only preflight:** checked the workspace for Neon CLI/config and
   locally available environment configuration without printing secrets.
   None was present. No project/branch/region or managed Auth/network settings
   could be confirmed.
2. **Database foundation:** added SQLAlchemy pooled runtime, a direct unpooled
   Alembic environment, four application models, constraints, indexes,
   ownership keys, immutable prediction snapshot/checksum fields, and RLS
   policies. The migration references the managed `neon_auth.user` schema and
   is prepared only; it has not run.
3. **Authentication:** added official Neon React auth-only SDK integration,
   registration/login/logout/session restoration, code-or-link email
   verification, protected routes, FastAPI JWKS/JWT signature and claim
   validation, admin allowlisting, and transaction-local RLS user context.
4. **Patient and visit management:** added authenticated, owner-scoped
   patient CRUD/search and chronological visit CRUD with explicit patient
   deletion confirmation and cascade schema behavior.
5. **Prediction history and model registry:** added patient-specific LSTM
   predictions with immutable input JSON, class probabilities, model version,
   artifact checksums, and owner-scoped history. Added authenticated model
   metadata and administrator-only registration/activation routes and UI.
   Activation is restricted to a model bundle whose checksums match the
   artifact currently loaded by the API.
6. **Integration and test coverage:** added auth, schema, migration SQL,
   request, model-registry UI, and PostgreSQL RLS isolation/cascade tests;
   added an ephemeral PostgreSQL service to CI; reconciled application docs.

## Changed files

- Backend configuration and dependencies: `.env.example`,
  `requirements-api.in`, `requirements-api.lock`, `alembic.ini`, `migrations/`.
- Backend implementation: `backend/app/main.py`, `auth.py`, `db.py`,
  `dependencies.py`, `models.py`, `schemas.py`, and `backend/app/routers/`.
- Tests and CI: `.github/workflows/ci.yml`, `backend/tests/test_health.py`,
  `test_auth.py`, `test_database_foundation.py`, `test_postgres_rls.py`.
- Frontend configuration and implementation: `frontend/.env.example`,
  `frontend/package.json`, `frontend/package-lock.json`, `frontend/src/App.tsx`,
  `App.test.tsx`, `lib/api-client.ts`, and `features/auth/`, `features/models/`,
  `features/patients/`, `features/predictions/`, `features/visits/`, and
  `features/workspace/StaticWorkflowPages.tsx`.
- Documentation: `README.md`, `DEVELOPMENT.md`, `ML_IMPLEMENTATION_STATUS.md`,
  `PROJECT_MASTER_PLAN.md`, `backend/README.md`, `frontend/README.md`,
  `docs/application_architecture.md`, and `docs/neon-integration.md`.

## Verification results

- Python data/backend/ML suite before the PostgreSQL harness was run:
  **71 passed, 7 skipped**; six skips require intentionally local-only source
  workbooks. The PostgreSQL test was subsequently run against an isolated
  temporary PostgreSQL 17 cluster and passed.
- Backend suite with that PostgreSQL test URL configured: **23 passed**,
  including migration execution, RLS isolation, pooled transaction-context
  reset, database constraints, cascade deletion, and unauthenticated request
  rejection.
- Ruff: passed for `backend`, `data/scripts`, `data/tests`, `ml`, and
  `migrations`; format check passed for 48 files.
- `pip check`: passed.
- Frontend TypeScript, ESLint, contrast suite, Vitest, and production build:
  passed; the latest Vitest run passed **34 tests**. API requests now ask the
  Neon SDK to restore/refresh its session before retrieving a bearer token;
  the frontend tests cover this ordering and expired-session response handling.
- `npm audit`: **0 vulnerabilities** after updating vulnerable frontend
  development dependencies.
- `git diff --check`: passed.
- The PostgreSQL test used a local, temporary role with `NOBYPASSRLS`, no table
  ownership, and app-equivalent test grants. It does not verify the remote
  Neon runtime role, whose credentials and configuration are unavailable.
  GitHub Actions has not been run remotely.

The Python run reports existing Keras masking and NumPy deprecation warnings
from the already trained/model-tested neural architecture. The LSTM was not
modified or retrained in this integration work.

## Remote prerequisites and remaining decisions

- Inspect the existing project's development branch and verify its AWS region.
  Managed Better Auth is available in AWS regions, but is incompatible with a
  branch covered by IP Allow and with Private Networking.
- Confirm Managed Better Auth can be enabled on that branch, then configure
  email/password with verification required, an email code or custom-provider
  link, and the allowed local/deployed frontend domains.
- Before migration, decide/configure an application runtime role that does not
  own tables and has `NOBYPASSRLS`, with minimum table grants. Local migration
  files do not alter roles or grants.
- Only after separate approval, run the migration on the existing development
  branch. No project or branch creation, migration, data import, remote role or
  policy change, or deployment occurred in this phase.
- Configure the existing backend and frontend environment values through the
  approved local secret-management path. No previously configured credentials
  were found in this workspace; there is no need to recreate them solely for
  this report.

## Limitations

Until those remote prerequisites are approved and completed, the deployed
application will not support live registration or persistent CRUD. The
frontend reports Neon access as unconfigured, while the legacy stateless API
route remains usable when the saved model bundle is present. Only synthetic
records are supported; model outputs are not clinical validation or medical
advice.
