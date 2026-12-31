"""Run the approved nested patient-level model comparison."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ml.experiment import run_nested_cv_experiment
from ml.splits import build_nested_patient_cv, load_evaluated_holdout_manifest
from ml.validation import load_and_validate_workbook

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = REPOSITORY_ROOT / "data" / "patient_visits.xlsx"
DEFAULT_HOLDOUT = REPOSITORY_ROOT / "data" / "audit" / "evaluated_400_patient_holdout.json"
DEFAULT_OUTPUT = REPOSITORY_ROOT / "data" / "reports" / "phase4_nested_cv"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--holdout-manifest", type=Path, default=DEFAULT_HOLDOUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    visits, dataset_report = load_and_validate_workbook(args.dataset)
    excluded = load_evaluated_holdout_manifest(
        args.holdout_manifest, visits, dataset_path=args.dataset
    )
    plan = build_nested_patient_cv(visits, excluded_patient_ids=excluded, seed=args.seed)
    report = run_nested_cv_experiment(
        visits,
        plan,
        output_dir=args.output_dir,
        dataset_sha256=dataset_report["source_sha256"],
        seed=args.seed,
    )
    print(
        json.dumps(
            {
                "output_dir": str(args.output_dir),
                "recommended_internal_candidate": report["recommendation"],
                "development_patients": report["development_patients"],
                "excluded_previously_evaluated_patients": report[
                    "excluded_previously_evaluated_patients"
                ],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
