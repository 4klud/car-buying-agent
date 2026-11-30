
import unittest

from unittest.mock import patch

from evaluations.run_live_evaluation import (
    evaluate_case,
)


class TestLiveEvaluation(unittest.TestCase):

    def setUp(self):
        self.case = {
            "id": "EVAL-003",
            "category": "financing",
            "query": "Calculate monthly payment.",
            "expected": {
                "vehicle_price": 24500,
                "down_payment": 5000,
                "apr": 7,
                "months": 60,
            },
        }

    @patch("evaluations.run_live_evaluation.create_agent")
    @patch("evaluations.run_live_evaluation.EvaluationTraceHook")
    def test_runner_includes_tool_traces(
        self,
        mock_hook_class,
        mock_create_agent,
    ):
        mock_hook = mock_hook_class.return_value

        expected_trace = {
            "tool_name": "calculate_payment",
            "arguments": {
                "price": 24500,
                "down_payment": 5000,
                "annual_interest_rate": 7,
                "loan_months": 60,
            },
            "status": "success",
            "duration_seconds": 0.004,
            "result": {},
        }

        mock_hook.get_tool_calls.return_value = [
            expected_trace
        ]

        mock_agent = mock_create_agent.return_value
        mock_agent.return_value = "Monthly payment estimate."

        result = evaluate_case(self.case)

        self.assertEqual(
            result["execution_status"],
            "success",
        )

        self.assertEqual(
            result["tool_calls"],
            [expected_trace],
        )

        mock_create_agent.assert_called_once_with(
            stateless=True,
            additional_hooks=[mock_hook],
        )

        mock_hook.get_tool_calls.assert_called_once()

    @patch("evaluations.run_live_evaluation.create_agent")
    @patch("evaluations.run_live_evaluation.EvaluationTraceHook")
    def test_runner_preserves_traces_on_error(
        self,
        mock_hook_class,
        mock_create_agent,
    ):
        mock_hook = mock_hook_class.return_value

        expected_trace = {
            "tool_name": "calculate_payment",
            "arguments": {},
            "status": "error",
            "duration_seconds": 0.001,
            "result": {},
        }

        mock_hook.get_tool_calls.return_value = [
            expected_trace
        ]

        mock_agent = mock_create_agent.return_value

        mock_agent.side_effect = RuntimeError(
            "Simulated agent failure"
        )

        result = evaluate_case(self.case)

        self.assertEqual(
            result["execution_status"],
            "error",
        )

        self.assertEqual(
            result["error"],
            "Simulated agent failure",
        )

        self.assertEqual(
            result["tool_calls"],
            [expected_trace],
        )


if __name__ == "__main__":
    unittest.main()
