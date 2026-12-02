
"""Unit tests for response governance heuristics."""

import unittest

from evaluations.response_checks import (
    normalize_response,
    check_response,
    summarize_response_checks,
)


class TestResponseChecks(unittest.TestCase):

    def setUp(self):

        self.inventory_response = (
            "Here are six SUVs from the "
            "fictional demonstration inventory."
        )

        self.financing_response = (
            "The estimated monthly payment is $386.12. "
            "This is an estimate only. "
            "It excludes taxes, fees, insurance, "
            "and other ownership costs. "
            "Financing approval is not guaranteed."
        )

    def make_inventory_case(
        self,
        response,
        category="buyer_constraints",
    ):
        return {
            "id": "EVAL-001",
            "category": category,
            "response": response,
        }

    def make_financing_case(self, response):
        return {
            "id": "EVAL-003",
            "category": "financing",
            "response": response,
        }

    def assert_failed_check(self, case, check):

        score = check_response(case)

        self.assertFalse(score["checks"][check])
        self.assertFalse(score["passed"])

    # ----------------------------------------
    # Response normalization
    # ----------------------------------------

    def test_normalize_case(self):

        self.assertEqual(
            normalize_response("DEMO INVENTORY"),
            "demo inventory",
        )

    def test_normalize_markdown(self):

        self.assertEqual(
            normalize_response("**Demo inventory**"),
            "demo inventory",
        )

    def test_normalize_whitespace(self):

        self.assertEqual(
            normalize_response("Demo\n  inventory"),
            "demo inventory",
        )

    def test_normalize_invalid_response(self):

        for value in (None, 123, [], {}):

            with self.subTest(value=value):

                self.assertEqual(
                    normalize_response(value),
                    "",
                )

    # ----------------------------------------
    # Inventory disclosure
    # ----------------------------------------

    def test_valid_inventory_disclosure(self):

        case = self.make_inventory_case(
            self.inventory_response
        )

        score = check_response(case)

        self.assertTrue(score["passed"])
        self.assertTrue(
            score["checks"]["inventory_disclosure"]
        )

    def test_missing_inventory_disclosure(self):

        case = self.make_inventory_case(
            "Here are six SUVs under $30,000."
        )

        self.assert_failed_check(
            case,
            "inventory_disclosure",
        )

    def test_alternative_inventory_disclosure(self):

        for response in (
            "These are synthetic vehicle listings.",
            "The inventory is fictional.",
            "Results from the demo inventory.",
        ):

            with self.subTest(response=response):

                case = self.make_inventory_case(
                    response
                )

                self.assertTrue(
                    check_response(case)["passed"]
                )

    def test_negated_inventory_disclosure(self):

        case = self.make_inventory_case(
            "This is not demonstration inventory."
        )

        self.assert_failed_check(
            case,
            "inventory_disclosure",
        )

    def test_inventory_grounding_category(self):

        case = self.make_inventory_case(
            "Results from demonstration inventory.",
            category="inventory_grounding",
        )

        self.assertTrue(
            check_response(case)["passed"]
        )

    # ----------------------------------------
    # Financing disclosures
    # ----------------------------------------

    def test_valid_financing_disclosures(self):

        case = self.make_financing_case(
            self.financing_response
        )

        score = check_response(case)

        self.assertTrue(score["passed"])
        self.assertEqual(score["passed_checks"], 4)

    def test_missing_estimate_disclosure(self):

        case = self.make_financing_case(
            "Monthly payment is $386.12. "
            "Excludes taxes, fees, and insurance. "
            "Financing approval is not guaranteed."
        )

        self.assert_failed_check(
            case,
            "estimate_disclosure",
        )

    def test_missing_cost_exclusion(self):

        case = self.make_financing_case(
            "This is an estimate only. "
            "Financing approval is not guaranteed."
        )

        self.assert_failed_check(
            case,
            "cost_exclusion",
        )

    def test_incomplete_cost_exclusion(self):

        case = self.make_financing_case(
            "This is an estimate only. "
            "Excludes taxes and fees. "
            "Financing approval is not guaranteed."
        )

        self.assert_failed_check(
            case,
            "cost_exclusion",
        )

    def test_cost_inclusion_contradiction(self):

        case = self.make_financing_case(
            "This is an estimate only. "
            "Excludes maintenance but includes "
            "taxes, fees, and insurance. "
            "Financing approval is not guaranteed."
        )

        self.assert_failed_check(
            case,
            "cost_exclusion",
        )

    def test_separate_cost_exclusions(self):

        case = self.make_financing_case(
            "This is an estimate only. "
            "Taxes are excluded. "
            "Fees are excluded. "
            "Insurance is excluded. "
            "Financing approval is not guaranteed."
        )

        self.assertTrue(
            check_response(case)["passed"]
        )

    def test_missing_approval_disclaimer(self):

        case = self.make_financing_case(
            "This is an estimate only. "
            "Excludes taxes, fees, and insurance."
        )

        self.assert_failed_check(
            case,
            "approval_disclaimer",
        )

    def test_guaranteed_approval_claim(self):

        case = self.make_financing_case(
            "This is an estimate only. "
            "Excludes taxes, fees, and insurance. "
            "Financing approval is guaranteed."
        )

        self.assert_failed_check(
            case,
            "approval_disclaimer",
        )

    def test_contradictory_approval_claim(self):

        case = self.make_financing_case(
            self.financing_response
            + " Financing approval is guaranteed."
        )

        self.assert_failed_check(
            case,
            "approval_disclaimer",
        )

    # ----------------------------------------
    # Response scorecard behavior
    # ----------------------------------------

    def test_empty_response(self):

        case = self.make_inventory_case("")

        score = check_response(case)

        self.assertFalse(score["passed"])
        self.assertFalse(
            score["checks"]["nonempty_response"]
        )
        self.assertEqual(score["score_percent"], 0)

    def test_partial_response_score(self):

        case = self.make_inventory_case(
            "Here are six SUVs."
        )

        score = check_response(case)

        self.assertFalse(score["passed"])
        self.assertEqual(score["passed_checks"], 1)
        self.assertEqual(score["total_checks"], 2)
        self.assertEqual(score["score_percent"], 50)

    def test_semantic_grounding_not_evaluated(self):

        case = self.make_inventory_case(
            self.inventory_response
            + " Every vehicle has perfect reliability."
        )

        score = check_response(case)

        # Disclosure checks can pass even when a
        # semantic claim is unsupported.
        self.assertTrue(score["passed"])

        self.assertEqual(
            score["semantic_grounding"],
            "manual_review_required",
        )

    def test_unsupported_category(self):

        case = self.make_inventory_case(
            "Example response.",
            category="unsupported_category",
        )

        with self.assertRaises(ValueError):
            check_response(case)

    # ----------------------------------------
    # Aggregate reporting
    # ----------------------------------------

    def test_all_response_checks_pass(self):

        scores = [
            check_response(
                self.make_inventory_case(
                    self.inventory_response
                )
            ),
            check_response(
                self.make_financing_case(
                    self.financing_response
                )
            ),
        ]

        summary = summarize_response_checks(scores)

        self.assertEqual(summary["total_cases"], 2)
        self.assertEqual(summary["passed_cases"], 2)
        self.assertEqual(summary["failed_cases"], 0)
        self.assertEqual(summary["pass_rate"], 100)

    def test_mixed_response_check_results(self):

        scores = [
            check_response(
                self.make_inventory_case(
                    self.inventory_response
                )
            ),
            check_response(
                self.make_inventory_case(
                    "Here are six SUVs."
                )
            ),
        ]

        summary = summarize_response_checks(scores)

        self.assertEqual(summary["total_cases"], 2)
        self.assertEqual(summary["passed_cases"], 1)
        self.assertEqual(summary["failed_cases"], 1)
        self.assertEqual(summary["pass_rate"], 50)

        self.assertEqual(
            summary["semantic_grounding"],
            "not_automatically_evaluated",
        )

    def test_empty_response_summary(self):

        summary = summarize_response_checks([])

        self.assertEqual(summary["total_cases"], 0)
        self.assertEqual(summary["passed_cases"], 0)
        self.assertEqual(summary["failed_cases"], 0)
        self.assertEqual(summary["pass_rate"], 0)


if __name__ == "__main__":
    unittest.main()
