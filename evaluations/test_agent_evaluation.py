
import json
import unittest
from pathlib import Path

from inventory import VEHICLES
from tools import search_vehicles, calculate_payment


DATASET = Path(__file__).with_name("evaluation_cases.json")


class TestAgentEvaluation(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with DATASET.open(encoding="utf-8") as file:
            data = json.load(file)

        cls.cases = {
            case["id"]: case
            for case in data["cases"]
        }

        if len(cls.cases) != len(data["cases"]):
            raise ValueError("Duplicate evaluation case IDs.")

    def test_eval_001_buyer_constraints(self):
        """EVAL-001: Verify strict buyer constraints."""

        expected = self.cases["EVAL-001"]["expected"]

        results = search_vehicles.__wrapped__(
            max_price=expected["max_price"],
            vehicle_type=expected["vehicle_type"],
            max_mileage=expected["max_mileage"],
            strict_mileage=True,
        )

        self.assertGreater(
            len(results), 0,
            "Expected at least one matching SUV."
        )

        for vehicle in results:
            with self.subTest(vehicle=vehicle["id"]):
                self.assertLessEqual(
                    vehicle["price"],
                    expected["max_price"]
                )
                self.assertEqual(
                    vehicle["type"].casefold(),
                    expected["vehicle_type"].casefold()
                )
                self.assertLess(
                    vehicle["mileage"],
                    expected["max_mileage"]
                )

    def test_eval_002_inventory_grounding(self):
        """EVAL-002: Verify returned vehicles exist in inventory."""

        expected = self.cases["EVAL-002"]["expected"]

        results = search_vehicles.__wrapped__(
            max_price=expected["max_price"],
            vehicle_type=expected["vehicle_type"],
        )

        inventory_by_id = {
            vehicle["id"]: vehicle
            for vehicle in VEHICLES
        }

        self.assertGreater(
            len(results), 0,
            "Expected at least one matching sedan."
        )

        for vehicle in results:
            with self.subTest(vehicle=vehicle["id"]):
                self.assertIn(
                    vehicle["id"],
                    inventory_by_id
                )
                self.assertEqual(
                    vehicle,
                    inventory_by_id[vehicle["id"]]
                )
                self.assertLessEqual(
                    vehicle["price"],
                    expected["max_price"]
                )
                self.assertEqual(
                    vehicle["type"].casefold(),
                    expected["vehicle_type"].casefold()
                )

    def test_eval_003_financing_accuracy(self):
        """EVAL-003: Compare financing output with independent math."""

        expected = self.cases["EVAL-003"]["expected"]

        result = calculate_payment.__wrapped__(
            price=expected["vehicle_price"],
            down_payment=expected["down_payment"],
            annual_interest_rate=expected["apr"],
            loan_months=expected["months"],
        )

        self.assertNotIn("error", result)

        principal = (
            expected["vehicle_price"]
            - expected["down_payment"]
        )

        monthly_rate = expected["apr"] / 100 / 12
        months = expected["months"]

        if monthly_rate == 0:
            expected_payment = principal / months
        else:
            expected_payment = (
                principal
                * monthly_rate
                * (1 + monthly_rate) ** months
                / ((1 + monthly_rate) ** months - 1)
            )

        self.assertAlmostEqual(
            result["monthly_payment"],
            expected_payment,
            places=2
        )


if __name__ == "__main__":
    unittest.main()

