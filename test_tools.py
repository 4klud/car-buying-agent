
import unittest

from inventory import VEHICLES
from tools import (
    search_vehicles,
    calculate_payment,
    compare_vehicles,
)


class TestCarBuyingTools(unittest.TestCase):

    def test_search_vehicles(self):
        results = search_vehicles.__wrapped__(
            max_price=28000,
            vehicle_type="Sedan",
        )

        self.assertGreater(len(results), 0)

        for vehicle in results:
            self.assertLessEqual(vehicle["price"], 28000)
            self.assertEqual(vehicle["type"].lower(), "sedan")

    def test_monthly_payment(self):
        result = calculate_payment.__wrapped__(
            price=27000,
            down_payment=5000,
            annual_interest_rate=7.0,
            loan_months=60,
        )

        self.assertAlmostEqual(
            result["monthly_payment"],
            435.63,
            places=2,
        )

    def test_compare_vehicles(self):
        vehicle_ids = [
            vehicle["id"]
            for vehicle in VEHICLES[:3]
        ]

        results = compare_vehicles.__wrapped__(
            vehicle_ids=vehicle_ids
        )

        self.assertEqual(len(results), 3)

        self.assertEqual(
            {vehicle["id"] for vehicle in results},
            set(vehicle_ids),
        )

        self.assertEqual(
            results,
            sorted(
                results,
                key=lambda vehicle: (
                    vehicle["price"],
                    vehicle["mileage"],
                ),
            ),
        )

    def test_invalid_down_payment(self):
        result = calculate_payment.__wrapped__(
            price=20000,
            down_payment=25000,
            annual_interest_rate=7.0,
            loan_months=60,
        )

        self.assertIn("error", result)
        self.assertEqual(
            result["error"],
            "Invalid down payment.",
        )


if __name__ == "__main__":
    unittest.main()
