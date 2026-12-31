"""Create a summary report for the reproducible nested patient CV plan."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ml.splits import build_nested_patient_cv, load_evaluated_holdout_manifest, nested_cv_summary
from ml.validation import load_and_validate_workbook

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = REPOSITORY_ROOT / "data" / "patient_visits.xlsx"
DEFAULT_HOLDOUT = REPOSITORY_ROOT / "data" / "audit" / "evaluated_400_patient_holdout.json"
DEFAULT_REPORT = REPOSITORY_ROOT / "data" / "audit" / "nested_patient_cv_plan.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--holdout-manifest", type=Path, default=DEFAULT_HOLDOUT)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    visits, _ = load_and_validate_workbook(args.dataset)
    excluded = load_evaluated_holdout_manifest(
        args.holdout_manifest, visits, dataset_path=args.dataset
    )
    plan = build_nested_patient_cv(visits, excluded_patient_ids=excluded, seed=args.seed)
    report = nested_cv_summary(plan)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
