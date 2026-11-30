"""Create a patient-level split manifest only for an approved cohort."""

from __future__ import annotations

import argparse
import csv
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from guarded_model_data import assess_model_readiness, require_model_ready, split_patient_ids
from validate_longitudinal_cis_contract import read_csv


def validate_output_path(
    output: Path,
    input_paths: tuple[Path, ...],
    repo_root: Path,
    *,
    overwrite: bool = False,
) -> Path:
    """Prevent output from replacing source tables or entering tracked repo paths."""

    resolved_output = output.resolve()
    resolved_inputs = {path.resolve() for path in input_paths}
    if resolved_output in resolved_inputs:
        raise ValueError("Split manifest output must not overwrite a source CSV.")
    try:
        repository_relative = resolved_output.relative_to(repo_root.resolve())
    except ValueError:
        repository_relative = None
    if repository_relative is not None and repository_relative.parts[:2] != ("data", "secure"):
        raise ValueError(
            "Patient-level split manifests inside the repository must be saved under data/secure/."
        )
    if resolved_output.exists():
        if not resolved_output.is_file():
            raise ValueError("Split manifest output path exists and is not a file.")
        if not overwrite:
            raise ValueError(
                "Split manifest already exists; pass --overwrite to replace it deliberately."
            )
    return resolved_output


def write_manifest(path: Path, rows: list[dict[str, str]], *, overwrite: bool) -> None:
    """Write a manifest through a same-directory temporary file and atomic publish."""

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with NamedTemporaryFile(
            "w",
            newline="",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            writer = csv.DictWriter(
                handle, fieldnames=("patient_id", "cohort_id", "split", "seed", "conversion_status")
            )
            writer.writeheader()
            writer.writerows(rows)
            handle.flush()
            os.fsync(handle.fileno())
        if overwrite:
            os.replace(temporary_path, path)
        else:
            os.link(temporary_path, path)
            temporary_path.unlink()
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for table in ("patients", "visits", "outcomes"):
        parser.add_argument(f"--{table}", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--cohort-id", required=True)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--train-fraction", type=float, default=0.70)
    parser.add_argument("--validation-fraction", type=float, default=0.15)
    parser.add_argument(
        "--overwrite", action="store_true", help="Replace an existing manifest deliberately."
    )
    for approval in (
        "source-access-approved",
        "baseline-cis-confirmed",
        "label-adjudication-approved",
        "feature-timing-reviewed",
    ):
        parser.add_argument(f"--{approval}", action="store_true")
    args = parser.parse_args()
    input_paths = (args.patients, args.visits, args.outcomes)
    try:
        output_path = validate_output_path(
            args.output,
            input_paths,
            Path(__file__).resolve().parents[2],
            overwrite=args.overwrite,
        )
    except ValueError as error:
        parser.error(str(error))
    patients, visits, outcomes = (
        read_csv(args.patients),
        read_csv(args.visits),
        read_csv(args.outcomes),
    )
    approvals = {
        "source_access_approved": args.source_access_approved,
        "baseline_cis_confirmed": args.baseline_cis_confirmed,
        "label_adjudication_approved": args.label_adjudication_approved,
        "feature_timing_reviewed": args.feature_timing_reviewed,
    }
    assessment = assess_model_readiness(patients, visits, outcomes, approvals=approvals)
    require_model_ready(assessment)
    splits = split_patient_ids(
        assessment,
        patients,
        visits,
        outcomes,
        seed=args.seed,
        train_fraction=args.train_fraction,
        validation_fraction=args.validation_fraction,
    )
    labels = {row["patient_id"].strip(): row["conversion_status"].strip() for row in outcomes}
    manifest_rows = [
        {
            "patient_id": patient_id,
            "cohort_id": args.cohort_id,
            "split": split,
            "seed": str(args.seed),
            "conversion_status": labels[patient_id],
        }
        for split, patient_ids in splits.items()
        for patient_id in patient_ids
    ]
    write_manifest(output_path, manifest_rows, overwrite=args.overwrite)
    return 0


if __name__ == "__main__":
    sys.exit(main())
