# Patient-Level Splits and Preprocessing

**Phase 2 status:** implemented and tested. No model was trained.

## Holdout handling

The exact 400 patients in the previously evaluated holdout were recovered from
the earlier local synthetic split artifact and recorded in
[`../audit/evaluated_400_patient_holdout.json`](../audit/evaluated_400_patient_holdout.json).
The manifest contains synthetic patient IDs, class counts, and the original
workbook SHA-256. The 400 patients (200 MS and 200 Non_MS) are excluded from
development folds. The fold-plan command verifies that manifest against the
current workbook fingerprint and patient labels before splitting.

## Nested stratified CV

Splitting operates on a one-row-per-patient label table. It never sends visit
rows to a splitter. `StratifiedKFold` uses seed 42 and creates five outer folds
over the 1,600 development patients. Each outer fold's 1,280 training patients
are further divided into four inner folds. The immutable plan object is
intended to be created once and shared across model families in later phases.

| Level | Fold | Train patients (MS / Non_MS) | Validation patients (MS / Non_MS) |
|---|---:|---:|---:|
| Outer | 1–5, each | 1,280 (640 / 640) | 320 (160 / 160) |
| Inner within each outer training set | 1–4, each | 960 (480 / 480) | 320 (160 / 160) |

The outer fold membership is disjoint and exhaustive over the development
patients. Each inner fold is disjoint and exhaustive over its corresponding
outer training patients. No holdout patient is in any fold.

## Feature construction and preprocessing

The traditional ML table has exactly one row per patient. Baseline age and sex
are represented once per patient. Temporal numeric fields receive first, last,
mean, minimum, maximum, standard deviation, and last-minus-first summaries.
Temporal categorical fields receive first/last values and visit shares for
`Unknown`, `Not_tested`, `Yes`, `No`, `Positive`, and `Negative`. These are
deterministic summaries; all learned preprocessing is fit separately inside a
training fold.

For sequence models, each patient's visits are sorted by visit number and date.
Temporal numeric and categorical visit fields are transformed independently
from static features. Baseline age and sex are returned in a separate
one-row-per-patient static matrix and are not repeated at each timestep.
Sequences are right-padded to the current dataset maximum of five visits, with
a boolean mask marking real visits. Histories longer than the configured limit
raise an error rather than being truncated.

Numeric features use training-fold median imputation followed by standard
scaling. Categorical features use training-fold most-frequent imputation and
one-hot encoding with unknown-category handling. Literal `Unknown` and
`Not_tested` values remain nonmissing distinct categories. Patient ID, visit
ID, target, synthetic marker, suggested split, and raw visit date are not
predictors. The target is returned separately from prepared feature arrays.

## Reproduce the fold summary

```powershell
.\.venv-ml\Scripts\python.exe -m ml.create_nested_cv_plan --report data\audit\nested_patient_cv_plan.json
.\.venv-ml\Scripts\python.exe -m pytest ml\tests data\tests -q
```

The generated summary is
[`../audit/nested_patient_cv_plan.json`](../audit/nested_patient_cv_plan.json).
It contains counts and a development-patient fingerprint, but no patient IDs.
