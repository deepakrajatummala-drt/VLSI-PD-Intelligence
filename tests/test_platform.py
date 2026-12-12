import sys
import json
import unittest
import copy

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT / "src"))

from validate_data import validate_design
from extract_metrics import extract_metrics
from rule_loader import load_rules
from unified_intelligence import (
    build_unified_intelligence,
    fingerprint
)
from design_readiness import build_readiness
from generate_ai_context import (
    build_ai_context,
    build_prompt
)
from generate_excel_report import build_workbook
from generate_html_dashboard import TEMPLATE


class TestPDPlatform(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.rules = load_rules()
        cls.data = {}
        cls.metrics = {}
        cls.reports = {}
        cls.readiness = {}

        for run in ("run_a", "run_b", "run_c"):

            path = ROOT / "sample_data" / (run + ".json")

            with path.open() as file:
                cls.data[run] = json.load(file)

            cls.metrics[run] = extract_metrics(
                cls.data[run]
            )

            cls.reports[run] = (
                build_unified_intelligence(
                    cls.data[run], cls.rules
                )
            )

            cls.readiness[run] = build_readiness(
                cls.reports[run]
            )

    def assert_invalid(self, data):

        results = validate_design(data)

        self.assertTrue(
            any(
                r["status"] == "FAIL"
                for r in results
            )
        )

    # ==========================================
    # INPUT DATA VALIDATION
    # ==========================================

    def test_01_valid_synthetic_inputs(self):

        for data in self.data.values():

            results = validate_design(data)

            self.assertTrue(
                all(
                    r["status"] == "PASS"
                    for r in results
                )
            )

    def test_02_invalid_data_origin(self):

        data = copy.deepcopy(self.data["run_a"])
        data["data_origin"] = "REAL"

        self.assert_invalid(data)

    def test_03_invalid_density(self):

        data = copy.deepcopy(self.data["run_a"])

        data["area"]["placement_density_percent"] = 110

        self.assert_invalid(data)

    def test_04_negative_cell_count(self):

        data = copy.deepcopy(self.data["run_a"])

        data["area"]["standard_cells"] = -100

        self.assert_invalid(data)

    def test_05_inconsistent_area(self):

        data = copy.deepcopy(self.data["run_a"])

        data["area"]["total_area_um2"] += 1000

        self.assert_invalid(data)

    def test_06_inconsistent_power(self):

        data = copy.deepcopy(self.data["run_a"])

        data["power"]["total_mw"] += 100

        self.assert_invalid(data)

    def test_07_negative_drc_count(self):

        data = copy.deepcopy(self.data["run_a"])

        data["physical"]["router_drc_violations"] = -1

        self.assert_invalid(data)

    def test_08_false_signoff_claim(self):

        data = copy.deepcopy(self.data["run_a"])

        data["verification"][
            "independent_signoff_verified"
        ] = True

        self.assert_invalid(data)

    # ==========================================
    # METRIC EXTRACTION
    # ==========================================

    def test_09_metric_field_count(self):

        for metrics in self.metrics.values():
            self.assertEqual(len(metrics), 49)

    def test_10_frequency_conversion(self):

        self.assertAlmostEqual(
            self.metrics["run_a"]["frequency_mhz"],
            1000.0
        )

    def test_11_slack_conversion(self):

        self.assertAlmostEqual(
            self.metrics["run_c"]["setup_wns_ps"],
            -180.0
        )

    def test_12_macro_area_percentage(self):

        self.assertAlmostEqual(
            self.metrics["run_a"]["macro_area_percent"],
            38.0
        )

    # ==========================================
    # ENGINEERING INTELLIGENCE
    # ==========================================

    def test_13_observation_count(self):

        for report in self.reports.values():

            self.assertEqual(
                report["total_observations"], 11
            )

    def test_14_run_a_severity(self):

        self.assertEqual(
            self.reports["run_a"]["severity_counts"],
            {
                "CRITICAL": 0,
                "HIGH": 0,
                "INFO": 1,
                "PASS": 10
            }
        )

    def test_15_run_b_severity(self):

        self.assertEqual(
            self.reports["run_b"]["severity_counts"],
            {
                "CRITICAL": 0,
                "HIGH": 3,
                "INFO": 1,
                "PASS": 7
            }
        )

    def test_16_run_c_severity(self):

        self.assertEqual(
            self.reports["run_c"]["severity_counts"],
            {
                "CRITICAL": 3,
                "HIGH": 2,
                "INFO": 1,
                "PASS": 5
            }
        )

    def test_17_unique_finding_ids(self):

        for report in self.reports.values():

            ids = [
                x["finding_id"]
                for x in report["observations"]
            ]

            self.assertEqual(
                len(ids), len(set(ids))
            )

    # ==========================================
    # DESIGN READINESS
    # ==========================================

    def test_18_readiness_classification(self):

        expected = {
            "run_a": "SCREENING PASSED",
            "run_b": "OPTIMIZATION REQUIRED",
            "run_c": "CRITICAL ISSUES"
        }

        for run, status in expected.items():

            self.assertEqual(
                self.readiness[run]["readiness_status"],
                status
            )

    def test_19_total_action_count(self):

        total = sum(
            r["total_actions"]
            for r in self.readiness.values()
        )

        self.assertEqual(total, 29)

    def test_20_action_priorities(self):

        self.assertEqual(
            self.readiness["run_c"]["priority_counts"],
            {"P0": 3, "P1": 2, "P2": 7}
        )

    def test_21_signoff_not_verified(self):

        for report in self.readiness.values():

            self.assertEqual(
                report["signoff_status"],
                "NOT VERIFIED"
            )

            self.assertFalse(
                report["tapeout_approval"]
            )

    # ==========================================
    # AI CONTEXT AND SAFETY
    # ==========================================

    def test_22_context_generation(self):

        context = build_ai_context(
            self.reports["run_c"],
            self.readiness["run_c"]
        )

        self.assertEqual(
            len(context["engineering_findings"]), 11
        )

        self.assertEqual(
            len(context["priority_actions"]), 5
        )

    def test_23_no_external_ai_execution(self):

        context = build_ai_context(
            self.reports["run_a"],
            self.readiness["run_a"]
        )

        safety = context["safety_policy"]

        self.assertFalse(safety["external_api_called"])
        self.assertFalse(safety["actual_llm_inference"])
        self.assertFalse(safety["ai_response_generated"])

    def test_24_prompt_preparation(self):

        context = build_ai_context(
            self.reports["run_b"],
            self.readiness["run_b"]
        )

        prompt = build_prompt(context)

        self.assertIn(
            "PROMPT PREPARED, NOT EXECUTED",
            prompt
        )

        self.assertIn(
            "SYNTHETIC DEMONSTRATION ONLY",
            prompt
        )

    # ==========================================
    # REPORT INTEGRATION
    # ==========================================

    def test_25_workbook_structure(self):

        reports = [
            (self.reports[run], self.readiness[run])
            for run in self.reports
        ]

        workbook = build_workbook(reports)

        self.assertEqual(
            len(workbook.sheetnames), 10
        )

        self.assertEqual(
            workbook["Engineering Findings"].max_row - 1,
            33
        )

        self.assertEqual(
            workbook["Optimization Actions"].max_row - 1,
            29
        )

        self.assertEqual(
            len(workbook["Design Comparison"]._charts),
            4
        )

        workbook.close()

    def test_26_html_embedded_data(self):

        payload = [
            {
                "report": self.reports[run],
                "readiness": self.readiness[run]
            }
            for run in self.reports
        ]

        html = TEMPLATE.replace(
            "__DASHBOARD_DATA__",
            json.dumps(payload).replace("<", "\\u003c")
        )

        start = (
            '<script id="dashboard-data" '
            'type="application/json">'
        )

        embedded = html.split(start, 1)[1].split(
            "</script>", 1
        )[0]

        self.assertEqual(
            json.loads(embedded), payload
        )

        self.assertNotIn(
            "__DASHBOARD_DATA__", html
        )

    def test_27_deterministic_results(self):

        first = build_unified_intelligence(
            self.data["run_c"], self.rules
        )

        second = build_unified_intelligence(
            self.data["run_c"], self.rules
        )

        self.assertEqual(
            fingerprint(first),
            fingerprint(second)
        )

    def test_28_provenance_validation(self):

        readiness = copy.deepcopy(
            self.readiness["run_c"]
        )

        readiness["source_report_sha256"] = "invalid"

        with self.assertRaises(ValueError):

            build_ai_context(
                self.reports["run_c"],
                readiness
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
