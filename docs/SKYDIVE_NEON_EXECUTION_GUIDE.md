# Skydive: Neon development integration execution guide

This is an execution handoff, not evidence that live integration has passed. Execute remote changes only under the user's approval for this setup. Never create another project/branch, alter neon_auth, train the model, import real records, push, or deploy. Stop on any failed gate; record the stage and sanitized error. Do not screenshot secrets, use terminal transcripts containing credentials, or print environment values.

## Stage A — Verify target

Open Neon Console, organization **Yashraj**, project **NeuroPredict-MS** (`cool-sea-45624946`), branch **development** (`br-nameless-mode-bs6poznl`). Confirm Singapore `aws-ap-southeast-1`, PostgreSQL 17.12, database `neuropredict_ms`, owner `neuropredict_ms_owner`. Open SQL Editor with this branch/database selected; execute [01-preflight.sql](sql/01-preflight.sql). Expected: correct database, UUID user ID and primary key, owner role privileges, no conflicting application tables. The user has inspected the live UUID type; this agent has not independently queried the remote catalog. If tables already exist without Alembic history, STOP: do not stamp, drop, or overwrite them. Record existing objects for review. Inspect Auth/network settings in Console; stop on incompatible IP/private networking restrictions.

## Stage B — Local dependencies and environment

Open VS Code at the repository root. Preserve the existing dirty working tree; do not reset it. In PowerShell:

```powershell
git status --short
py -3.12 -m venv .venv-neon
.\.venv-neon\Scripts\python.exe -m pip install -r requirements-api.lock -r requirements-ml.lock -r requirements-dev.lock
.\.venv-neon\Scripts\python.exe -m pip check
```

Use Node 24.22.2 or compatible 24.x per frontend/package.json. In frontend run `npm ci`. Stop on installation failure; never silently substitute global packages.

Check `.gitignore`: `.env` and `.env.*` are ignored except examples. Use [backend/.env.example](../backend/.env.example) as the reference for root `.env.local`; preserve any existing values. Frontend uses `frontend/.env.local`, based on [frontend/.env.example](../frontend/.env.example). Do not put DB URLs in frontend files.

In Neon Connect dialog select the verified development branch/database and owner role, pooling OFF. Privately copy the direct URL into root `.env.local` as `DATABASE_URL_DIRECT`. Keep TLS parameters supplied by Neon. No quotes are needed around values. The loader supports one literal KEY=value per line, not shell expressions. Do not print the file. `DATABASE_URL` must remain empty until Stage C supplies the app role. Base URL includes `/neuropredict_ms/auth`; issuer and audience contain only scheme and host. Those public values are already in the examples.

Load into the current terminal without echoing:

```powershell
. ./scripts/load-local-env.ps1
```

The backend does not automatically read env files. Reload the terminal environment and restart the server after changes. Never pass a credential URL as a command-line argument visible in process listings.

## Stage C — Restricted runtime role

In the same verified Neon SQL Editor, run [02-runtime-role.sql](sql/02-runtime-role.sql) as owner. It creates/configures **neuropredict_ms_app**, refuses existing role memberships, and grants database CONNECT. It must have LOGIN true and SUPERUSER/CREATEDB/CREATEROLE/BYPASSRLS false. Owner privileges are allowed only for migration/admin work.

Set the role password through the Neon Console role password/reset control, storing it only in the approved password manager/local ignored file. If that control is unavailable for a SQL-created role, open psql using host, database and owner username as separate non-secret arguments, `-W` for the secure password prompt, with `PGSSLMODE=require` in the process environment. Run `\password neuropredict_ms_app`; enter the new password twice into its hidden prompts. Do not issue ALTER ROLE PASSWORD with a literal password.

Return to Connect dialog, select **neuropredict_ms_app**, pooling ON, database neuropredict_ms. Privately save that URL as root `DATABASE_URL`. Keep owner DIRECT URL separate. The application now refuses a URL whose username is not neuropredict_ms_app. Verify actual role flags again using Stage E SQL. The role must have no memberships and own no application tables. If authentication fails, check selected role, password encoding, branch and pooling; do not grant elevated rights.

## Stage D — Migration

Open the [initial revision](../migrations/versions/20261231_0001_application_schema.py) and [Alembic environment](../migrations/env.py). Migration uses only DATABASE_URL_DIRECT and NullPool. It references managed UUID identity keys but never creates/alters neon_auth.

From the root terminal after loading env:

```powershell
.\.venv-neon\Scripts\python.exe -m alembic current
.\.venv-neon\Scripts\python.exe -m alembic upgrade head --sql
.\.venv-neon\Scripts\python.exe -m alembic upgrade head
.\.venv-neon\Scripts\python.exe -m alembic current
```

First current is empty for a new application schema. Offline SQL is a review artifact; do not ALSO paste it into Console after running upgrade. Expected final revision: `20261231_0001 (head)`. It creates four tables, indexes, cascades, checks, and all RLS policies in one transaction. The generated SQL is also [initial-schema.sql](sql/initial-schema.sql). The Python migration is authoritative. If a migration fails, preserve sanitized error and inspect current revision/catalog; PostgreSQL transactional DDL should roll back. Never stamp head to conceal failure.

## Stage E — Grants and RLS

Execute [03-runtime-grants.sql](sql/03-runtime-grants.sql), then [04-verify.sql](sql/04-verify.sql) in Console as owner. All four tables must have relrowsecurity and relforcerowsecurity true and owner different from neuropredict_ms_app. Patients/visits allow CRUD; predictions only SELECT/INSERT; registry SELECT/INSERT/UPDATE, with writes gated by admin RLS. No sequence grants are needed because UUIDs are generated by Python. No neon_auth grants are issued.

RLS definitions are already in the migration/generated SQL; do not create a competing second policy set. Ownership is checked in both API queries and policies, and child composite FKs bind patient and owner. Model admin context is derived from the backend allowlist. Transaction-local set_config(..., true) resets identity on commit/rollback. Database credentials remain trusted backend credentials: their holder can set custom GUCs, so RLS is defense in depth against application query mistakes, not protection against a stolen backend credential.

Inspect PUBLIC and inherited privileges. If runtime has schema CREATE, neon_auth access, memberships, table ownership, or BYPASSRLS, stop and request a targeted correction. Do not broadly revoke unrelated project permissions.

## Stage F — Auth configuration

Open development Better Auth settings. Confirm email/password enabled, open registration, required verification, OTP, trusted origin exactly `http://localhost:5174`. Do not enable Auth again. Shared email delivery supports OTP; verification links require custom SMTP. Auth Base/JWKS URLs are in environment examples. SDK is pinned to @neon/neon-js 0.10.5. FastAPI verifies EdDSA signature, issuer, explicit audience, expiry/issued-at and UUID subject. Only the SDK supplies browser tokens; never send a client owner ID as authentication.

## Stage G — Start applications

Terminal 1, repository root:

```powershell
. ./scripts/load-local-env.ps1
.\.venv-neon\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Terminal 2:

```powershell
cd frontend
npm run dev -- --host localhost --port 5174 --strictPort
```

Open http://localhost:5174 and http://127.0.0.1:8000/docs. Vite proxies /api/v1 to port 8000. Do not silently move ports; trusted origin must match. GET `/api/v1/health/live` must return status ok. `/api/v1/health/ready` reports model, JWKS and DB connectivity; it is not proof of migrations, grants, active registry, or login. Verify those separately. If model fails, inspect artifact availability/checksums; never retrain or edit artifacts to bypass integrity checks.

## Stage H — Live authentication

Use two user-approved test email inboxes A/B. Do not invent deliverable inboxes. In normal browser profile register A; enter the emailed OTP, sign in, refresh the page, and confirm dashboard remains authenticated. Sign out, then enter a protected patient URL: it must redirect to login. Invalid password/OTP must show an error, never success. In a separate private browser session repeat for B. Confirm browser privacy settings permit Auth cookies for this local demonstration.

Wait beyond the access token lifetime (currently about 15 minutes) and make a protected API action while the session remains valid: SDK refresh should preserve access. Expired/revoked sessions must show sign-in/error without returning patient records. Logout invalidates the session; an already issued JWT can remain valid until expiry. Do not claim immediate bearer-token revocation. Never paste JWTs into reports. Use browser network status codes without capturing Authorization headers.

## Stage I — Patient/visit CRUD

As A create a synthetic record labelled `SKYDIVE-A-DEMO`, baseline age 35, sex Female. List/search it, open it, change its label, refresh and verify persistence. Create visits 1 and 2 on 2025-01-01 and 2025-07-01, days 0 and 181. Explicitly enter synthetic values: symptoms No, lesion locations No, MRI count/new count 0, OCB Not_tested, EDSS 0. These are test inputs only, not clinical defaults. Edit visit 2, refresh and verify. Add/delete a third visit to exercise deletion. Duplicate visit number must fail gracefully (409), invalid age/EDSS must return validation error, reversed chronology must fail (422). Patient deletion requires explicit confirmation; defer deleting the main test record until history tests finish.

## Stage J — Model registry and prediction history

Obtain A's user UUID from Neon user details or authenticated GET /api/v1/me (no token copying). Add only this UUID to backend NEUROPREDICT_MS_ADMIN_USER_IDS in ignored env, reload env and restart backend; sign out/in or refresh session. Open `/models`, click **Register and activate**. Expect one active loaded LSTM version and matching checksums. B can view metadata but must not register/activate (403). Runtime loading verifies artifact checksums; registry activation checks loaded-artifact agreement.

As A open the patient prediction page, run prediction with 2–5 visits. Expect 201, class MS/Non_MS, probabilities each within [0,1] summing within 1e-6 of one, model version and persisted history. Open history details. Record its input_snapshot and outputs privately. Edit the patient's age and a visit, then reopen the old prediction: snapshot and output must be identical. Run a new prediction and confirm a separate timestamp/ID. Restart backend and refresh to confirm persistence without retraining. Public POST `/api/v1/predictions/ms-classification` remains accessible without authentication and does not persist history. Its exact input schema is available in `/docs` and backend/app/predictions.py.

## Stage K — Two-user isolation

As B create SKYDIVE-B-DEMO. B's list/search/history must contain no A records. Privately reuse A patient UUID in B's URL/API: GET/PATCH/DELETE patient, GET/POST visits and GET/POST patient predictions must return 404. Reuse A prediction UUID under A patient path: 404. Missing bearer token: 401. Owner fields submitted in JSON: 422. Do not screenshot identifiers with account details.

Database RLS check: open a separate psql connection authenticated as neuropredict_ms_app. Use only test A/B UUIDs. Run `BEGIN; SELECT set_config('app.user_id','<A_UUID>',true); SELECT id FROM patients; SELECT patient_id FROM visits; SELECT patient_id FROM predictions; COMMIT;` and repeat for B. Each sees only its own rows. After COMMIT, run `SELECT NULLIF(current_setting('app.user_id',true),'') IS NULL;` (true); selecting owned tables without context returns zero rows. Never run this as owner: owner has BYPASSRLS. Do not grant SET ROLE to runtime.

Local automated regression (never point test fixtures at Neon): set NEUROPREDICT_TEST_DATABASE_URL to a disposable loopback PostgreSQL database with 'test' in its name and run `python -m pytest backend/tests/test_postgres_rls.py -q`. That test creates a mock managed user table and role; it refuses remote URLs. It verifies migration, two-user visibility, pooled identity reset, constraints and cascades. Actual branch tests above remain required.

Finally explicitly confirm deletion of A's synthetic patient; its visits/history must disappear. B's record must remain. Delete B's disposable record only after explicit confirmation. Do not delete pre-existing project data.

## Stage L — Final acceptance

Run local checks from root using the new venv:

```powershell
.\.venv-neon\Scripts\python.exe -m pytest backend/tests ml/tests data/tests -q
.\.venv-neon\Scripts\ruff.exe check backend ml migrations data
.\.venv-neon\Scripts\ruff.exe format --check backend ml migrations data
cd frontend
npm test
npm run typecheck
npm run lint
npm run build
```

Record every skip/failure and reason. Local-only workbook tests may skip; PostgreSQL skip is not proof of RLS. Fill [final checklist](neon-final-verification-checklist.md), with timestamp and PASS/FAIL/NOT RUN for each stage. Capture desktop/mobile UI screenshots without secrets or real information. Verify all three readiness checks connected, active registry present, live Auth/CRUD/history/isolation tested. A green readiness endpoint alone is insufficient.

## Safe recovery

Stop the API/frontend if configuration is wrong. Fix only ignored env values and restart. For a failed SQL transaction use ROLLBACK; inspect catalog/revision before retrying. Role creation/grants scripts are repeatable but stop on unexpected memberships. Do not run Alembic downgrade on populated tables: it deletes application data. Preserve data and prepare a reviewed forward migration instead. Never drop the database, project, branch, managed Auth schema or existing records as recovery. Never use the owner role to make API failures disappear.
