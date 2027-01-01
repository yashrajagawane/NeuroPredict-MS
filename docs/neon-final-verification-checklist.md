# Live acceptance record

Status starts NOT RUN. Skydive must record PASS/FAIL/NOT RUN plus evidence and timestamp for each item. Local tests do not imply live success.

- [ ] Correct project/branch/database/UUID identity schema confirmed.
- [ ] Runtime role neuropredict_ms_app has no elevated flags, memberships or ownership.
- [ ] Runtime pooled and migration direct connections stored only locally.
- [ ] Revision 20261231_0001 applied; all four tables force RLS.
- [ ] Grants match scripts; no unnecessary neon_auth access.
- [ ] Signup, required OTP, login, logout, restoration, refresh, invalid/expired session tested.
- [ ] Dashboard and all protected routes reject signed-out access.
- [ ] Patient create/list/search/view/update/delete verified.
- [ ] Visit create/read/update/delete and chronology/duplicate validation verified.
- [ ] Model registration/activation restricted to admin; checksums agree.
- [ ] Saved LSTM prediction and immutable history verified across edits/restart.
- [ ] Stateless prediction remains unauthenticated and nonpersistent.
- [ ] Two-user API and actual runtime-role SQL isolation verified.
- [ ] Pool transaction identity reset and delete cascades verified.
- [ ] Local test results and all skips recorded.
- [ ] Readiness connected plus active registry and live workflows verified.
- [ ] Desktop/mobile screenshots captured without sensitive information.
- [ ] No real patient information imported; no model retraining/deployment/push.
## Execution attempt — 2026-12-31 19:30 UTC
PASS — Stage A target/read-only preflight: Console showed Yashraj / NeuroPredict-MS (cool-sea-45624946), development (br-nameless-mode-bs6poznl), AWS Singapore. SQL selected neuropredict_ms: current_database neuropredict_ms, current_user neuropredict_ms_owner, PostgreSQL 17.12. neon_auth.user.id was UUID with PRIMARY KEY(id) and UNIQUE(email). Public pg_tables returned no rows. Owner had LOGIN, CREATEDB, CREATEROLE, BYPASSRLS, but not SUPERUSER; app role was absent. This is not full application-schema verification.

PASS — Auth Console: email signup and verification at signup enabled, verification code selected, localhost:5174 trusted and localhost allowed. No settings changed.

FAIL — Stage B: the guide's combined locked pip install returned ResolutionImpossible. requirements-api.lock:24 pins certifi==2026.10.23; requirements-ml.lock:14 pins certifi==2026.11.20. pip list in the new .venv-neon showed only pip 25.0.1.

PASS — Python 3.12.10 and Node 24.22.2 were present. Both local env files were confirmed ignored; their values were not printed or changed. The new .venv-neon and this checklist are the only local changes made during this attempt. This refers to workspace changes; pip's cache may have been populated.

NOT RUN — npm ci, pip check, environment configuration and Stages C–L stopped after the install failure, as directed by the guide. No runtime role, password, migration, grants, RLS, model registry or test records were created. No remote objects changed; only read-only preflight SQL ran, ending in ROLLBACK.

NOT RUN — Runtime-role privileges and pooled/direct connections; migration revision, indexes, constraints and grants; signup, OTP, login, logout, session restoration, refresh and errors; protected routes; patient and visit CRUD and validation; admin model activation; inference, snapshots and restart persistence.

NOT RUN — Two-user API and runtime-role SQL isolation, pool identity reset, deletion cascades, stateless endpoint, desktop/mobile presentation and screenshots, readiness and startup verification. No local automated or live workflow tests ran in this attempt; earlier handoff results are not live evidence.

No real patient data was imported. Saved artifacts were not modified or retrained; no deployment or push occurred.

Safest next step: reconcile the incompatible lock pins using the project's reproducible dependency process, review the resulting lock changes while preserving the working tree, then rerun the Stage B combined install and pip check before continuing the guide. Do not substitute global packages or bypass the resolver.

## Resumption - 2026-12-31 19:40 UTC

PASS (local dependency reconciliation): generated shared constraints and recompiled the three locks. The API lock updates ten transitive pins; the dev lock updates packaging and Pygments; ML package pins are unchanged. The combined install from the repository locks in `.venv-neon` exited 0 and `pip check` reported no broken requirements.

PASS (frontend dependency install): the first `npm ci` failed with EPERM while project Vite processes held a native module. After stopping those local servers, the authorized retry exited 0 and reported zero vulnerabilities. The servers have not yet been restarted.

NOT RUN: Stage B environment configuration is still incomplete; the direct owner URL is absent from the ignored root `.env.local`. Stages C-L, migration, runtime-role creation, grants, tests and live workflows remain unexecuted. No remote objects were changed during this resumption.

## Connection check - 2026-12-31 20:20 UTC

Scope: the user requested a connection check and wrap-up. This is not full live acceptance; the earlier 19:40 record describes the state at that time.

PASS - Target: NeuroPredict-MS project cool-sea-45624946, development branch br-nameless-mode-bs6poznl, database neuropredict_ms. The direct owner psql connection reported TLS 1.3 and the expected database and owner. Alembic upgrade was run once; current returned 20261231_0001 (head), exit 0.

PASS - The saved runtime URL was validated for the app role, pooled Neon host, database and TLS without displaying its password. The running FastAPI readiness probe executed SELECT 1 and returned database connected; authentication and model checks also returned connected. This confirms connectivity, not end-to-end workflow correctness.

PASS - The app role was LOGIN, not superuser, CREATEDB, CREATEROLE, INHERIT or BYPASSRLS; it had no memberships or owned relations. Four application tables were owner-owned with RLS enabled and forced. Effective application grants and absence of public-schema CREATE and neon_auth privileges were checked.

PARTIAL - One approved account completed signup and OTP verification, restored its session on reload, and signed out. The protected patients route redirected to login, and an unauthenticated patients API request returned Authentication required. A separate sign-in cycle, refresh, expiry and invalid credential/OTP tests were not run.

NOT RUN - Full CRUD, inference and persistence, restart, two-user and runtime SQL isolation, pooled identity reset, cascade deletion, stateless compatibility, and mobile acceptance. The model registry was empty; the overview showed modules Not connected despite readiness. Do not treat health as full acceptance.

Cleanup: temporary Neon CLI profile removal returned exit 0 and local profile list no longer contains skydive-neon-setup. The CLI says it revokes where possible; server-side OAuth revocation was not independently verified.

Changes since 19:40: configured ignored local environment values, coordinated dependency locks and documentation, and adjusted docs/sql/02-runtime-role.sql for Neon. Remote objects created or changed: the restricted app role and password, CONNECT and table grants, Alembic version and four application tables with policies, and one verified demo account. No model metadata was registered.