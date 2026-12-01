
"""Integration tests for evaluation scoring and reporting."""

import io
import json
import unittest

from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from evaluations import run_live_evaluation as runner


class TestEvaluationIntegration(unittest.TestCase):

    def setUp(self):
        self.case = {
            "id": "EVAL-003",
            "category": "financing",
            "query": (
                "Calculate the monthly payment for a "
                "$24500 vehicle with $5000 down, "
                "7% APR, and 60 months."
            ),
            "expected": {
                "vehicle_price": 24500,
                "down_payment": 5000,
                "apr": 7,
                "months": 60,
            },
        }

    def make_tool_trace(
        self,
        monthly_payment=386.12,
        status="success",
    ):
        """Create controlled financing tool evidence."""

        return {
            "tool_use_id": "integration-tool-001",
            "tool_name": "calculate_payment",
            "arguments": {
                "price": 24500,
                "down_payment": 5000,
                "annual_interest_rate": 7,
                "loan_months": 60,
            },
            "status": status,
            "result": {
                "toolUseId": "integration-tool-001",
                "status": status,
                "content": [
                    {
                        "text": json.dumps({
                            "monthly_payment": monthly_payment,
                            "amount_financed": 19500,
                        })
                    }
                ],
            },
            "duration_seconds": 0.001,
        }

    def execute_mocked_case(
        self,
        monthly_payment=386.12,
        agent_error=False,
    ):
        """Run the actual evaluator with a mocked agent."""

        trace = self.make_tool_trace(
            monthly_payment=monthly_payment,
            status="error" if agent_error else "success",
        )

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
            mock_agent = mock_create_agent.return_value

            mock_trace_hook.return_value.get_tool_calls.return_value = [
                trace
            ]

            if agent_error:
                mock_agent.side_effect = RuntimeError(
                    "Simulated execution failure"
                )
            else:
                mock_agent.return_value = (
                    "Estimated monthly payment: "
                    f"${monthly_payment:.2f}. "
                    "This is an estimate only. "
                    "It excludes taxes, fees, insurance, "
                    "and other ownership costs. "
                    "Financing approval is not guaranteed."
                )

            result = runner.evaluate_case(self.case)

        return result, output.getvalue()

    def execute_mocked_cli(
        self,
        monthly_payment=386.12,
        agent_error=False,
    ):
        """Execute the CLI without contacting Bedrock."""

        trace = self.make_tool_trace(
            monthly_payment=monthly_payment,
            status="error" if agent_error else "success",
        )

        with TemporaryDirectory() as directory:

            report_dir = Path(directory)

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
                    ["run_live_evaluation.py"],
                ),
                redirect_stdout(io.StringIO()),
            ):
                mock_agent = mock_create_agent.return_value

                mock_trace_hook.return_value.get_tool_calls.return_value = [
                    trace
                ]

                if agent_error:
                    mock_agent.side_effect = RuntimeError(
                        "Simulated execution failure"
                    )
                else:
                    mock_agent.return_value = (
                        "Estimated monthly payment: "
                        f"${monthly_payment:.2f}. "
                        "This is an estimate only. "
                        "It excludes taxes, fees, insurance, "
                        "and other ownership costs. "
                        "Financing approval is not guaranteed."
                    )

                exit_code = runner.main()

            reports = list(
                report_dir.glob("live_evaluation_*.json")
            )

            self.assertEqual(len(reports), 1)

            report = json.loads(
                reports[0].read_text(encoding="utf-8")
            )

        return exit_code, report

    # ----------------------------------------
    # Scoring integration
    # ----------------------------------------

    def test_successful_evaluation_score(self):
        result, _ = self.execute_mocked_case()

        self.assertEqual(
            result["execution_status"],
            "success",
        )

        score = result["evaluation_score"]

        self.assertTrue(score["passed"])
        self.assertEqual(score["passed_checks"], 7)
        self.assertEqual(score["total_checks"], 7)
        self.assertEqual(score["score_percent"], 100)

    def test_failed_evaluation_score(self):
        result, _ = self.execute_mocked_case(
            monthly_payment=500,
        )

        self.assertEqual(
            result["execution_status"],
            "success",
        )

        score = result["evaluation_score"]

        self.assertFalse(score["passed"])

        self.assertFalse(
            score["checks"]["financial_accuracy"]
        )

    # ----------------------------------------
    # Console reporting
    # ----------------------------------------

    def test_scorecard_console_output(self):
        _, output = self.execute_mocked_case()

        self.assertIn(
            "DETERMINISTIC QUALITY SCORE",
            output,
        )

        self.assertIn("Result: PASS", output)
        self.assertIn("Checks passed: 7/7", output)

        self.assertIn(
            "[PASS] financial_accuracy",
            output,
        )

        self.assertIn(
            "Response quality: not_evaluated",
            output,
        )

    # ----------------------------------------
    # JSON reporting
    # ----------------------------------------

    def test_json_quality_summary(self):
        valid_result, _ = self.execute_mocked_case()

        invalid_result, _ = self.execute_mocked_case(
            monthly_payment=500,
        )

        with TemporaryDirectory() as directory:

            with patch.object(
                runner,
                "REPORT_DIR",
                Path(directory),
            ):
                report_path, execution, quality = (
                    runner.save_report([
                        valid_result,
                        invalid_result,
                    ])
                )

            report = json.loads(
                report_path.read_text(encoding="utf-8")
            )

        self.assertEqual(execution["total_cases"], 2)

        self.assertEqual(
            execution["successful_executions"],
            2,
        )

        self.assertEqual(
            execution["execution_success_rate"],
            100,
        )

        self.assertEqual(quality["passed_cases"], 1)
        self.assertEqual(quality["failed_cases"], 1)
        self.assertEqual(quality["pass_rate"], 50)

        self.assertEqual(
            report["quality_summary"],
            quality,
        )

    def test_individual_score_persistence(self):
        result, _ = self.execute_mocked_case()

        with TemporaryDirectory() as directory:

            with patch.object(
                runner,
                "REPORT_DIR",
                Path(directory),
            ):
                report_path, _, _ = runner.save_report(
                    [result]
                )

            report = json.loads(
                report_path.read_text(encoding="utf-8")
            )

        saved_result = report["results"][0]

        self.assertEqual(
            saved_result["evaluation_score"],
            result["evaluation_score"],
        )

        self.assertEqual(
            saved_result["tool_calls"],
            result["tool_calls"],
        )

        self.assertEqual(
            saved_result["evaluation_score"]["response_quality"],
            "not_evaluated",
        )

    # ----------------------------------------
    # CLI quality gate
    # ----------------------------------------

    def test_successful_cli_exit_code(self):
        exit_code, report = self.execute_mocked_cli()

        self.assertEqual(exit_code, 0)

        self.assertEqual(
            report["summary"]["failed_executions"],
            0,
        )

        self.assertEqual(
            report["quality_summary"]["failed_cases"],
            0,
        )

    def test_quality_failure_exit_code(self):
        exit_code, report = self.execute_mocked_cli(
            monthly_payment=500,
        )

        self.assertEqual(exit_code, 1)

        self.assertEqual(
            report["summary"]["failed_executions"],
            0,
        )

        self.assertEqual(
            report["quality_summary"]["failed_cases"],
            1,
        )

    def test_execution_failure_exit_code(self):
        exit_code, report = self.execute_mocked_cli(
            agent_error=True,
        )

        self.assertEqual(exit_code, 1)

        self.assertEqual(
            report["summary"]["failed_executions"],
            1,
        )

        self.assertEqual(
            report["quality_summary"]["failed_cases"],
            1,
        )


if __name__ == "__main__":
    unittest.main()
