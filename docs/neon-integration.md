# Neon integration: local implementation and remote preflight

## Current phase status

Local application work is prepared: authentication UI/client and FastAPI JWT
verification, SQLAlchemy models and pooled connections, a direct-connection
Alembic migration, RLS policies, owner-scoped REST routes, frontend CRUD/history
views, model registry operations, and local/CI tests. The existing LSTM bundle
and public stateless prediction endpoint are preserved.

No Neon project or branch was created, no remote migration ran, no records
were imported, no database role or policy was changed remotely, and nothing
was deployed. The user has confirmed that Managed Better Auth is enabled for
the development branch and supplied the public Auth/JWKS URLs, required OTP
verification, and the local trusted origin. A read-only request to the JWKS
endpoint succeeded and returned one EdDSA signing key. Database credentials
were not available in the local process environment, so the remote PostgreSQL
schema, current role grants, and RLS behavior remain unverified.

Neon Managed Better Auth is available in AWS regions, but is incompatible with
branches covered by IP Allow and with Private Networking. The existing
project's branch and networking status must be verified before enabling it.
Email/password signup must be enabled with `Verify at Sign-up`; Neon documents
verification links as requiring a custom email provider, while verification
codes work with the shared provider. Production trusted domains and email
delivery settings also need confirmation.

The selected official integration follows Neon’s React API-method quickstart:
`@neon/neon-js/auth` and `createAuthClient(VITE_NEON_AUTH_URL)`. The checked
installed SDK is pinned in `frontend/package.json` and matches the current
React quickstart API. The SDK restores sessions and obtains refreshed tokens
through `getSession()` and `token()` when making API requests. FastAPI verifies
the signature, EdDSA algorithm, expiration/issued-at claims, non-empty subject,
and both `iss` and `aud`. Per current Neon guidance, `NEON_AUTH_ISSUER` is the
Auth service origin (scheme and host only), not the full `/database/auth` URL.
The public JWKS endpoint responded successfully. These checks do not prove
registration or email delivery; those still need a live user flow.

## Data model

```mermaid
erDiagram
  NEON_AUTH_USER ||--o{ PATIENT : owns
  PATIENT ||--o{ VISIT : has
  PATIENT ||--o{ PREDICTION : has
  MODEL_REGISTRY ||--o{ PREDICTION : produced
  NEON_AUTH_USER ||--o{ MODEL_REGISTRY : registers
  NEON_AUTH_USER {
    uuid id PK
  }
  PATIENT {
    uuid id PK
    uuid owner_user_id FK
    string display_label
    decimal age_at_baseline_years
    string sex
    timestamp created_at
    timestamp updated_at
  }
  VISIT {
    uuid id PK
    uuid patient_id FK
    string owner_user_id FK
    int visit_number
    date visit_date
    json clinical_fields
    timestamp created_at
  }
  MODEL_REGISTRY {
    uuid id PK
    string model_version UK
    string model_sha256
    string preprocessing_sha256
    string dataset_fingerprint
    boolean is_active
    uuid registered_by FK
    json metadata
  }
  PREDICTION {
    uuid id PK
    uuid patient_id FK
    uuid owner_user_id FK
    uuid model_registry_id FK
    string model_version FK
    string predicted_class
    decimal probability_ms
    decimal probability_non_ms
    json input_snapshot
    timestamp created_at
  }
```

The actual visit columns mirror the saved LSTM's supported clinical fields;
the diagram groups them for legibility. Composite `(patient_id, owner_user_id)`
foreign keys prevent associating a child row with a patient belonging to a
different account. Patient deletion cascades to visits and predictions.
Predictions have no update/delete route or RLS write policy, so their input
snapshot and output remain immutable. Probabilities must be in range and sum
to one. A partial unique index permits at most one active model version.
Artifacts remain in the repository's model bundle and are never inserted into
PostgreSQL.

RLS is enabled and forced on all four application tables. FastAPI sets
transaction-local `app.user_id` and `app.is_admin` values after token
verification. Patient/visit/history policies restrict rows to that ID;
prediction history is select/insert only; model metadata is readable by signed
in users, and writes require the server-side admin allowlist. The application
database role must be a non-owner with `NOBYPASSRLS` and only the required
table grants. Because changing remote roles was explicitly approval-gated,
the migration does not create or modify roles or grants.

## API surface

| Method and path | Access | Use |
|---|---|---|
| `GET /api/v1/me` | verified session | Return subject and admin flag |
| `GET /api/v1/patients?search=&limit=&offset=` | verified owner | Search/list own patients |
| `POST /api/v1/patients` | verified session | Create patient |
| `GET /api/v1/patients/{id}` | verified owner | Read own patient |
| `PATCH /api/v1/patients/{id}` | verified owner | Update own patient |
| `DELETE /api/v1/patients/{id}` | verified owner + explicit `confirm: true` | Permanently delete patient and cascaded records |
| `GET /api/v1/patients/{id}/visits` | verified owner | List chronologically |
| `POST /api/v1/patients/{id}/visits` | verified owner | Add visit |
| `PATCH /api/v1/patients/{id}/visits/{visit_id}` | verified owner | Edit visit |
| `DELETE /api/v1/patients/{id}/visits/{visit_id}` | verified owner | Delete visit |
| `POST /api/v1/patients/{id}/predictions` | verified owner | Run existing LSTM and store snapshot/result |
| `GET /api/v1/predictions?limit=&offset=` | verified owner | List own prediction history |
| `GET /api/v1/predictions/{id}` | verified owner | Read own immutable snapshot and output |
| `GET /api/v1/models` | verified session | Read public model metadata/checksums |
| `POST /api/v1/models/register-current` | admin allowlist | Register loaded bundle; optionally activate |
| `PATCH /api/v1/models/{version}/activate` | admin allowlist | Activate registered version |
| `POST /api/v1/predictions/ms-classification` | public legacy route | Stateless prediction; no DB persistence |

Every patient-specific SQL query also includes `owner_user_id`, in addition
to RLS. Cross-user IDs return not-found responses rather than revealing row
existence.

## Authentication and request flow

1. Registration uses Neon Managed Better Auth email/password and the browser
   displays the email verification prompt. Only verified sessions can enter
   workspace routes.
2. Verification supports either the configured email code or link. Neon
   requires a custom email provider for links; codes work with its shared
   provider. The Neon Console must require verification at sign-up. On reload,
   the SDK restores/refreshes its session. Frontend requests obtain
   the session token and send `Authorization: Bearer ...` to FastAPI.
3. FastAPI fetches signing keys from the configured branch JWKS endpoint and
   verifies signature, algorithm, issuer, time claims, and subject. No token
   value is logged or returned.
4. A database dependency starts a SQLAlchemy transaction, sets transaction
   local user/admin RLS context, performs the route's ownership-scoped work,
   then commits or rolls back.
5. Logout clears the Better Auth session; protected client routes redirect to
   sign-in. Backend authorization remains authoritative.

The application does not duplicate auth credentials. No patient record, JWT,
database URL, or API key belongs in Vite environment variables.

## Environment variables

Root `.env.example` is backend-only and contains blank placeholders:

- `DATABASE_URL`: pooled PostgreSQL URL for normal application requests.
- `DATABASE_URL_DIRECT`: direct/unpooled URL read by Alembic only.
- `NEON_AUTH_JWKS_URL`: JWKS URL for this branch's Managed Better Auth.
- `NEON_AUTH_ISSUER`: origin of the branch Auth URL; used for both JWT issuer
  and audience checks.
- `NEUROPREDICT_MS_ADMIN_USER_IDS`: comma-separated user subject allowlist.
- `NEUROPREDICT_MS_DB_POOL_SIZE`, `NEUROPREDICT_MS_DB_MAX_OVERFLOW`.
- `NEUROPREDICT_MS_CORS_ORIGINS`, `NEUROPREDICT_MS_MODEL_DIR`.

`frontend/.env.example` contains:

- `VITE_NEON_AUTH_URL`: branch-specific Managed Better Auth URL. Public service
  URL only, not a database credential.
- `VITE_API_BASE_URL`: `/api/v1` for same-origin proxy or a public API URL.

The local root `.env.local` contains the verified public JWKS URL, Auth issuer
origin, and local CORS origin. `frontend/.env.local` contains the public Auth
URL and same-origin API base. Both are gitignored. The backend does not
automatically load `.env.local`; start it with those values present in its
process environment. Pooled and direct database URLs are still unset. Never
print actual credential values in diagnostics.

## Tests and migration handling

Backend unit tests cover JWT checks, API auth gates, schemas, migration SQL
generation, model metadata, and database-not-configured behavior. The RLS
integration test only connects when `NEUROPREDICT_TEST_DATABASE_URL` targets a
loopback PostgreSQL database whose name includes `test`. It passed against an
isolated temporary PostgreSQL 17 cluster locally; CI also provisions an
ephemeral PostgreSQL 16 test service. The local test role had `NOBYPASSRLS`,
did not own tables, and used app-equivalent test grants. This does not verify
the actual remote Neon application role. Frontend checks cover routes, forms,
auth state, and existing application tests; successful Neon registration and
OTP delivery still require a live sign-up/sign-in test.

The initial Alembic revision creates foreign keys to `neon_auth.user.id` for
patient owners and model registrants. Neon documents this table as the Managed
Better Auth user table, but its live column type and constraints were not
inspectable without a direct database connection. The local PostgreSQL test
uses a UUID ID mock consistent with Neon's current schema examples, but the
actual branch catalog has not been queried. Before migration, inspect it for the user ID
type, schema/table privileges, and existing application objects. The draft
least-privilege role SQL is in `docs/sql/neon-runtime-role-and-grants.sql` and
has not been run. It assumes the app tables have been migrated and a separate
migration/admin role is used. Never import real medical information; use
synthetic records only.

## Current remote preparation checkpoint

- Verified project/branch values: `cool-sea-45624946` / `br-nameless-mode-bs6poznl`.
- Public JWKS GET: successful; one EdDSA key was advertised.
- Auth SDK/client and FastAPI issuer/audience settings: configured locally.
- `/api/v1/health/live`: process liveness check; `/api/v1/health/ready` checks
  database, Auth JWKS reachability, and model separately.
- Database readiness is expected to remain `not_configured` until backend-only
  pooled `DATABASE_URL` is configured. Auth readiness does not prove sign-up.
- Remote migration, role/grant changes, RLS changes, user registration, record
  import, and deployment are not performed in this checkpoint.

## Official references

- [Neon React Managed Better Auth quickstart](https://neon.com/docs/auth/quick-start/react)
- [Neon authentication flow and JWT claims](https://neon.com/docs/auth/authentication-flow)
- [Neon JWT plugin guidance](https://neon-next-pp.vercel.app/docs/auth/guides/plugins/jwt)
- [Neon Auth and Data API SDK reference](https://neon.com/docs/reference/javascript-sdk)
- [Neon IP Allow](https://neon.com/docs/introduction/ip-allow)
- [Neon Private Networking](https://neon.com/docs/guides/neon-private-networking)
