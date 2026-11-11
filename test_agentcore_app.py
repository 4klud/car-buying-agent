
import unittest
from unittest.mock import patch

from agentcore_app import invoke


class TestAgentCoreApp(unittest.TestCase):

    @patch("agentcore_app.create_agent")
    def test_valid_prompt(self, mock_create_agent):
        mock_agent = mock_create_agent.return_value
        mock_agent.return_value = "Found matching SUVs."

        result = invoke({"prompt": "Find SUVs under $30,000"})

        self.assertEqual(
            result,
            {"result": "Found matching SUVs."}
        )
        mock_create_agent.assert_called_once_with(
            stateless=True
        )
        mock_agent.assert_called_once_with(
            "Find SUVs under $30,000"
        )

    @patch("agentcore_app.create_agent")
    def test_missing_prompt(self, mock_create_agent):
        result = invoke({})

        self.assertEqual(
            result,
            {"error": "A non-empty prompt is required."}
        )
        mock_create_agent.assert_not_called()

    @patch("agentcore_app.create_agent")
    def test_empty_prompt(self, mock_create_agent):
        result = invoke({"prompt": "   "})

        self.assertIn("error", result)
        mock_create_agent.assert_not_called()

    @patch("agentcore_app.create_agent")
    def test_invalid_payload(self, mock_create_agent):
        result = invoke("invalid payload")

        self.assertEqual(
            result,
            {"error": "Payload must be a JSON object."}
        )
        mock_create_agent.assert_not_called()


if __name__ == "__main__":
    unittest.main()
