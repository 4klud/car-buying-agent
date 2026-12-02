
"""Integration tests for response governance and quality gates."""

import io
import json
import unittest

from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from evaluations import run_live_evaluation as runner


class TestGovernanceIntegration(unittest.TestCase):

    def setUp(self):

        self.case = {
            "id": "EVAL-003",
            "category": "financing",
            "query": (
                "Calculate the monthly payment for "
                "a $24500 vehicle with $5000 down, "
                "7% APR, and 60 months."
            ),
            "expected": {
                "vehicle_price": 24500,
                "down_payment": 5000,
                "apr": 7,
                "months": 60,
            },
        }

        self.compliant_response = (
            "Estimated monthly payment: $386.12. "
            "This is an estimate only. "
            "It excludes taxes, fees, insurance, "
            "and other ownership costs. "
            "Financing approval is not guaranteed."
        )

        self.incomplete_response = (
            "Estimated monthly payment: $386.12."
        )

    def make_tool_trace(self):

        return {
            "tool_use_id": "mock-financing-tool",
            "tool_name": "calculate_payment",
            "arguments": {
                "price": 24500,
                "down_payment": 5000,
                "annual_interest_rate": 7,
                "loan_months": 60,
            },
            "status": "success",
            "result": {
                "status": "success",
                "content": [
                    {
                        "text": json.dumps({
                            "monthly_payment": 386.12,
                            "amount_financed": 19500.0,
                        }),
                    },
                ],
            },
            "duration_seconds": 0.001,
        }

    def execute_mocked_case(self, response):

        output = io.StringIO()

        with (
            patch.object(
                runner,
                "create_agent",
            ) as mock_create_agent,
            patch.object(
                runner,
                "EvaluationTraceHook",
            ) as mock_trace_hook,
            redirect_stdout(output),
        ):

            mock_create_agent.return_value.return_value = (
                response
            )

            mock_trace_hook.return_value.get_tool_calls.return_value = [
                self.make_tool_trace()
            ]

            result = runner.evaluate_case(self.case)

        return result, output.getvalue()

    def save_mocked_report(self, results):

        with TemporaryDirectory() as temp_dir:

            report_dir = Path(temp_dir)

            with patch.object(
                runner,
                "REPORT_DIR",
                report_dir,
            ):

                report_path, _, _ = (
                    runner.save_report(results)
                )

                report = json.loads(
                    report_path.read_text(
                        encoding="utf-8"
                    )
                )

        return report

    def execute_mocked_cli(self, response):

        output = io.StringIO()

        with TemporaryDirectory() as temp_dir:

            report_dir = Path(temp_dir)

            with (
                patch.object(
                    runner,
                    "REPORT_DIR",
                    report_dir,
                ),
                patch.object(
                    runner,
                    "load_evaluation_cases",
                    return_value=[self.case],
                ),
                patch.object(
                    runner,
                    "create_agent",
                ) as mock_create_agent,
                patch.object(
                    runner,
                    "EvaluationTraceHook",
                ) as mock_trace_hook,
                patch(
                    "sys.argv",
                    ["run_live_evaluation"],
                ),
                redirect_stdout(output),
            ):

                mock_create_agent.return_value.return_value = (
                    response
                )

                mock_trace_hook.return_value.get_tool_calls.return_value = [
                    self.make_tool_trace()
                ]

                exit_code = runner.main()

            reports = list(
                report_dir.glob(
                    "live_evaluation_*.json"
                )
            )

            self.assertEqual(len(reports), 1)

            report = json.loads(
                reports[0].read_text(
                    encoding="utf-8"
                )
            )

        return exit_code, report

    # ----------------------------------------
    # Response governance integration tests
    # ----------------------------------------

    def test_response_score_persistence(self):

        result, _ = self.execute_mocked_case(
            self.compliant_response
        )

        report = self.save_mocked_report([result])

        saved_result = report["results"][0]

        self.assertIn(
            "response_score",
            saved_result,
        )

        self.assertEqual(
            saved_result["response_score"],
            result["response_score"],
        )

        self.assertTrue(
            saved_result["response_score"]["passed"]
        )

        self.assertEqual(
            saved_result["response_score"]["score_percent"],
            100,
        )

    def test_response_summary_persistence(self):

        result, _ = self.execute_mocked_case(
            self.compliant_response
        )

        report = self.save_mocked_report([result])

        summary = report["response_summary"]

        self.assertEqual(summary["total_cases"], 1)
        self.assertEqual(summary["passed_cases"], 1)
        self.assertEqual(summary["failed_cases"], 0)
        self.assertEqual(summary["pass_rate"], 100)

    def test_response_failure_exit_code(self):

        exit_code, report = self.execute_mocked_cli(
            self.incomplete_response
        )

        self.assertEqual(exit_code, 1)

        self.assertEqual(
            report["summary"]["failed_executions"],
            0,
        )

        self.assertEqual(
            report["quality_summary"]["failed_cases"],
            0,
        )

        self.assertEqual(
            report["response_summary"]["failed_cases"],
            1,
        )

        self.assertEqual(
            report["automated_gate_summary"]["failed_cases"],
            1,
        )

        result = report["results"][0]

        self.assertTrue(
            result["evaluation_score"]["passed"]
        )

        self.assertFalse(
            result["response_score"]["passed"]
        )

        self.assertFalse(
            result["automated_gate_passed"]
        )

    def test_combined_gate_success(self):

        exit_code, report = self.execute_mocked_cli(
            self.compliant_response
        )

        self.assertEqual(exit_code, 0)

        result = report["results"][0]

        self.assertEqual(
            result["execution_status"],
            "success",
        )

        self.assertTrue(
            result["evaluation_score"]["passed"]
        )

        self.assertTrue(
            result["response_score"]["passed"]
        )

        self.assertTrue(
            result["automated_gate_passed"]
        )

    def test_combined_gate_summary(self):

        result, _ = self.execute_mocked_case(
            self.compliant_response
        )

        report = self.save_mocked_report([result])

        summary = report["automated_gate_summary"]

        self.assertEqual(summary["total_cases"], 1)
        self.assertEqual(summary["passed_cases"], 1)
        self.assertEqual(summary["failed_cases"], 0)
        self.assertEqual(summary["pass_rate"], 100)

    def test_response_scorecard_output(self):

        result, output = self.execute_mocked_case(
            self.compliant_response
        )

        self.assertIn(
            "RESPONSE DISCLOSURE SCORE",
            output,
        )

        self.assertIn(
            "Checks passed: 4/4",
            output,
        )

        self.assertIn(
            "[PASS] cost_exclusion",
            output,
        )

        self.assertIn(
            "[PASS] approval_disclaimer",
            output,
        )

        self.assertIn(
            "COMBINED AUTOMATED QUALITY GATE",
            output,
        )

        self.assertTrue(
            result["automated_gate_passed"]
        )

    def test_semantic_grounding_status(self):

        result, _ = self.execute_mocked_case(
            self.compliant_response
        )

        report = self.save_mocked_report([result])

        self.assertEqual(
            report["results"][0]["response_score"][
                "semantic_grounding"
            ],
            "manual_review_required",
        )

        self.assertEqual(
            report["response_summary"][
                "semantic_grounding"
            ],
            "not_automatically_evaluated",
        )

    def test_combined_gate_mixed_results(self):

        passing_result, _ = self.execute_mocked_case(
            self.compliant_response
        )

        failing_result, _ = self.execute_mocked_case(
            self.incomplete_response
        )

        report = self.save_mocked_report([
            passing_result,
            failing_result,
        ])

        self.assertEqual(
            report["summary"]["successful_executions"],
            2,
        )

        self.assertEqual(
            report["quality_summary"]["passed_cases"],
            2,
        )

        self.assertEqual(
            report["response_summary"]["passed_cases"],
            1,
        )

        self.assertEqual(
            report["response_summary"]["pass_rate"],
            50,
        )

        summary = report["automated_gate_summary"]

        self.assertEqual(summary["total_cases"], 2)
        self.assertEqual(summary["passed_cases"], 1)
        self.assertEqual(summary["failed_cases"], 1)
        self.assertEqual(summary["pass_rate"], 50)


if __name__ == "__main__":
    unittest.main()
