# Database setup reference

Follow [the complete operator guide](SKYDIVE_NEON_EXECUTION_GUIDE.md) in order. Runtime role: neuropredict_ms_app. Direct migration role: neuropredict_ms_owner. PostgreSQL 17.12, existing development branch only.

Schema and RLS source: [initial revision](../migrations/versions/20261231_0001_application_schema.py). Generated review SQL: [initial-schema.sql](sql/initial-schema.sql). Role creation: [02](sql/02-runtime-role.sql); grants: [03](sql/03-runtime-grants.sql); verification: [04](sql/04-verify.sql).

UUID owner FKs reference the actual managed neon_auth.user.id type confirmed by the user. Patient deletion cascades to visits/predictions. Model registry deletion is restricted by history. Prediction input snapshots are JSONB and immutable through runtime privileges and RLS. Model binaries remain outside PostgreSQL. No authentication credentials are duplicated.

The application uses SQLAlchemy/psycopg pooling; migrations use the direct URL with NullPool. Backend request identity is verified from JWT, then set transaction-locally. Credentials must never enter Vite variables. The elevated owner role cannot be used in DATABASE_URL.
