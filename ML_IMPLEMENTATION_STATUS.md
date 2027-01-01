# ML Implementation Status

This status tracks the project owner's approved ML implementation sequence. It supersedes contradictory earlier CIS-to-MS instructions for active ML work. The demonstration uses synthetic data and is not clinical validation.

| Phase | Status | Evidence |
|---|---|---|
| 1. Environment setup and dataset validation | Complete | Python 3.12 pinned environment; structural validator, report, and automated tests. |
| 2. Patient-level splitting and preprocessing | Complete | Five outer and four inner stratified folds over 1,600 development patients; training-fold-only preprocessing; patient summaries and masked sequences. |
| 3. Model architecture implementation | Complete | Four traditional and three recurrent factories with shared probability interfaces and dummy-data serialization/inference tests. |
| 4. Model training and comparison | Complete | Seven models compared with five outer × four inner patient folds; previously evaluated 400 patients excluded; report and plots generated. |
| 5. Final model training, serialization, and backend integration | Complete | Provisional LSTM trained on 1,600 development patients; checksummed model, preprocessing, and metadata bundle plus research-only FastAPI endpoint. |
| 6. Frontend integration | Complete | `frontend/src/features/prediction/` calls the FastAPI route; input validation, pending/error/success states, and research limitations are documented. The project owner reviewed the running page; automated browser verification and screenshots remain unavailable in this environment. |
| 7. Automated tests and documentation | Complete | Full Python data/backend/ML suite, frontend tests, lint, type checks, contrast checks, and production build pass locally. CI installs the three lock files in sequence. The current GitHub workflow has not been run remotely. |

The application demonstrates synthetic MS vs Non-MS inference only. The original synthetic generator was not found in the working tree or reachable Git history, so the label-generation mechanism is documented as unknown. Model comparisons are internal development results; there is no independent final test or clinical validation. The model bundle must be packaged with a clean checkout.

## Subsequent Neon application integration

The subsequent approved application-integration work does not change ML phases 1–6 or the trained LSTM. Local code now includes Better Auth session UI, FastAPI JWT verification, SQLAlchemy/Alembic, owner-scoped patient/visit CRUD, immutable prediction snapshots, model registry routes/UI, and RLS policies. These remain locally implemented only: no Neon project/branch was created or changed, Managed Auth was not enabled, and the migration was not executed. The RLS integration test is configured for a local PostgreSQL service in CI and skips when that service is unavailable locally. See [Neon integration](docs/neon-integration.md).
