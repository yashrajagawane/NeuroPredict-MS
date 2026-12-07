"""Tests for source-preserving interim CIS cohort preparation."""

from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "data" / "scripts"))

from audit_public_cis_sources import SOURCES  # noqa: E402
from create_patient_splits import validate_output_path, write_manifest  # noqa: E402
from guarded_model_data import (  # noqa: E402
    ModelDataReadinessError,
    assess_model_readiness,
    build_patient_sequences,
    split_patient_ids,
)
from prepare_interim_cis_datasets import run, source_records  # noqa: E402
from validate_longitudinal_cis_contract import (  # noqa: E402
    OUTCOME_REQUIRED,
    PATIENT_REQUIRED,
    VISIT_REQUIRED,
)

SOURCE_WORKBOOKS_AVAILABLE = all(
    (REPO_ROOT / source.raw_relative_path).is_file() for source in SOURCES
)


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return reader.fieldnames or [], list(reader)


def synthetic_ready_fixture() -> tuple[
    list[dict[str, str]], list[dict[str, str]], list[dict[str, str]]
]:
    """Return unmistakably synthetic in-memory records for utility tests only."""

    patients = []
    visits = []
    outcomes = []
    for index in range(21):
        patient_id = f"TEST-SYNTHETIC-P-{index:03d}"
        patients.append({"patient_id": patient_id})
        visits.extend(
            [
                {
                    "patient_id": patient_id,
                    "visit_id": f"TEST-SYNTHETIC-V-{index:03d}-1",
                    "visit_date": "2020-01-01",
                    "edss": "test-fixture-value",
                },
                {
                    "patient_id": patient_id,
                    "visit_id": f"TEST-SYNTHETIC-V-{index:03d}-2",
                    "visit_date": "2020-06-01",
                    "edss": "test-fixture-value",
                },
            ]
        )
        status = "unknown" if index == 20 else str(index % 2)
        outcomes.append(
            {
                "patient_id": patient_id,
                "index_date": "2020-06-01",
                "prediction_horizon_months": "24",
                "conversion_status": status,
                "conversion_date": "2021-01-01" if status == "1" else "",
                "last_follow_up_date": ("2020-12-01" if status == "unknown" else "2022-07-01"),
                "diagnostic_criteria_version": "TEST-ONLY",
                "outcome_certainty": "TEST-ONLY",
            }
        )
    return patients, visits, outcomes


class PatientSplitUtilityTests(unittest.TestCase):
    def test_sequence_builder_excludes_unknown_and_censored_outcomes(self) -> None:
        patients, visits, outcomes = synthetic_ready_fixture()
        approvals = {
            name: True
            for name in (
                "source_access_approved",
                "baseline_cis_confirmed",
                "label_adjudication_approved",
                "feature_timing_reviewed",
            )
        }
        assessment = assess_model_readiness(patients, visits, outcomes, approvals=approvals)
        sequences = build_patient_sequences(assessment, patients, visits, outcomes, ["edss"])
        self.assertEqual(len(sequences), 20)
        self.assertEqual({sequence["label"] for sequence in sequences}, {"0", "1"})
        self.assertNotIn("TEST-SYNTHETIC-P-020", {sequence["patient_id"] for sequence in sequences})

    def test_manifest_path_cannot_overwrite_inputs_or_enter_tracked_repo(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "repo"
            root.mkdir()
            source = root / "patients.csv"
            source.write_text("patient_id\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must not overwrite"):
                validate_output_path(source, (source,), root)
            with self.assertRaisesRegex(ValueError, "data/secure"):
                validate_output_path(root / "data" / "modeling" / "manifest.csv", (source,), root)
            self.assertEqual(
                validate_output_path(root / "data" / "secure" / "manifest.csv", (source,), root),
                root / "data" / "secure" / "manifest.csv",
            )

    def test_existing_manifest_requires_explicit_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "repo"
            destination = root / "data" / "secure" / "manifest.csv"
            destination.parent.mkdir(parents=True)
            destination.write_text("preserve this\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "already exists"):
                validate_output_path(destination, (), root)
            self.assertEqual(
                validate_output_path(destination, (), root, overwrite=True), destination
            )
            self.assertEqual(destination.read_text(encoding="utf-8"), "preserve this\n")

    def test_manifest_writer_publishes_complete_file_and_preserves_existing_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "manifest.csv"
            rows = [
                {
                    "patient_id": "TEST-ONLY-P-001",
                    "cohort_id": "TEST-ONLY",
                    "split": "train",
                    "seed": "4",
                    "conversion_status": "0",
                }
            ]
            write_manifest(destination, rows, overwrite=False)
            self.assertEqual(
                destination.read_text(encoding="utf-8"),
                "patient_id,cohort_id,split,seed,conversion_status\n"
                "TEST-ONLY-P-001,TEST-ONLY,train,4,0\n",
            )
            with self.assertRaises(FileExistsError):
                write_manifest(destination, [], overwrite=False)
            self.assertIn("TEST-ONLY-P-001", destination.read_text(encoding="utf-8"))
            write_manifest(destination, [], overwrite=True)
            self.assertEqual(
                destination.read_text(encoding="utf-8"),
                "patient_id,cohort_id,split,seed,conversion_status\n",
            )

    def test_split_rejects_nonfinite_or_empty_partition_fractions(self) -> None:
        patients, visits, outcomes = synthetic_ready_fixture()
        approvals = {
            name: True
            for name in (
                "source_access_approved",
                "baseline_cis_confirmed",
                "label_adjudication_approved",
                "feature_timing_reviewed",
            )
        }
        assessment = assess_model_readiness(patients, visits, outcomes, approvals=approvals)
        for train_fraction, validation_fraction in (
            (float("nan"), 0.15),
            (0.7, float("inf")),
            (0.8, 0.2),
        ):
            with self.subTest(train=train_fraction, validation=validation_fraction):
                with self.assertRaises(ValueError):
                    split_patient_ids(
                        assessment,
                        patients,
                        visits,
                        outcomes,
                        seed=9,
                        train_fraction=train_fraction,
                        validation_fraction=validation_fraction,
                    )

    def test_model_operations_refuse_data_changed_after_assessment(self) -> None:
        patients, visits, outcomes = synthetic_ready_fixture()
        approvals = {
            name: True
            for name in (
                "source_access_approved",
                "baseline_cis_confirmed",
                "label_adjudication_approved",
                "feature_timing_reviewed",
            )
        }
        assessment = assess_model_readiness(patients, visits, outcomes, approvals=approvals)
        changed_visits = [dict(row) for row in visits]
        changed_visits[0]["edss"] = "changed-after-review"
        with self.assertRaisesRegex(ModelDataReadinessError, "differ from the assessed"):
            split_patient_ids(assessment, patients, changed_visits, outcomes, seed=8)

    def test_split_is_reproducible_disjoint_and_excludes_uncertain_labels(self) -> None:
        # These explicitly synthetic records exercise code behavior only; they
        # are not a cohort, a split manifest, or model-ready research data.
        patients, visits, outcomes = synthetic_ready_fixture()
        assessment = assess_model_readiness(
            patients,
            visits,
            outcomes,
            approvals={
                "source_access_approved": True,
                "baseline_cis_confirmed": True,
                "label_adjudication_approved": True,
                "feature_timing_reviewed": True,
            },
        )
        self.assertTrue(assessment["ready_for_modeling"])

        first = split_patient_ids(assessment, patients, visits, outcomes, seed=34)
        repeated = split_patient_ids(assessment, patients, visits, outcomes, seed=34)

        self.assertEqual(first, repeated)
        train_ids = set(first["train"])
        validation_ids = set(first["validation"])
        test_ids = set(first["test"])
        self.assertFalse(train_ids & validation_ids)
        self.assertFalse(train_ids & test_ids)
        self.assertFalse(validation_ids & test_ids)

        eligible_ids = {
            outcome["patient_id"]
            for outcome in outcomes
            if outcome["conversion_status"] in {"0", "1"}
        }
        assigned_ids = train_ids | validation_ids | test_ids
        self.assertEqual(assigned_ids, eligible_ids)
        self.assertEqual(len(train_ids) + len(validation_ids) + len(test_ids), 20)
        self.assertNotIn("TEST-SYNTHETIC-P-020", assigned_ids)
        for partition in first.values():
            partition_labels = {
                outcome["conversion_status"]
                for outcome in outcomes
                if outcome["patient_id"] in partition
            }
            self.assertEqual(partition_labels, {"0", "1"})

    def test_stratified_split_refuses_class_too_small_for_three_partitions(self) -> None:
        patients, visits, outcomes = synthetic_ready_fixture()
        for index, outcome in enumerate(outcomes):
            outcome["conversion_status"] = "unknown" if index == 20 else ("1" if index < 2 else "0")
            outcome["conversion_date"] = "2021-01-01" if index < 2 else ""
        approvals = {
            name: True
            for name in (
                "source_access_approved",
                "baseline_cis_confirmed",
                "label_adjudication_approved",
                "feature_timing_reviewed",
            )
        }
        assessment = assess_model_readiness(patients, visits, outcomes, approvals=approvals)
        self.assertTrue(assessment["ready_for_modeling"])
        with self.assertRaisesRegex(ModelDataReadinessError, "each require at least one patient"):
            split_patient_ids(assessment, patients, visits, outcomes, seed=5)


class InterimDatasetPreparationTests(unittest.TestCase):
    @unittest.skipUnless(
        SOURCE_WORKBOOKS_AVAILABLE,
        "requires the local-only source workbooks, which are intentionally not committed",
    )
    def test_interim_outputs_preserve_rows_and_target_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            report = run(REPO_ROOT, output_dir)

            mexican_headers, mexican_rows = read_csv(output_dir / "mexican_interim.csv")
            lithuanian_headers, lithuanian_rows = read_csv(output_dir / "lithuanian_interim.csv")

            self.assertEqual(len(mexican_rows), 273)
            self.assertEqual(len(set(row["source_patient_id"] for row in mexican_rows)), 272)
            self.assertIn("final_edss_source_value", mexican_headers)
            self.assertEqual(
                Counter(row["source_group_code"] for row in mexican_rows),
                {"1": 125, "2": 148},
            )
            self.assertEqual(
                {row["target_validation_status"] for row in mexican_rows},
                {"unverified_group_mapping_no_binary_label_assigned"},
            )

            self.assertEqual(len(lithuanian_rows), 138)
            self.assertEqual(
                Counter(row["final_ms_diagnosis_flag"] for row in lithuanian_rows),
                {"0": 89, "1": 49},
            )
            self.assertEqual(
                {row["target_validation_status"] for row in lithuanian_rows},
                {"documented_final_ms_vs_non_ms_grouping_not_future_conversion_label"},
            )
            self.assertFalse(report["mexican"]["target"]["validated_for_supervised_use"])
            self.assertFalse(report["lithuanian"]["target"]["validated_for_future_prediction"])
            self.assertFalse(report["combined_dataset_created"])
            self.assertFalse((output_dir / "combined_interim.csv").exists())
            self.assertEqual(report["records_excluded"], 0)

    @unittest.skipUnless(
        SOURCE_WORKBOOKS_AVAILABLE,
        "requires the local-only source workbooks, which are intentionally not committed",
    )
    def test_processed_rows_trace_to_original_source_values(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            run(REPO_ROOT, output_dir)
            _, mexican_raw = source_records(REPO_ROOT, 0)
            _, lithuanian_raw = source_records(REPO_ROOT, 1)
            _, mexican_rows = read_csv(output_dir / "mexican_interim.csv")
            _, lithuanian_rows = read_csv(output_dir / "lithuanian_interim.csv")

            for position in (0, len(mexican_raw) // 2, len(mexican_raw) - 1):
                self.assertEqual(
                    mexican_rows[position]["source_patient_id"],
                    str(mexican_raw[position]["Patient"]),
                )
                self.assertEqual(
                    mexican_rows[position]["age_years"],
                    str(mexican_raw[position]["Age (y)"]),
                )
                self.assertEqual(
                    mexican_rows[position]["source_group_code"],
                    str(mexican_raw[position]["group"]),
                )
            for position in (0, len(lithuanian_raw) // 2, len(lithuanian_raw) - 1):
                self.assertEqual(
                    lithuanian_rows[position]["source_patient_id"],
                    str(lithuanian_raw[position]["Nr"]),
                )
                self.assertEqual(
                    lithuanian_rows[position]["age_years"],
                    str(lithuanian_raw[position]["Age"]),
                )
                self.assertEqual(
                    lithuanian_rows[position]["final_ms_diagnosis_flag"],
                    str(lithuanian_raw[position]["MS"]),
                )

    @unittest.skipUnless(
        SOURCE_WORKBOOKS_AVAILABLE,
        "requires the local-only source workbooks, which are intentionally not committed",
    )
    def test_mapping_reports_expose_uncertainty_and_leakage(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            run(REPO_ROOT, output_dir)
            _, mappings = read_csv(output_dir / "source_to_processed_mapping.csv")
            by_processed = {
                (row["source_dataset"], row["processed_column"]): row for row in mappings
            }
            mexican_final_edss = by_processed[("mendeley_8wk5hjx7x2_v1", "final_edss_source_value")]
            self.assertEqual(mexican_final_edss["leakage_risk"], "high_post_outcome_leakage")
            mexican_group = by_processed[("mendeley_8wk5hjx7x2_v1", "source_group_code")]
            self.assertEqual(
                mexican_group["interim_feature_status"],
                "retained_unlabelled_target_candidate",
            )
            lithuanian_target = by_processed[("mendeley_yjfydt34rs_v1", "final_ms_diagnosis_flag")]
            self.assertEqual(
                lithuanian_target["interim_feature_status"],
                "documented_interim_grouping_not_future_target",
            )
            self.assertIn(
                "not a fixed-horizon conversion label",
                lithuanian_target["notes"],
            )

    def test_empty_longitudinal_templates_have_contract_headers(self) -> None:
        template_dir = REPO_ROOT / "data" / "templates"
        template_specs = {
            "patients_template.csv": PATIENT_REQUIRED,
            "visits_template.csv": VISIT_REQUIRED,
            "outcomes_template.csv": OUTCOME_REQUIRED,
        }
        for filename, required in template_specs.items():
            headers, rows = read_csv(template_dir / filename)
            self.assertTrue(required.issubset(headers))
            self.assertEqual(rows, [])

    @unittest.skipUnless(
        SOURCE_WORKBOOKS_AVAILABLE,
        "requires the local-only source workbooks, which are intentionally not committed",
    )
    def test_interim_cohorts_cannot_be_split_or_sequenced(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            run(REPO_ROOT, output_dir)
            _, patients = read_csv(REPO_ROOT / "data" / "templates" / "patients_template.csv")
            _, visits = read_csv(output_dir / "mexican_interim.csv")
            _, outcomes = read_csv(output_dir / "lithuanian_interim.csv")
            assessment = assess_model_readiness(
                patients,
                visits,
                outcomes,
                approvals={
                    name: True
                    for name in (
                        "source_access_approved",
                        "baseline_cis_confirmed",
                        "label_adjudication_approved",
                        "feature_timing_reviewed",
                    )
                },
            )
            self.assertFalse(assessment["ready_for_modeling"])
            with self.assertRaises(ModelDataReadinessError):
                split_patient_ids(assessment, patients, visits, outcomes, seed=7)
            with self.assertRaises(ModelDataReadinessError):
                build_patient_sequences(assessment, patients, visits, outcomes, ["age_years"])

    def test_model_utilities_require_source_approvals(self) -> None:
        patients = [{"patient_id": "P-001"}]
        visits = [
            {"patient_id": "P-001", "visit_id": "V-001", "visit_date": "2020-01-01", "edss": "1"},
            {"patient_id": "P-001", "visit_id": "V-002", "visit_date": "2020-06-01", "edss": "2"},
        ]
        outcomes = [
            {
                "patient_id": "P-001",
                "index_date": "2020-06-01",
                "prediction_horizon_months": "24",
                "conversion_status": "0",
                "conversion_date": "",
                "last_follow_up_date": "2022-07-01",
                "diagnostic_criteria_version": "McDonald 2017",
                "outcome_certainty": "confirmed",
            }
        ]
        assessment = assess_model_readiness(
            patients,
            visits,
            outcomes,
            approvals={"source_access_approved": True},
        )
        self.assertFalse(assessment["ready_for_modeling"])
        with self.assertRaises(ModelDataReadinessError):
            split_patient_ids(assessment, patients, visits, outcomes, seed=7)

    def test_approved_sequence_excludes_post_index_visits_and_patient_ids(self) -> None:
        patients = [{"patient_id": "P-001"}, {"patient_id": "P-002"}]
        visits = [
            {"patient_id": "P-001", "visit_id": "V-001", "visit_date": "2020-01-01", "edss": "1"},
            {"patient_id": "P-001", "visit_id": "V-002", "visit_date": "2020-06-01", "edss": "2"},
            {"patient_id": "P-002", "visit_id": "V-003", "visit_date": "2020-01-01", "edss": "1"},
            {"patient_id": "P-002", "visit_id": "V-004", "visit_date": "2020-06-01", "edss": "2"},
        ]
        outcomes = [
            {
                "patient_id": "P-001",
                "index_date": "2020-06-01",
                "prediction_horizon_months": "24",
                "conversion_status": "0",
                "conversion_date": "",
                "last_follow_up_date": "2022-07-01",
                "diagnostic_criteria_version": "McDonald 2017",
                "outcome_certainty": "confirmed",
            },
            {
                "patient_id": "P-002",
                "index_date": "2020-06-01",
                "prediction_horizon_months": "24",
                "conversion_status": "1",
                "conversion_date": "2021-01-01",
                "last_follow_up_date": "2022-07-01",
                "diagnostic_criteria_version": "McDonald 2017",
                "outcome_certainty": "confirmed",
            },
        ]
        approvals = {
            name: True
            for name in (
                "source_access_approved",
                "baseline_cis_confirmed",
                "label_adjudication_approved",
                "feature_timing_reviewed",
            )
        }
        assessment = assess_model_readiness(patients, visits, outcomes, approvals=approvals)
        self.assertTrue(assessment["ready_for_modeling"])
        sequences = build_patient_sequences(assessment, patients, visits, outcomes, ["edss"])
        self.assertEqual(len(sequences), 2)
        self.assertEqual(len(sequences[0]["visits"]), 2)

        visits_with_post_index_gap = [dict(row) for row in visits]
        visits_with_post_index_gap.append(
            {
                "patient_id": "P-001",
                "visit_id": "V-005",
                "visit_date": "2021-01-01",
                "edss": "",
            }
        )
        post_index_assessment = assess_model_readiness(
            patients, visits_with_post_index_gap, outcomes, approvals=approvals
        )
        post_index_sequences = build_patient_sequences(
            post_index_assessment, patients, visits_with_post_index_gap, outcomes, ["edss"]
        )
        self.assertEqual(len(post_index_sequences[0]["visits"]), 2)

        with self.assertRaises(ValueError):
            build_patient_sequences(assessment, patients, visits, outcomes, ["patient_id"])

        incomplete_visits = [dict(row) for row in visits]
        incomplete_visits[-1]["edss"] = ""
        incomplete_assessment = assess_model_readiness(
            patients, incomplete_visits, outcomes, approvals=approvals
        )
        with self.assertRaisesRegex(ValueError, "Missing feature values"):
            build_patient_sequences(
                incomplete_assessment, patients, incomplete_visits, outcomes, ["edss"]
            )

        partial_visits = [dict(row) for row in visits]
        del partial_visits[-1]["edss"]
        partial_assessment = assess_model_readiness(
            patients, partial_visits, outcomes, approvals=approvals
        )
        with self.assertRaisesRegex(ValueError, "feature columns are absent"):
            build_patient_sequences(
                partial_assessment, patients, partial_visits, outcomes, ["edss"]
            )


if __name__ == "__main__":
    unittest.main()
