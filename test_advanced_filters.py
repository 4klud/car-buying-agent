
import unittest

from buyer_constraints import filter_vehicles


class TestAdvancedFilters(unittest.TestCase):

    def setUp(self):
        self.vehicles = [
            {
                "id": "v-001", "make": "Toyota",
                "model": "RAV4", "year": 2023,
                "price": 28000, "mileage": 24000,
                "type": "SUV", "fuel": "Gasoline",
            },
            {
                "id": "v-002", "make": "Toyota",
                "model": "RAV4", "year": 2024,
                "price": 32000, "mileage": 12000,
                "type": "SUV", "fuel": "Hybrid",
            },
            {
                "id": "v-003", "make": "Honda",
                "model": "CR-V", "year": 2022,
                "price": 26000, "mileage": 35000,
                "type": "SUV", "fuel": "Gasoline",
            },
            {
                "id": "v-004", "make": "Tesla",
                "model": "Model 3", "year": 2023,
                "price": 30000, "mileage": 18000,
                "type": "Sedan", "fuel": "Electric",
            },
        ]

    def search(self, **kwargs):
        return filter_vehicles(
            self.vehicles,
            max_price=50000,
            vehicle_type="SUV",
            **kwargs,
        )

    def test_make_filter(self):
        results = self.search(make="toyota")
        self.assertEqual(len(results), 2)

    def test_model_filter(self):
        results = self.search(model="rav4")
        self.assertEqual(len(results), 2)

    def test_year_range(self):
        results = self.search(min_year=2023, max_year=2024)
        self.assertEqual(len(results), 2)

    def test_fuel_filter(self):
        results = self.search(fuel="hybrid")
        self.assertEqual(
            [v["id"] for v in results],
            ["v-002"],
        )

    def test_combined_filters(self):
        results = self.search(
            make="Toyota",
            fuel="Hybrid",
            min_year=2024,
            max_mileage=20000,
        )
        self.assertEqual(
            [v["id"] for v in results],
            ["v-002"],
        )

    def test_sort_by_price(self):
        results = self.search(sort_by="price")
        self.assertEqual(
            [v["id"] for v in results],
            ["v-003", "v-001", "v-002"],
        )

    def test_sort_by_mileage_descending(self):
        results = self.search(
            sort_by="mileage",
            descending=True,
        )
        self.assertEqual(
            [v["id"] for v in results],
            ["v-003", "v-001", "v-002"],
        )

    def test_result_limit(self):
        results = self.search(limit=2)
        self.assertEqual(len(results), 2)

    def test_invalid_year_range(self):
        with self.assertRaises(ValueError):
            self.search(min_year=2025, max_year=2020)

    def test_invalid_sort_field(self):
        with self.assertRaises(ValueError):
            self.search(sort_by="unknown")

    def test_invalid_limit(self):
        with self.assertRaises(ValueError):
            self.search(limit=0)

    def test_strict_mileage_boundary(self):
        results = self.search(
            max_mileage=35000,
            strict_mileage=True,
        )
        self.assertNotIn(
            "v-003",
            [v["id"] for v in results],
        )


if __name__ == "__main__":
    unittest.main()
