import tempfile
import unittest

from buyer_preferences import BuyerPreferenceStore


class TestBuyerPreferences(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.store = BuyerPreferenceStore(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_new_buyer_has_no_preferences(self):
        self.assertEqual(self.store.load("buyer-a"), {})

    def test_save_and_restore_preferences(self):
        self.store.update(
            "buyer-a",
            vehicle_type="SUV",
            max_price=30000,
            max_mileage=35000,
        )

        self.assertEqual(
            self.store.load("buyer-a")["max_price"],
            30000,
        )

    def test_partial_update_preserves_other_fields(self):
        self.store.update("buyer-a", vehicle_type="SUV")
        self.store.update("buyer-a", max_price=30000)

        self.assertEqual(
            self.store.load("buyer-a"),
            {"vehicle_type": "SUV", "max_price": 30000},
        )

    def test_buyer_isolation(self):
        self.store.update("buyer-a", max_price=30000)
        self.store.update("buyer-b", max_price=45000)

        self.assertEqual(
            self.store.load("buyer-a")["max_price"],
            30000,
        )

        self.assertEqual(
            self.store.load("buyer-b")["max_price"],
            45000,
        )

    def test_reject_negative_budget(self):
        with self.assertRaises(ValueError):
            self.store.update("buyer-a", max_price=-100)

    def test_reject_invalid_session_id(self):
        with self.assertRaises(ValueError):
            self.store.load("../buyer-a")

    def test_reject_unknown_field(self):
        with self.assertRaises(ValueError):
            self.store.update("buyer-a", favorite_color="blue")

    def test_financing_preferences_persist(self):
        self.store.update(
            "buyer-a",
            down_payment=5000,
            apr=7.0,
            loan_months=60,
        )

        restored = BuyerPreferenceStore(self.temp_dir.name)
        preferences = restored.load("buyer-a")

        self.assertEqual(preferences["down_payment"], 5000)
        self.assertEqual(preferences["apr"], 7.0)
        self.assertEqual(preferences["loan_months"], 60)


if __name__ == "__main__":
    unittest.main()