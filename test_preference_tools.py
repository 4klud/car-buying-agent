import tempfile
import unittest
from unittest.mock import patch

from buyer_preferences import BuyerPreferenceStore
from preference_tools import create_preference_tools


class TestPreferenceTools(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = BuyerPreferenceStore(self.temp_dir.name)

        self.patcher = patch(
            "preference_tools.BuyerPreferenceStore",
            return_value=self.store,
        )
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.temp_dir.cleanup()

    def test_tools_are_registered(self):
        tools = create_preference_tools("buyer-a")

        self.assertEqual(
            [tool.tool_name for tool in tools],
            [
                "save_buyer_preferences", 
                "get_buyer_preferences", 
                "calculate_saved_financing",
            ],
        )

    def test_session_id_is_not_tool_parameter(self):
        tools = create_preference_tools("buyer-a")

        for tool in tools:
            schema = tool.tool_spec["inputSchema"]["json"]
            self.assertNotIn(
                "session_id",
                schema.get("properties", {}),
            )
    def test_invalid_session_is_rejected(self):
        with self.assertRaises(ValueError):
            create_preference_tools("../buyer-a")

    def test_calculate_saved_financing(self):
        self.store.update(
            "buyer-a",
            down_payment=7000,
            apr=7.0,
            loan_months=60,
        )
        tools = create_preference_tools("buyer-a")

        financing_tool = next(
            tool
            for tool in tools
            if tool.tool_name == "calculate_saved_financing"
        )

        result = financing_tool.__wrapped__(
            vehicle_price=24500
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(
            result["financing"]["monthly_payment"],
            346.52,
        )
        self.assertEqual(
            result["financing"]["total_interest"],
            3291.26,
        )

    def test_saved_financing_missing_preferences(self):
        tools = create_preference_tools("buyer-new")

        financing_tool = next(
            tool
            for tool in tools
            if tool.tool_name == "calculate_saved_financing"
        )

        result = financing_tool.__wrapped__(
            vehicle_price=25000
        )

        self.assertEqual(result["status"], "error")
        self.assertEqual(
            set(result["missing_fields"]),
            {"down_payment", "apr", "loan_months"},
        )

    def test_saved_financing_buyer_isolation(self):
        self.store.update(
            "buyer-a",
            down_payment=7000,
            apr=7.0,
            loan_months=60,
        )

        self.store.update(
            "buyer-b",
            down_payment=3000,
            apr=9.0,
            loan_months=48,
        )

        buyer_a_tools = create_preference_tools("buyer-a")
        buyer_b_tools = create_preference_tools("buyer-b")

        buyer_a_financing = next(
            t for t in buyer_a_tools
            if t.tool_name == "calculate_saved_financing"
        )

        buyer_b_financing = next(
            t for t in buyer_b_tools
            if t.tool_name == "calculate_saved_financing"
        )

        result_a = buyer_a_financing.__wrapped__(
            vehicle_price=24500
        )

        result_b = buyer_b_financing.__wrapped__(
            vehicle_price=24500
        )

        self.assertEqual(result_a["status"], "success")
        self.assertEqual(result_b["status"], "success")

        self.assertEqual(
            result_a["saved_preferences"]["down_payment"],
            7000,
        )

        self.assertEqual(
            result_b["saved_preferences"]["down_payment"],
            3000,
        )

        self.assertNotEqual(
            result_a["financing"]["monthly_payment"],
            result_b["financing"]["monthly_payment"],
        )

if __name__ == "__main__":
    unittest.main()