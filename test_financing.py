import unittest

from financing import calculate_loan_payment


class TestFinancing(unittest.TestCase):

    def test_saved_financing_example(self):
        result = calculate_loan_payment(
            price=24500,
            down_payment=7000,
            annual_interest_rate=7.0,
            loan_months=60,
        )

        self.assertEqual(result["monthly_payment"], 346.52)
        self.assertEqual(result["total_interest"], 3291.26)

    def test_missing_down_payment(self):
        with self.assertRaises(TypeError):
            calculate_loan_payment(
                price=24500,
                annual_interest_rate=7.0,
                loan_months=60,
            )

    def test_down_payment_exceeds_price(self):
        with self.assertRaises(ValueError):
            calculate_loan_payment(
                price=24500,
                down_payment=30000,
                annual_interest_rate=7.0,
                loan_months=60,
            )


if __name__ == "__main__":
    unittest.main()