# Instructions for Coding Agents

> **Historical handoff instructions:** This file belongs to the archived `MS_Prediction_Project_Handoff/` pack. Its enterprise/CIS-to-MS requirements and phase-order directions are superseded for the current synthetic demonstration. Current scope/status is in the root `README.md`, `ML_IMPLEMENTATION_STATUS.md`, and `docs/application_architecture.md`. Continue to preserve applicable data-integrity and non-clinical-use safeguards.

The active ML project is a synthetic technical demonstration classifying MS vs Non-MS with `MS_Class`, using all recorded visits per patient. This scope supersedes the earlier future CIS-to-MS target for current ML work. It is not a clinical diagnostic or treatment system. The React prediction page and FastAPI inference route are implemented for synthetic demonstration; authentication, patient persistence, and clinical workflows are not.

## 1. Mandatory first steps

1. Read the current root `README.md` and `ML_IMPLEMENTATION_STATUS.md`. `PROJECT_MASTER_PLAN.md` is an archived historical roadmap, not the current phase status.
2. Read this handoff pack and inspect actual repository files, data, tests, and Git status before acting.
3. Work on one phase at a time, but continue automatically through eligible phases under the current user authorization. Do not repeat completed phases or skip dependencies. If a phase is externally blocked, document it and continue independent eligible work.
4. Preserve existing work and report discrepancies; do not assume proposed files exist.
5. If an external clinical, data-access, ethics, governance, or supervisor decision blocks a phase, document that blocker and continue with the next independent eligible phase. Do not invent approval or evidence.

## 2. Source of truth and fixed decisions

Priority order:

1. Confirmed user instructions and approvals.
2. Root `PROJECT_MASTER_PLAN.md` for sequencing and phase state.
3. Current handoff requirements and verified data dictionaries/reports.
4. General engineering recommendations, labelled as recommendations.

The active prediction target is `MS_Class` with classes MS and Non_MS. The existing dataset is synthetic and its label-generation mechanism is unknown. Treat results only as a technical demonstration. Do not claim clinical validity or infer how labels were generated.

The approved stack is React, TypeScript, Vite, Tailwind CSS, shadcn/ui, React Router, TanStack Query, React Hook Form, Zod, Recharts, Lucide React; Python 3.12, FastAPI, SQLAlchemy, Alembic, Pydantic; Supabase PostgreSQL, Supabase Auth, PostgreSQL RLS; Pandas, NumPy, scikit-learn, TensorFlow/Keras, Matplotlib, Seaborn; pytest, Git/GitHub, VS Code, and Jupyter Notebook. Do not introduce another frontend framework, backend framework, or primary database without discussing it first.

The web application is a mandatory final deliverable with six modules: (1) doctor authentication/authorization; (2) pseudonymous patient registration and management; (3) chronological patient visit history; (4) approved clinical data management; (5) gated research prediction; and (6) prediction history/results with model-version and audit metadata.

## 3. Data and model integrity

- Use the existing synthetic dataset for the approved demonstration. Do not fabricate, duplicate, or augment records. Clearly label any independently generated test batch as a technical demonstration, not clinical validation.
- Never reuse the previously evaluated 400-patient partition as an untouched test set. Use patient-level nested cross-validation over the 1,600 development patients, with the same patient folds for all models.
- Never use patient or visit identifiers as model features. Do not use conversion dates, final diagnosis, post-index observations, or future follow-up information as predictors.
- Unknown or insufficiently followed outcomes are not Class 0. Do not select a horizon without cohort follow-up evidence and clinical justification.
- Split by patient; fit imputation, scaling, encoding, and feature selection on training patients only.
- Preserve source values and provenance. Do not silently remove, recode, or impute clinical values.
- Preserve chronological visit order and handle variable visit counts through sequence padding and masking where applicable. Fit preprocessing only on each training fold. Keep `Unknown` and `Not_tested` distinct.
- Follow the user's phase gates: complete and test environment/data validation and preprocessing foundations before training; then traditional ML; then RNN/LSTM/Hybrid; then consistent comparison, serialization/inference, backend integration, tests, and documentation.

## 4. Application security and safety

- The UI/API must state: “Research prediction only — not a medical diagnosis. Do not use this result to make treatment decisions.”
- For the synthetic technical demonstration only, expose the prediction route only when the local model and preprocessing artifacts pass integrity and schema checks; label every result as non-clinical. Never enable prediction for real patient data without separate data, governance, and clinical validation approval.
- Use pseudonymous identifiers and least-privilege access. Protect routes and APIs; enforce authorization server-side and with approved PostgreSQL RLS policies.
- Never expose Supabase service-role keys, database credentials, or other secrets to frontend code, Git, logs, prompts, or screenshots.
- Do not upload restricted patient information to external tools or cloud services without explicit data-owner and institutional approval.
- The user requirement for a doctor-facing application does not itself establish clinician approval, authorization to access real records, or hosting permission.

## 5. Engineering and delivery

- Keep dataset preparation, model training, inference, API, persistence, and UI concerns separate. Training is offline; FastAPI serves only a validated, versioned artifact and matching preprocessing.
- Prefer typed, readable, modular code with focused tests. Add validation for data contracts, chronology, leakage, patient-level splits, authorization, API failures, and model compatibility when those phases become eligible.
- Use environment configuration for secrets; pin compatible dependencies when environment work is authorized. Use Alembic for database schema changes.
- At phase end, report changed files, exact checks and results, acceptance criteria, unresolved blockers, and actual implementation status. Commit and push only work that satisfies the phase’s completion criteria; otherwise follow the master-plan approval rules for partial work.
