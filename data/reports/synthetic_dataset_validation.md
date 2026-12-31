# Synthetic Dataset Validation

**Status:** Phase 1 complete — dataset validation passed. No model training was performed.

## Scope and provenance

The approved demonstration target is `MS_Class` (`MS` vs `Non_MS`) using all recorded visits per patient. The source is `data/patient_visits.xlsx`, worksheet `Synthetic Visits`. The workbook explicitly marks the records as synthetic. A search of the working tree and reachable Git history found no synthetic dataset generator; the workbook was added in a single upload commit. Therefore, the label-generation mechanism is **unknown**. No assumptions about the label-generation process are made here.

This dataset supports a technical demonstration only. Its results cannot establish clinical validity, clinical performance, or expected performance on real patient data. The prior suggested split column is not used. The previously evaluated 400-patient partition is not treated as an untouched test set.

## Validation results

| Check | Result |
|---|---:|
| Rows / visits | 8,365 |
| Unique patients | 2,000 |
| Unique visit IDs | 8,365 |
| Patients labelled MS / Non_MS | 1,000 / 1,000 |
| Visits per patient | 2–5 (144 with 2, 361 with 3, 481 with 4, 1,014 with 5) |
| Visit date range | 2019-01-01 to 2024-02-03 |
| Blank or null values | 0 |
| Structural validation issues | 0 |
| `Unknown` / `Not_tested` | Preserved as distinct category values |
| Dataset SHA-256 | `3ec9e4e4a8f99e783cd1357ede1803f7ee0c1d413ab2104415366730cc518e01` |

The validator checks required columns, target values and per-patient target consistency, visit ID and patient/visit-number uniqueness, numeric fields, visit dates, and chronological ordering. It emits summary counts and a file fingerprint without writing patient identifiers or row contents to the report.

Identifiers, target, synthetic marker, suggested split, and raw visit date are excluded from the future model feature list. Visit dates remain available to order the longitudinal sequences.

## Reproduction

From the repository root, using Python 3.12 and the pinned ML environment:

```powershell
.\.venv-ml\Scripts\python.exe -m ml.validate_dataset --report data\audit\synthetic_dataset_validation.json
.\.venv-ml\Scripts\python.exe -m pytest ml\tests data\tests -q
```

The machine-readable output is [`../audit/synthetic_dataset_validation.json`](../audit/synthetic_dataset_validation.json). Validation was run locally against the workbook; CI does not contain or download the ignored workbook.
