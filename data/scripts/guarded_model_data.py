"""Guarded utilities for an approved longitudinal CIS-to-MS cohort.

These functions operate in memory and write no datasets. Every modeling
operation requires both a passing structural contract and explicit source-
level approval flags. They cannot turn interim public extracts into training
data.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from collections import defaultdict
from datetime import datetime
from typing import Any, Sequence

from validate_longitudinal_cis_contract import parse_date, validate


class ModelDataReadinessError(ValueError):
    """Raised when data do not meet the approved longitudinal model contract."""


def _fingerprint(rows: list[dict[str, str]]) -> str:
    serialized = json.dumps(rows, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _require_same_assessed_data(
    assessment: dict[str, Any],
    patients: list[dict[str, str]],
    visits: list[dict[str, str]],
    outcomes: list[dict[str, str]],
) -> None:
    expected = assessment.get("data_fingerprints", {})
    actual = {
        "patients": _fingerprint(patients),
        "visits": _fingerprint(visits),
        "outcomes": _fingerprint(outcomes),
    }
    if actual != expected:
        raise ModelDataReadinessError(
            "Model-data operation refused; inputs differ from the assessed patient, visit, or outcome records."
        )


REQUIRED_APPROVALS = (
    "source_access_approved",
    "baseline_cis_confirmed",
    "label_adjudication_approved",
    "feature_timing_reviewed",
)


def assess_model_readiness(
    patients: list[dict[str, str]],
    visits: list[dict[str, str]],
    outcomes: list[dict[str, str]],
    *,
    approvals: dict[str, bool],
) -> dict[str, Any]:
    """Combine contract validation with required source/clinical approvals."""

    contract = validate(patients, visits, outcomes)
    missing_approvals = [name for name in REQUIRED_APPROVALS if approvals.get(name) is not True]
    temporal_issues: list[dict[str, Any]] = []

    if contract["ready_for_modeling"]:
        indexes = {row["patient_id"].strip(): parse_date(row["index_date"]) for row in outcomes}
        visit_dates: dict[str, list[datetime]] = defaultdict(list)
        for row in visits:
            patient_id = row["patient_id"].strip()
            try:
                date = parse_date(row["visit_date"])
            except (TypeError, ValueError):
                continue
            if patient_id in indexes:
                if date <= indexes[patient_id]:
                    visit_dates[patient_id].append(date)
        too_short = [patient_id for patient_id in indexes if len(visit_dates[patient_id]) < 2]
        for patient_id in too_short:
            temporal_issues.append(
                {
                    "severity": "critical",
                    "check": "minimum_pre_index_history",
                    "patient_id": patient_id,
                    "message": "At least two genuine dated visits on or before index are required.",
                }
            )

    ready = contract["ready_for_modeling"] and not missing_approvals and not temporal_issues
    return {
        "ready_for_modeling": ready,
        "contract_validation": contract,
        "missing_approvals": missing_approvals,
        "temporal_issues": temporal_issues,
        "data_fingerprints": {
            "patients": _fingerprint(patients),
            "visits": _fingerprint(visits),
            "outcomes": _fingerprint(outcomes),
        },
    }


def require_model_ready(assessment: dict[str, Any]) -> None:
    """Raise with actionable reasons unless the approved gate has passed."""

    if assessment.get("ready_for_modeling") is True:
        return
    reasons = list(assessment.get("missing_approvals", []))
    reasons.extend(issue["check"] for issue in assessment.get("temporal_issues", []))
    reasons.extend(
        issue.get("check", "contract_validation")
        for issue in assessment.get("contract_validation", {}).get("issues", [])
    )
    raise ModelDataReadinessError(
        "Model-data operation refused; cohort readiness requirements failed: "
        + (", ".join(sorted(set(reasons))) or "readiness not established")
    )


def split_patient_ids(
    assessment: dict[str, Any],
    patients: list[dict[str, str]],
    visits: list[dict[str, str]],
    outcomes: list[dict[str, str]],
    *,
    seed: int,
    train_fraction: float = 0.70,
    validation_fraction: float = 0.15,
) -> dict[str, list[str]]:
    """Create an in-memory patient-level split after the approval gate passes."""

    require_model_ready(assessment)
    _require_same_assessed_data(assessment, patients, visits, outcomes)
    if not math.isfinite(train_fraction) or not math.isfinite(validation_fraction):
        raise ValueError("Train and validation fractions must be finite numbers.")
    test_fraction = 1.0 - train_fraction - validation_fraction
    if min(train_fraction, validation_fraction, test_fraction) <= 0:
        raise ValueError("Train, validation, and test fractions must all be positive.")
    if abs(train_fraction + validation_fraction + test_fraction - 1.0) > 1e-9:
        raise ValueError("Split fractions must sum to 1.")

    fractions = (train_fraction, validation_fraction, test_fraction)
    labels = {
        row["patient_id"].strip(): row["conversion_status"].strip()
        for row in outcomes
        if row["conversion_status"].strip() in {"0", "1"}
    }
    by_class = {
        label: sorted(patient_id for patient_id, value in labels.items() if value == label)
        for label in ("0", "1")
    }
    too_small = {label: len(ids) for label, ids in by_class.items() if len(ids) < 3}
    if too_small:
        details = ", ".join(f"Class {label}: {count}" for label, count in too_small.items())
        raise ModelDataReadinessError(
            "Patient split refused; stratified train, validation, and test partitions "
            f"each require at least one patient per class ({details})."
        )

    splits = {name: [] for name in ("train", "validation", "test")}
    rng = random.Random(seed)
    for label_ids in by_class.values():
        rng.shuffle(label_ids)
        raw_counts = [len(label_ids) * fraction for fraction in fractions]
        counts = [int(value) for value in raw_counts]
        for index in range(len(counts)):
            if counts[index] == 0:
                donor = max(
                    (candidate for candidate, count in enumerate(counts) if count > 1),
                    key=lambda candidate: counts[candidate] - raw_counts[candidate],
                    default=None,
                )
                if donor is None:
                    raise ModelDataReadinessError(
                        "Could not allocate every class to all partitions."
                    )
                counts[donor] -= 1
                counts[index] = 1
        remainder = len(label_ids) - sum(counts)
        remainder_order = sorted(
            range(len(counts)),
            key=lambda index: raw_counts[index] - int(raw_counts[index]),
            reverse=True,
        )
        for index in remainder_order[:remainder]:
            counts[index] += 1

        start = 0
        for name, count in zip(splits, counts, strict=True):
            splits[name].extend(label_ids[start : start + count])
            start += count
    for patient_ids in splits.values():
        rng.shuffle(patient_ids)
    return splits


def build_patient_sequences(
    assessment: dict[str, Any],
    patients: list[dict[str, str]],
    visits: list[dict[str, str]],
    outcomes: list[dict[str, str]],
    feature_columns: Sequence[str],
) -> list[dict[str, Any]]:
    """Build genuine pre-index visit sequences in memory after approval."""

    require_model_ready(assessment)
    _require_same_assessed_data(assessment, patients, visits, outcomes)
    if not feature_columns:
        raise ValueError("At least one reviewed feature column is required.")
    normalized_features = [column.strip() for column in feature_columns if isinstance(column, str)]
    if len(normalized_features) != len(feature_columns) or any(
        not column for column in normalized_features
    ):
        raise ValueError("Feature column names must be nonblank strings.")
    if len(set(normalized_features)) != len(normalized_features):
        raise ValueError("Feature column names must be unique.")
    forbidden = {
        "patient_id",
        "visit_id",
        "visit_date",
        "index_date",
        "conversion_date",
        "conversion_status",
        "final_diagnosis",
        "final_ms_diagnosis_flag",
        "last_follow_up_date",
        "prediction_horizon_months",
        "diagnostic_criteria_version",
        "outcome_certainty",
    }
    forbidden_selected = sorted({column.lower() for column in normalized_features} & forbidden)
    if forbidden_selected:
        raise ValueError(
            "Identifier, timestamp, and outcome fields cannot be sequence features: "
            + ", ".join(forbidden_selected)
        )

    eligible_outcomes = [row for row in outcomes if row["conversion_status"].strip() in {"0", "1"}]
    indexes = {
        row["patient_id"].strip(): parse_date(row["index_date"]) for row in eligible_outcomes
    }
    labels = {
        row["patient_id"].strip(): row["conversion_status"].strip() for row in eligible_outcomes
    }
    eligible_visits: list[tuple[dict[str, str], datetime]] = []
    for row in visits:
        patient_id = row["patient_id"].strip()
        if patient_id not in indexes:
            continue
        visit_date = parse_date(row["visit_date"])
        if visit_date <= indexes[patient_id]:
            eligible_visits.append((row, visit_date))
    missing = sorted(
        column
        for column in normalized_features
        if any(column not in row for row, _ in eligible_visits)
    )
    if missing:
        raise ValueError(f"Visit feature columns are absent: {', '.join(missing)}")
    missing_values = sorted(
        {
            column
            for row, _ in eligible_visits
            for column in normalized_features
            if not isinstance(row.get(column), str) or not row[column].strip()
        }
    )
    if missing_values:
        raise ValueError(
            "Missing feature values require a separately reviewed training-only preprocessing policy: "
            + ", ".join(missing_values)
        )

    by_patient: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row, date in eligible_visits:
        patient_id = row["patient_id"].strip()
        by_patient[patient_id].append(
            {
                "visit_date": date,
                "features": {column: row[column] for column in normalized_features},
            }
        )

    sequences = []
    for patient_id in sorted(indexes):
        ordered = sorted(by_patient[patient_id], key=lambda row: row["visit_date"])
        sequences.append(
            {
                "patient_id": patient_id,
                "visits": ordered,
                "label": labels[patient_id],
            }
        )
    return sequences
