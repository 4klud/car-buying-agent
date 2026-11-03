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

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], 3)

    def test_mileage_constraint(self):
        results = filter_vehicles(
            VEHICLES,
            max_price=50000,
            vehicle_type="SUV",
            max_mileage=35000,
        )

        self.assertEqual(len(results), 2)

        for vehicle in results:
            self.assertLessEqual(
                vehicle["mileage"],
                35000,
            )

    def test_combined_constraints(self):
        results = filter_vehicles(
            VEHICLES,
            max_price=30000,
            vehicle_type="SUV",
            max_mileage=35000,
        )

        self.assertEqual(len(results), 1)

        vehicle = results[0]

        self.assertEqual(vehicle["make"], "Mazda")
        self.assertEqual(vehicle["model"], "CX-5")
        self.assertLessEqual(vehicle["price"], 30000)
        self.assertLessEqual(vehicle["mileage"], 35000)

    def test_no_matching_vehicles(self):
        results = filter_vehicles(
            VEHICLES,
            max_price=10000,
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
        results = filter_vehicles(
            VEHICLES,
            max_price=30000,
            vehicle_type="suv",
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], 3)


if __name__ == "__main__":
    unittest.main()