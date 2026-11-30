# Patient Split Report

No train, validation, or test assignments have been created. The current
interim cohorts do not have a validated future-conversion label, dated
longitudinal observations, or a clinically approved prediction index. Creating
assignments for them would imply a supervised dataset that does not exist.

The reusable `scripts/create_patient_splits.py` refuses to write a manifest
unless the normalized tables pass validation and the caller explicitly
confirms approved access, baseline CIS, label adjudication, and feature timing.
It assigns patient IDs, never visit rows, and records cohort ID, split, seed,
and conversion status. Default proportions are 70%/15%/15%; they remain
configurable. Assignment is deterministic and stratified by validated binary
outcome. Each class must contain at least three patients so every partition
can receive at least one patient per class. This minimum only makes the split
allocatable; it does not establish adequate sample size, statistical power, or
scientific feasibility. Unknown and censored outcomes are excluded from split
assignments and model sequences.

For privacy and data integrity, manifests created inside the repository must
be placed under the Git-ignored `data/secure/` directory. The script rejects
paths that overlap an input file and refuses to replace existing output unless
`--overwrite` is explicitly supplied. It publishes the completed CSV
atomically. No imputation, scaling, or model training is performed.

Recommended local manifest path for a future approved cohort:
`data/secure/patient_split_manifest.csv`. No file has been created.
