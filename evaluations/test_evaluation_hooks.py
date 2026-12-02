
import unittest

from types import SimpleNamespace
from unittest.mock import Mock

from strands.hooks import (
    BeforeToolCallEvent,
    AfterToolCallEvent,
)

from evaluations.evaluation_hooks import (
    EvaluationTraceHook,
)


class TestEvaluationTraceHook(unittest.TestCase):

    def setUp(self):
        self.hook = EvaluationTraceHook()

        self.tool_use = {
            "toolUseId": "test-tool-001",
            "name": "calculate_payment",
            "input": {
                "price": 24500,
                "down_payment": 5000,
                "annual_interest_rate": 7,
                "loan_months": 60,
            },
        }

    def start_tool(self):
        event = SimpleNamespace(
            tool_use=self.tool_use,
        )

        self.hook.before_tool(event)

    def finish_tool(self, result):
        event = SimpleNamespace(
            tool_use=self.tool_use,
            result=result,
        )

        self.hook.after_tool(event)

    def test_register_hooks(self):
        registry = Mock()

        self.hook.register_hooks(registry)

        registry.add_callback.assert_any_call(
            BeforeToolCallEvent,
            self.hook.before_tool,
        )

        registry.add_callback.assert_any_call(
            AfterToolCallEvent,
            self.hook.after_tool,
        )

    def test_capture_tool_arguments(self):
        self.start_tool()

        trace = self.hook.get_tool_calls()[0]

        self.assertEqual(
            trace["tool_name"],
            "calculate_payment",
        )

        self.assertEqual(
            trace["arguments"],
            self.tool_use["input"],
        )

        self.assertEqual(
            trace["status"],
            "pending",
        )

    def test_capture_successful_result(self):
        self.start_tool()

        result = {
            "status": "success",
            "content": [
                {
                    "json": {
                        "monthly_payment": 386.12
                    }
                }
            ],
        }

        self.finish_tool(result)

        trace = self.hook.get_tool_calls()[0]

        self.assertEqual(
            trace["status"],
            "success",
        )

        self.assertEqual(
            trace["result"],
            result,
        )

        self.assertGreaterEqual(
            trace["duration_seconds"],
            0,
        )

    def test_capture_tool_error(self):
        self.start_tool()

        self.finish_tool(
            {
                "status": "error",
                "content": [
                    {"text": "Invalid input"}
                ],
            }
        )

        trace = self.hook.get_tool_calls()[0]

        self.assertEqual(
            trace["status"],
            "error",
        )

    def test_capture_exception(self):
        self.start_tool()

        self.finish_tool(
            RuntimeError("Tool execution failed")
        )

        trace = self.hook.get_tool_calls()[0]

        self.assertEqual(
            trace["status"],
            "error",
        )

        self.assertEqual(
            trace["result"]["error"],
            "Tool execution failed",
        )

    def test_trace_isolation(self):
        self.start_tool()

        traces = self.hook.get_tool_calls()

        traces[0]["arguments"]["price"] = 1

        original = self.hook.get_tool_calls()[0]

        self.assertEqual(
            original["arguments"]["price"],
            24500,
        )

    def test_unmatched_completion(self):
        self.finish_tool(
            {"status": "success"}
        )

        self.assertEqual(
            self.hook.get_tool_calls(),
            [],
        )


if __name__ == "__main__":
    unittest.main()
