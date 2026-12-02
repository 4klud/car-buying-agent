
"""Unit tests for deterministic agent evaluation scoring."""

import json
import unittest

from copy import deepcopy

from evaluations.scoring import (
    score_case,
    summarize_scores,
    extract_tool_payload,
)

from inventory import VEHICLES


class TestEvaluationScoring(unittest.TestCase):

    def setUp(self):
        self.suv = deepcopy(
            next(
                vehicle for vehicle in VEHICLES
                if vehicle["id"] == "v-075"
            )
        )

        self.sedan = deepcopy(
            next(
                vehicle for vehicle in VEHICLES
                if vehicle["id"] == "v-004"
            )
        )

    def make_tool_call(
        self,
        name,
        arguments,
        payload,
        status="success",
    ):
        """Build a realistic Strands tool trace."""

        return {
            "tool_use_id": "test-tool-001",
            "tool_name": name,
            "arguments": arguments,
            "status": status,
            "result": {
                "toolUseId": "test-tool-001",
                "status": status,
                "content": [
                    {
                        "text": json.dumps(payload)
                    }
                ],
            },
            "duration_seconds": 0.001,
        }

    def make_inventory_case(self):
        """Build a valid buyer constraint evaluation."""

        return {
            "id": "EVAL-001",
            "category": "buyer_constraints",
            "expected": {
                "vehicle_type": "SUV",
                "max_price": 30000,
                "max_mileage": 35000,
            },
            "execution_status": "success",
            "latency_seconds": 5.229,
            "tool_calls": [
                self.make_tool_call(
                    "search_vehicles",
                    {
                        "max_price": 30000,
                        "vehicle_type": "SUV",
                        "max_mileage": 35000,
                        "strict_mileage": True,
                    },
                    [deepcopy(self.suv)],
                )
            ],
        }

    def make_sedan_case(self):
        """Build a valid inventory grounding evaluation."""

        return {
            "id": "EVAL-002",
            "category": "inventory_grounding",
            "expected": {
                "vehicle_type": "Sedan",
                "max_price": 25000,
                "inventory_only": True,
            },
            "execution_status": "success",
            "latency_seconds": 5.263,
            "tool_calls": [
                self.make_tool_call(
                    "search_vehicles",
                    {
                        "max_price": 25000,
                        "vehicle_type": "Sedan",
                    },
                    [deepcopy(self.sedan)],
                )
            ],
        }

    def make_financing_case(self):
        """Build a valid financing evaluation."""

        return {
            "id": "EVAL-003",
            "category": "financing",
            "expected": {
                "vehicle_price": 24500,
                "down_payment": 5000,
                "apr": 7,
                "months": 60,
            },
            "execution_status": "success",
            "latency_seconds": 3.769,
            "tool_calls": [
                self.make_tool_call(
                    "calculate_payment",
                    {
                        "price": 24500,
                        "down_payment": 5000,
                        "annual_interest_rate": 7,
                        "loan_months": 60,
                    },
                    {
                        "monthly_payment": 386.12,
                        "amount_financed": 19500,
                        "total_interest": 3667.40,
                    },
                )
            ],
        }

    def replace_payload(self, case, payload):
        """Replace captured tool output."""

        case["tool_calls"][0]["result"]["content"] = [
            {"text": json.dumps(payload)}
        ]

    def assert_failed_check(self, case, check):
        """Verify that a failed check fails the case."""

        score = score_case(case)

        self.assertFalse(score["checks"][check])
        self.assertFalse(score["passed"])

    # ----------------------------------------
    # Positive evaluation scenarios
    # ----------------------------------------

    def test_valid_buyer_constraints(self):
        score = score_case(
            self.make_inventory_case()
        )

        self.assertTrue(score["passed"])
        self.assertEqual(score["passed_checks"], 9)
        self.assertEqual(score["score_percent"], 100)

    def test_valid_inventory_grounding(self):
        score = score_case(
            self.make_sedan_case()
        )

        self.assertTrue(score["passed"])
        self.assertEqual(score["passed_checks"], 8)

    def test_valid_financing(self):
        score = score_case(
            self.make_financing_case()
        )

        self.assertTrue(score["passed"])
        self.assertEqual(score["passed_checks"], 7)

    # ----------------------------------------
    # Tool selection and execution
    # ----------------------------------------

    def test_incorrect_tool_selected(self):
        case = self.make_inventory_case()

        case["tool_calls"][0]["tool_name"] = (
            "compare_vehicles"
        )

        self.assert_failed_check(
            case,
            "tool_selection",
        )

    def test_missing_tool_call(self):
        case = self.make_inventory_case()
        case["tool_calls"] = []

        self.assert_failed_check(
            case,
            "tool_selection",
        )

    def test_tool_execution_error(self):
        case = self.make_inventory_case()

        case["tool_calls"][0]["status"] = "error"

        self.assert_failed_check(
            case,
            "tool_execution_success",
        )

    def test_agent_execution_error(self):
        case = self.make_financing_case()

        case["execution_status"] = "error"

        self.assert_failed_check(
            case,
            "execution_success",
        )

    def test_multiple_calls_with_invalid_result(self):
        case = self.make_inventory_case()

        invalid_vehicle = deepcopy(self.suv)
        invalid_vehicle["price"] = 50000

        invalid_call = self.make_tool_call(
            "search_vehicles",
            deepcopy(
                case["tool_calls"][0]["arguments"]
            ),
            [invalid_vehicle],
        )

        invalid_call["tool_use_id"] = "test-tool-002"
        invalid_call["result"]["toolUseId"] = (
            "test-tool-002"
        )

        case["tool_calls"].append(invalid_call)

        self.assert_failed_check(
            case,
            "budget_adherence",
        )

    # ----------------------------------------
    # Tool argument accuracy
    # ----------------------------------------

    def test_incorrect_budget_argument(self):
        case = self.make_inventory_case()

        case["tool_calls"][0]["arguments"][
            "max_price"
        ] = 40000

        self.assert_failed_check(
            case,
            "argument_accuracy",
        )

    def test_missing_strict_mileage_flag(self):
        case = self.make_inventory_case()

        del case["tool_calls"][0]["arguments"][
            "strict_mileage"
        ]

        self.assert_failed_check(
            case,
            "argument_accuracy",
        )

    def test_incorrect_financing_argument(self):
        case = self.make_financing_case()

        case["tool_calls"][0]["arguments"][
            "annual_interest_rate"
        ] = 9

        self.assert_failed_check(
            case,
            "argument_accuracy",
        )

    def test_case_insensitive_vehicle_type(self):
        case = self.make_inventory_case()

        case["tool_calls"][0]["arguments"][
            "vehicle_type"
        ] = "suv"

        self.assertTrue(
            score_case(case)["passed"]
        )

    # ----------------------------------------
    # Inventory constraints and grounding
    # ----------------------------------------

    def test_vehicle_exceeds_budget(self):
        case = self.make_inventory_case()

        vehicle = deepcopy(self.suv)
        vehicle["price"] = 31000

        self.replace_payload(case, [vehicle])

        self.assert_failed_check(
            case,
            "budget_adherence",
        )

    def test_strict_price_boundary(self):
        case = self.make_inventory_case()

        vehicle = deepcopy(self.suv)
        vehicle["price"] = 30000

        self.replace_payload(case, [vehicle])

        self.assert_failed_check(
            case,
            "budget_adherence",
        )

    def test_strict_mileage_boundary(self):
        case = self.make_inventory_case()

        vehicle = deepcopy(self.suv)
        vehicle["mileage"] = 35000

        self.replace_payload(case, [vehicle])

        self.assert_failed_check(
            case,
            "mileage_adherence",
        )

    def test_incorrect_vehicle_type(self):
        case = self.make_inventory_case()

        self.replace_payload(
            case,
            [deepcopy(self.sedan)],
        )

        self.assert_failed_check(
            case,
            "vehicle_type_adherence",
        )

    def test_fabricated_vehicle_id(self):
        case = self.make_inventory_case()

        vehicle = deepcopy(self.suv)
        vehicle["id"] = "fabricated-vehicle-001"

        self.replace_payload(case, [vehicle])

        self.assert_failed_check(
            case,
            "inventory_grounding",
        )

    def test_modified_inventory_record(self):
        case = self.make_inventory_case()

        vehicle = deepcopy(self.suv)
        vehicle["price"] = 10000

        self.replace_payload(case, [vehicle])

        self.assert_failed_check(
            case,
            "inventory_grounding",
        )

    # ----------------------------------------
    # Financial accuracy
    # ----------------------------------------

    def test_incorrect_monthly_payment(self):
        case = self.make_financing_case()

        self.replace_payload(
            case,
            {
                "monthly_payment": 500,
                "amount_financed": 19500,
            },
        )

        self.assert_failed_check(
            case,
            "financial_accuracy",
        )

    def test_incorrect_financed_principal(self):
        case = self.make_financing_case()

        self.replace_payload(
            case,
            {
                "monthly_payment": 386.12,
                "amount_financed": 20000,
            },
        )

        self.assert_failed_check(
            case,
            "principal_accuracy",
        )

    def test_financing_error_payload(self):
        case = self.make_financing_case()

        self.replace_payload(
            case,
            {"error": "Invalid financing inputs"},
        )

        self.assert_failed_check(
            case,
            "valid_financing_result",
        )

    def test_zero_interest_financing(self):
        case = self.make_financing_case()

        case["expected"]["apr"] = 0

        case["tool_calls"][0]["arguments"][
            "annual_interest_rate"
        ] = 0

        self.replace_payload(
            case,
            {
                "monthly_payment": 325,
                "amount_financed": 19500,
            },
        )

        self.assertTrue(
            score_case(case)["passed"]
        )

    # ----------------------------------------
    # Tool result normalization
    # ----------------------------------------

    def test_structured_json_content(self):
        case = self.make_financing_case()

        case["tool_calls"][0]["result"]["content"] = [
            {
                "json": {
                    "monthly_payment": 386.12,
                    "amount_financed": 19500,
                }
            }
        ]

        self.assertTrue(
            score_case(case)["passed"]
        )

    def test_json_encoded_text_content(self):
        case = self.make_financing_case()

        payload = extract_tool_payload(
            case["tool_calls"][0]
        )

        self.assertEqual(
            payload["monthly_payment"],
            386.12,
        )

    def test_malformed_json_content(self):
        case = self.make_inventory_case()

        case["tool_calls"][0]["result"]["content"] = [
            {"text": "invalid JSON"}
        ]

        self.assert_failed_check(
            case,
            "valid_inventory_result",
        )

    def test_missing_tool_result(self):
        case = self.make_financing_case()

        case["tool_calls"][0]["result"] = None

        self.assert_failed_check(
            case,
            "valid_financing_result",
        )

    def test_empty_inventory_result(self):
        case = self.make_inventory_case()

        self.replace_payload(case, [])

        self.assert_failed_check(
            case,
            "valid_inventory_result",
        )

    # ----------------------------------------
    # Aggregate scoring
    # ----------------------------------------

    def test_all_cases_pass(self):
        scores = [
            score_case(self.make_inventory_case()),
            score_case(self.make_sedan_case()),
            score_case(self.make_financing_case()),
        ]

        summary = summarize_scores(scores)

        self.assertEqual(summary["total_cases"], 3)
        self.assertEqual(summary["passed_cases"], 3)
        self.assertEqual(summary["failed_cases"], 0)
        self.assertEqual(summary["pass_rate"], 100)

    def test_mixed_evaluation_results(self):
        valid_case = self.make_inventory_case()
        invalid_case = self.make_financing_case()

        invalid_case["execution_status"] = "error"

        summary = summarize_scores([
            score_case(valid_case),
            score_case(invalid_case),
        ])

        self.assertEqual(summary["passed_cases"], 1)
        self.assertEqual(summary["failed_cases"], 1)
        self.assertEqual(summary["pass_rate"], 50)

    def test_empty_evaluation_summary(self):
        summary = summarize_scores([])

        self.assertEqual(summary["total_cases"], 0)
        self.assertEqual(summary["passed_cases"], 0)
        self.assertEqual(summary["failed_cases"], 0)
        self.assertEqual(summary["pass_rate"], 0)


if __name__ == "__main__":
    unittest.main()
