"""Tests for the non-destructive public-source audit."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "data" / "scripts"))

from audit_public_cis_sources import SOURCES, audit_source, run  # noqa: E402
from validate_longitudinal_cis_contract import add_months, parse_date, validate  # noqa: E402


class PublicSourceAuditTests(unittest.TestCase):
    @unittest.skipUnless(
        all((REPO_ROOT / source.raw_relative_path).is_file() for source in SOURCES),
        "requires the local-only source workbooks, which are intentionally not committed",
    )
    def test_official_workbooks_match_documented_hashes_and_counts(self) -> None:
        mexican = audit_source(REPO_ROOT, SOURCES[0])
        lithuanian = audit_source(REPO_ROOT, SOURCES[1])

        self.assertTrue(mexican["hash_matches_official"])
        self.assertEqual(mexican["source_row_count_with_identifier"], 273)
        self.assertEqual(mexican["identifier"]["unique_non_missing_count"], 272)
        self.assertEqual(mexican["outcome"]["raw_value_counts"], {"1": 125, "2": 148})
        self.assertFalse(mexican["has_patient_linked_repeated_visits"])

        self.assertTrue(lithuanian["hash_matches_official"])
        self.assertEqual(lithuanian["source_row_count_with_identifier"], 138)
        self.assertEqual(lithuanian["outcome"]["raw_value_counts"], {"0": 89, "1": 49})
        self.assertFalse(lithuanian["has_visit_dates"])

    @unittest.skipUnless(
        all((REPO_ROOT / source.raw_relative_path).is_file() for source in SOURCES),
        "requires the local-only source workbooks, which are intentionally not committed",
    )
    def test_audit_outputs_state_no_go_without_fabricating_tables(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            outputs = Path(temp_dir)
            run(REPO_ROOT, outputs)
            manifest = (outputs / "dataset_manifest.json").read_text(encoding="utf-8")
            self.assertIn('"dataset_readiness": "NO_GO"', manifest)
            self.assertTrue((outputs / "missingness_report.csv").is_file())
            self.assertTrue((outputs / "public_candidate_cohort_sizes.svg").is_file())


class LongitudinalContractTests(unittest.TestCase):
    def test_missing_required_field_in_later_row_returns_validation_issue(self) -> None:
        report = validate(
            [{"patient_id": "P-001"}],
            [
                {"patient_id": "P-001", "visit_id": "V-001", "visit_date": "2020-01-01"},
                {"patient_id": "P-001", "visit_id": "V-002"},
            ],
            [],
        )
        required_column_issues = {(issue["table"], issue["check"]) for issue in report["issues"]}
        self.assertIn(("visits", "required_columns"), required_column_issues)
        self.assertFalse(report["ready_for_modeling"])

    def test_unrepresentable_prediction_horizon_is_reported(self) -> None:
        patients = [{"patient_id": "P-001"}, {"patient_id": "P-002"}]
        visits = [
            {"patient_id": patient_id, "visit_id": f"{patient_id}-1", "visit_date": "2020-01-01"}
            for patient_id in ("P-001", "P-002")
        ]
        outcomes = [
            {
                "patient_id": "P-001",
                "index_date": "2020-06-01",
                "prediction_horizon_months": "999999999999",
                "conversion_status": "0",
                "conversion_date": "",
                "last_follow_up_date": "2022-06-01",
                "diagnostic_criteria_version": "TEST-ONLY",
                "outcome_certainty": "TEST-ONLY",
            },
            {
                "patient_id": "P-002",
                "index_date": "2020-06-01",
                "prediction_horizon_months": "24",
                "conversion_status": "1",
                "conversion_date": "2021-01-01",
                "last_follow_up_date": "2022-06-01",
                "diagnostic_criteria_version": "TEST-ONLY",
                "outcome_certainty": "TEST-ONLY",
            },
        ]
        report = validate(patients, visits, outcomes)
        self.assertFalse(report["ready_for_modeling"])
        self.assertIn("outcome_dates_and_horizon", {issue["check"] for issue in report["issues"]})

    def test_calendar_horizon_clamps_leap_day_to_month_end(self) -> None:
        self.assertEqual(add_months(parse_date("2020-02-29"), 12).date().isoformat(), "2021-02-28")

    def test_missing_date_cells_raise_value_error_instead_of_attribute_error(self) -> None:
        for value in (None, "", "   "):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_date(value)

    def test_valid_minimal_contract_passes(self) -> None:
        patients = [{"patient_id": "P-001"}, {"patient_id": "P-002"}]
        visits = [
            {"patient_id": "P-001", "visit_id": "V-001", "visit_date": "2020-01-01"},
            {"patient_id": "P-001", "visit_id": "V-002", "visit_date": "2020-06-01"},
            {"patient_id": "P-002", "visit_id": "V-003", "visit_date": "2020-01-01"},
            {"patient_id": "P-002", "visit_id": "V-004", "visit_date": "2020-06-01"},
        ]
        outcomes = [
            {
                "patient_id": "P-001",
                "index_date": "2020-06-01",
                "prediction_horizon_months": "24",
                "conversion_status": "0",
                "last_follow_up_date": "2022-07-01",
                "diagnostic_criteria_version": "McDonald 2017",
                "outcome_certainty": "confirmed",
                "conversion_date": "",
            },
            {
                "patient_id": "P-002",
                "index_date": "2020-06-01",
                "prediction_horizon_months": "24",
                "conversion_status": "1",
                "conversion_date": "2022-06-01",
                "last_follow_up_date": "2022-06-01",
                "diagnostic_criteria_version": "McDonald 2017",
                "outcome_certainty": "confirmed",
            },
        ]
        report = validate(patients, visits, outcomes)
        self.assertTrue(report["ready_for_modeling"])

    def test_short_follow_up_blocks_class_zero(self) -> None:
        patients = [{"patient_id": "P-001"}]
        visits = [
            {"patient_id": "P-001", "visit_id": "V-001", "visit_date": "2020-01-01"},
            {"patient_id": "P-001", "visit_id": "V-002", "visit_date": "2020-06-01"},
        ]
        outcomes = [
            {
                "patient_id": "P-001",
                "index_date": "2020-06-01",
                "prediction_horizon_months": "24",
                "conversion_status": "0",
                "last_follow_up_date": "2021-01-01",
                "diagnostic_criteria_version": "McDonald 2017",
                "outcome_certainty": "confirmed",
                "conversion_date": "",
            }
        ]
        report = validate(patients, visits, outcomes)
        self.assertFalse(report["ready_for_modeling"])
        self.assertIn(
            "nonconversion_follow_up",
            {issue["check"] for issue in report["issues"]},
        )

    def test_one_visit_blocks_longitudinal_contract(self) -> None:
        patients = [{"patient_id": "P-001"}]
        visits = [
            {"patient_id": "P-001", "visit_id": "V-001", "visit_date": "2020-01-01"},
        ]
        outcomes = [
            {
                "patient_id": "P-001",
                "index_date": "2020-01-01",
                "prediction_horizon_months": "24",
                "conversion_status": "0",
                "last_follow_up_date": "2022-02-01",
                "diagnostic_criteria_version": "McDonald 2017",
                "outcome_certainty": "confirmed",
                "conversion_date": "",
            }
        ]
        report = validate(patients, visits, outcomes)
        self.assertFalse(report["ready_for_modeling"])
        self.assertIn(
            "minimum_history",
            {issue["check"] for issue in report["issues"]},
        )

    def test_class_one_outside_horizon_blocks_contract(self) -> None:
        patients = [{"patient_id": "P-001"}]
        visits = [
            {"patient_id": "P-001", "visit_id": "V-001", "visit_date": "2020-01-01"},
            {"patient_id": "P-001", "visit_id": "V-002", "visit_date": "2020-06-01"},
        ]
        outcomes = [
            {
                "patient_id": "P-001",
                "index_date": "2020-06-01",
                "prediction_horizon_months": "24",
                "conversion_status": "1",
                "conversion_date": "2022-08-01",
                "last_follow_up_date": "2022-08-01",
                "diagnostic_criteria_version": "McDonald 2017",
                "outcome_certainty": "confirmed",
            }
        ]
        report = validate(patients, visits, outcomes)
        self.assertFalse(report["ready_for_modeling"])
        self.assertIn(
            "conversion_date_window",
            {issue["check"] for issue in report["issues"]},
        )

    def test_class_one_on_calendar_horizon_boundary_is_valid(self) -> None:
        patients = [{"patient_id": "P-001"}, {"patient_id": "P-002"}]
        visits = [
            {"patient_id": "P-001", "visit_id": "V-001", "visit_date": "2020-01-01"},
            {"patient_id": "P-001", "visit_id": "V-002", "visit_date": "2020-06-01"},
            {"patient_id": "P-002", "visit_id": "V-003", "visit_date": "2020-01-01"},
            {"patient_id": "P-002", "visit_id": "V-004", "visit_date": "2020-06-01"},
        ]
        outcomes = [
            {
                "patient_id": "P-001",
                "index_date": "2020-06-01",
                "prediction_horizon_months": "24",
                "conversion_status": "1",
                "conversion_date": "2022-06-01",
                "last_follow_up_date": "2022-06-01",
                "diagnostic_criteria_version": "TEST-ONLY",
                "outcome_certainty": "TEST-ONLY",
            },
            {
                "patient_id": "P-002",
                "index_date": "2020-06-01",
                "prediction_horizon_months": "24",
                "conversion_status": "0",
                "conversion_date": "",
                "last_follow_up_date": "2022-06-01",
                "diagnostic_criteria_version": "TEST-ONLY",
                "outcome_certainty": "TEST-ONLY",
            },
        ]
        self.assertTrue(validate(patients, visits, outcomes)["ready_for_modeling"])

    def test_single_class_cohort_is_not_model_ready(self) -> None:
        patients = [{"patient_id": "P-001"}]
        visits = [
            {"patient_id": "P-001", "visit_id": "V-001", "visit_date": "2020-01-01"},
            {"patient_id": "P-001", "visit_id": "V-002", "visit_date": "2020-06-01"},
        ]
        outcomes = [
            {
                "patient_id": "P-001",
                "index_date": "2020-06-01",
                "prediction_horizon_months": "24",
                "conversion_status": "0",
                "last_follow_up_date": "2022-06-01",
                "diagnostic_criteria_version": "TEST-ONLY",
                "outcome_certainty": "TEST-ONLY",
                "conversion_date": "",
            }
        ]
        report = validate(patients, visits, outcomes)
        self.assertFalse(report["ready_for_modeling"])
        self.assertIn("binary_class_coverage", {issue["check"] for issue in report["issues"]})

    def test_nonconversion_label_rejects_a_recorded_conversion_date(self) -> None:
        patients = [{"patient_id": "P-001"}]
        visits = [
            {"patient_id": "P-001", "visit_id": "V-001", "visit_date": "2020-01-01"},
            {"patient_id": "P-001", "visit_id": "V-002", "visit_date": "2020-06-01"},
        ]
        outcomes = [
            {
                "patient_id": "P-001",
                "index_date": "2020-06-01",
                "prediction_horizon_months": "24",
                "conversion_status": "0",
                "conversion_date": "2021-01-01",
                "last_follow_up_date": "2022-06-01",
                "diagnostic_criteria_version": "TEST-ONLY",
                "outcome_certainty": "TEST-ONLY",
            }
        ]
        report = validate(patients, visits, outcomes)
        self.assertFalse(report["ready_for_modeling"])
        self.assertIn("conversion_date_window", {issue["check"] for issue in report["issues"]})


if __name__ == "__main__":
    unittest.main()
