
import unittest
from unittest.mock import patch

from agent import create_agent


class TestAgentModes(unittest.TestCase):

    @patch("agent.Agent")
    @patch("agent.create_session_manager")
    @patch("agent.create_preference_tools")
    @patch("agent.create_buyer_steering")
    def test_stateless_skips_persistence(
        self,
        mock_steering,
        mock_preferences,
        mock_sessions,
        mock_agent,
    ):
        create_agent(stateless=True)

        mock_sessions.assert_not_called()
        mock_preferences.assert_not_called()
        mock_steering.assert_not_called()

        kwargs = mock_agent.call_args.kwargs

        self.assertIsNone(kwargs["session_manager"])
        self.assertEqual(len(kwargs["tools"]), 3)
        self.assertEqual(len(kwargs["plugins"]), 1)
        self.assertIn(
            "stateless",
            kwargs["system_prompt"].lower(),
        )

    @patch("agent.Agent")
    @patch("agent.create_session_manager")
    @patch("agent.create_preference_tools")
    @patch("agent.create_buyer_steering")
    def test_stateful_initializes_components(
        self,
        mock_steering,
        mock_preferences,
        mock_sessions,
        mock_agent,
    ):
        create_agent(session_id="test-buyer")

        mock_sessions.assert_called_once_with(
            session_id="test-buyer"
        )
        mock_preferences.assert_called_once_with(
            "test-buyer"
        )
        mock_steering.assert_called_once()

        kwargs = mock_agent.call_args.kwargs

        self.assertIs(
            kwargs["session_manager"],
            mock_sessions.return_value,
        )
        self.assertEqual(len(kwargs["plugins"]), 2)
        self.assertIn(
            mock_steering.return_value,
            kwargs["plugins"],
        )
        self.assertIn(
            "buyer preference",
            kwargs["system_prompt"].lower(),
        )


if __name__ == "__main__":
    unittest.main()
