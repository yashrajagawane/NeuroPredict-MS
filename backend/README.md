# FastAPI backend

The FastAPI application provides the saved synthetic LSTM inference path, Neon Better Auth JWT verification, owner-scoped patient and visit operations, saved prediction history, and a model registry. Persistent routes require a verified account and configured Neon services. The legacy stateless `POST /api/v1/predictions/ms-classification` stays unauthenticated for compatibility and does not persist input.

## Local setup

Use Python 3.12 and install `requirements-api.lock`, `requirements-ml.lock`, and `requirements-dev.lock` in that order from the repository root. The backend reads variables from its process environment; it does not automatically load `.env.local`. Keep `DATABASE_URL` pooled and `DATABASE_URL_DIRECT` direct/unpooled. `NEON_AUTH_JWKS_URL` is the branch JWKS endpoint. `NEON_AUTH_ISSUER` is the origin (scheme and host only) of the branch Auth URL; FastAPI validates both `iss` and `aud` against it. `NEUROPREDICT_MS_ADMIN_USER_IDS` is a comma-separated server-side allowlist.

Run the API from the repository root:

```powershell
python -m uvicorn backend.app.main:app --reload
```

The frontend uses `/api/v1` by default through Vite's local proxy. Configure exact frontend origins in `NEUROPREDICT_MS_CORS_ORIGINS` only for a separate-origin deployment. The trained model bundle stays outside PostgreSQL and loads from `artifacts/lstm_demo/` unless `NEUROPREDICT_MS_MODEL_DIR` is set.

## Schema and authorization

The Alembic migration in `migrations/versions/` creates `patients`, `visits`, `predictions`, and `model_registry`, with ownership constraints, cascade behavior, snapshot/checksum fields, indexes, and RLS policies. It references `neon_auth.user` created by Neon Managed Better Auth. It has not been applied to Neon. Migration execution requires a separate approval and a verified branch. The application runtime database role must be configured separately with only required table privileges and `NOBYPASSRLS`; this repository does not create or alter remote roles.

RLS reads the transaction-local `app.user_id` and `app.is_admin` settings set by FastAPI after JWT verification. SQLAlchemy uses the pooled `DATABASE_URL`; Alembic reads only `DATABASE_URL_DIRECT` and uses `NullPool`. Do not put either URL in frontend variables or logs.

## API groups

- `GET /api/v1/me`: verified identity and server-side admin status.
- `/api/v1/patients`: authenticated owner-scoped CRUD/search. Delete requires `{ "confirm": true }` and cascades visits/history.
- `/api/v1/patients/{patient_id}/visits`: authenticated owner-scoped chronological visit CRUD.
- `POST /api/v1/patients/{patient_id}/predictions` and `GET /api/v1/predictions`: saved LSTM output and immutable input snapshot.
- `/api/v1/models`: authenticated metadata; registration and activation require the server-side admin allowlist.
- `POST /api/v1/predictions/ms-classification`: backward-compatible stateless inference, no auth or persistence.

Only synthetic records are permitted. Predictions are academic demonstration outputs, not clinical risk estimates or medical advice.

## Checks

```powershell
python -m pytest backend/tests
python -m ruff check backend migrations
python -m ruff format --check backend migrations
```

The PostgreSQL RLS integration test skips locally without `NEUROPREDICT_TEST_DATABASE_URL`; CI runs it against an ephemeral PostgreSQL service. It refuses non-local hosts and database names without `test`.


## Live demonstration readiness

Set `NEUROPREDICT_MS_ADMIN_USER_IDS` to the verified Neon user UUID in the ignored backend environment and restart FastAPI. Administrators can register, activate, and deactivate the loaded model on `/models`; model artifacts remain on the server. Never grant database owner privileges to the runtime role.

`/api/v1/health/ready` is a conservative public infrastructure probe and returns `not_ready` because it cannot inspect an authenticated user's RLS-protected registry. The signed-in dashboard uses `/api/v1/health/workspace` to check patient/visit data access, registry access, and whether the active model version and hashes match the loaded artifacts. These are prerequisites, not a substitute for an actual inference.
