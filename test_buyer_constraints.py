
import unittest

from inventory import VEHICLES
from buyer_constraints import filter_vehicles


class TestBuyerConstraints(unittest.TestCase):

    def test_price_constraint(self):
        results = filter_vehicles(
            VEHICLES,
            max_price=30000,
            vehicle_type="SUV",
        )

        self.assertGreater(len(results), 0)

        for vehicle in results:
            self.assertLessEqual(vehicle["price"], 30000)
            self.assertEqual(vehicle["type"].lower(), "suv")

    def test_mileage_constraint(self):
        results = filter_vehicles(
            VEHICLES,
            max_price=50000,
            vehicle_type="SUV",
            max_mileage=35000,
        )

        self.assertGreater(len(results), 0)

        for vehicle in results:
            self.assertLessEqual(vehicle["price"], 50000)
            self.assertLessEqual(vehicle["mileage"], 35000)
            self.assertEqual(vehicle["type"].lower(), "suv")

    def test_combined_constraints(self):
        results = filter_vehicles(
            VEHICLES,
            max_price=30000,
            vehicle_type="SUV",
            max_mileage=35000,
        )

        self.assertGreater(len(results), 0)

        for vehicle in results:
            self.assertLessEqual(vehicle["price"], 30000)
            self.assertLessEqual(vehicle["mileage"], 35000)
            self.assertEqual(vehicle["type"].lower(), "suv")

    def test_no_matching_vehicles(self):
        results = filter_vehicles(
            VEHICLES,
            max_price=0,
            vehicle_type="SUV",
        )

        self.assertEqual(results, [])

    def test_invalid_mileage(self):
        with self.assertRaises(ValueError):
            filter_vehicles(
                VEHICLES,
                max_price=30000,
                vehicle_type="SUV",
                max_mileage=-100,
            )

    def test_vehicle_type_case_insensitive(self):
        upper_results = filter_vehicles(
            VEHICLES,
            max_price=30000,
            vehicle_type="SUV",
        )

        lower_results = filter_vehicles(
            VEHICLES,
            max_price=30000,
            vehicle_type="suv",
        )

        self.assertEqual(upper_results, lower_results)
        self.assertGreater(len(upper_results), 0)


if __name__ == "__main__":
    unittest.main()
