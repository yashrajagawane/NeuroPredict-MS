# Skydive handoff verification report

Local preparation completed; live Neon execution remains NOT RUN. Entry point: [execution guide](SKYDIVE_NEON_EXECUTION_GUIDE.md).

## Changes in this handoff

- `.env.example`, `backend/.env.example`, `frontend/.env.example`: public branch URLs, explicit JWT audience, separate pooled/direct credentials.
- `scripts/load-local-env.ps1`: literal environment loader without printing secrets.
- `backend/app/auth.py`: configurable expected JWT audience.
- `backend/app/db.py`: rejects owner/other runtime usernames and maps integrity conflicts to safe HTTP 409 responses.
- `backend/app/models.py`: metadata-only managed identity reference resolves ORM foreign keys without including managed schema in application migration metadata.
- `frontend/src/features/auth/LoginPage.tsx`: checks SDK error results before presenting success.
- `backend/tests/test_database_foundation.py`: owner-role rejection regression.
- `backend/tests/test_postgres_rls.py`: real local PostgreSQL HTTP CRUD, model registration, saved LSTM inference, snapshot preservation, cross-user denial and admin denial, in addition to migration/RLS/context/cascade checks.
- `docs/sql/01-preflight.sql`, `02-runtime-role.sql`, `03-runtime-grants.sql`, `04-verify.sql`, `initial-schema.sql`: ordered operator SQL and generated migration review output.
- `docs/sql/neon-runtime-role-and-grants.sql`: old role-name draft retired with explicit replacement pointers.
- `docs/SKYDIVE_NEON_EXECUTION_GUIDE.md`, `neon-database-setup.md`, `neon-connection-troubleshooting.md`, `neon-final-verification-checklist.md`, this report: operator handoff.

The working tree already contained the larger approved Neon integration. It was preserved; no commit/reset/push was performed. Original workbook and trained model artifacts were not edited.

## Tests actually executed

- Combined backend/ML/data suite: 72 passed, 7 skipped, 6 subtests passed. Six skips require uncommitted source workbooks; one was PostgreSQL before a local test URL was supplied.
- Subsequent backend suite with isolated PostgreSQL 17: 24 passed, including the expanded PostgreSQL/API test. It uses a mock managed UUID user table and a non-owner NOBYPASSRLS test role, not the live Neon role.
- Additional owner-runtime rejection test and database-foundation suite: 5 passed after adding that regression.
- Frontend: 34 tests passed; typecheck, lint and production build passed.
- Ruff checks passed; formatting check covered 69 files; git diff whitespace check passed.
- First expanded PostgreSQL API test FAILED on unresolved ORM managed user reference. Fixed with external metadata table reference, then reran backend suite successfully. No failed test was concealed.
- Existing Keras masking and NumPy/Starlette deprecation warnings remain. Build has a bundle-size advisory above 500 kB. No model was changed to suppress warnings.

## Remaining acceptance work

Skydive must execute the approved remote stages and record live outcomes. Database grants/role changes, remote migration, real signup/OTP delivery, live CRUD/history and actual runtime-role isolation have not been performed here. Connectivity readiness alone does not check active registry or all schema/grant conditions. Complete guide Stages H–L before declaring live integration complete.

The source suite contains local fixture coverage and manual live acceptance steps. It is not proof of every possible CRUD race, provider outage or session-revocation scenario. Bearer JWTs may remain valid until expiry after logout. Runtime credentials must remain server-only because custom transaction GUCs are set by the trusted backend.
