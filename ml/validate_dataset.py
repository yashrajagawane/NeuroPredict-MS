"""Validate the synthetic demonstration workbook and emit a summary-only report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ml.validation import load_and_validate_workbook


def main() -> int:
    repository_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--workbook",
        type=Path,
        default=repository_root / "data" / "patient_visits.xlsx",
    )
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    _, report = load_and_validate_workbook(args.workbook)
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    print(rendered, end="")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
