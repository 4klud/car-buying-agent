"""Functional regression tests for the packaged AgentCore runtime."""

import hashlib
import os
import platform
import sys
import unittest
import zipfile

from pathlib import Path
from unittest.mock import Mock, patch


ARTIFACT = Path("/input/artifact.zip")
EXTRACT_DIR = Path("/tmp/agentcore-runtime")
EXPECTED_SHA = os.environ["EXPECTED_SHA"]


# ---------------------------------------------------------
# Runtime environment and artifact verification
# ---------------------------------------------------------

assert platform.system() == "Linux"
assert platform.machine() in ("aarch64", "arm64")
assert sys.version_info[:2] == (3, 14)

with ARTIFACT.open("rb") as handle:
    actual_sha = hashlib.file_digest(
        handle, "sha256"
    ).hexdigest()

assert actual_sha == EXPECTED_SHA, "Artifact checksum mismatch"

EXTRACT_DIR.mkdir(parents=True, exist_ok=False)

with zipfile.ZipFile(ARTIFACT) as archive:
    assert archive.testzip() is None, "ZIP CRC failure"
    archive.extractall(EXTRACT_DIR)

os.chdir(EXTRACT_DIR)
sys.path.insert(0, str(EXTRACT_DIR))

import agentcore_app
import buyer_constraints
import financing
import inventory
import tools

from inventory import VEHICLES
from buyer_constraints import filter_vehicles
from financing import calculate_loan_payment
from tools import (
    search_vehicles,
    compare_vehicles,
    calculate_payment,
)


# Verify application modules originate from the artifact.

for module in (
    agentcore_app,
    buyer_constraints,
    financing,
    inventory,
    tools,
):
    origin = Path(module.__file__).resolve()

    assert origin.is_relative_to(EXTRACT_DIR), (
        f"Unexpected module origin: {origin}"
    )


class TestPackagedApplication(unittest.TestCase):

    def test_func_001_inventory_count(self):
        self.assertEqual(len(VEHICLES), 100)

    def test_func_002_inventory_uniqueness(self):
        ids = [vehicle["id"] for vehicle in VEHICLES]

        self.assertEqual(len(set(ids)), 100)

    def test_func_003_inventory_schema(self):
        required_fields = {
            "id",
            "make",
            "model",
            "year",
            "price",
            "mileage",
            "type",
            "fuel",
        }

        for vehicle in VEHICLES:
            with self.subTest(vehicle=vehicle["id"]):
                self.assertEqual(
                    set(vehicle),
                    required_fields,
                )
                self.assertGreater(vehicle["price"], 0)
                self.assertGreaterEqual(vehicle["mileage"], 0)

    def test_func_004_eval_001_suv_search(self):
        results = search_vehicles(
            max_price=30000,
            vehicle_type="SUV",
            max_mileage=35000,
            strict_mileage=True,
        )

        expected_ids = {
            "v-075",
            "v-003",
            "v-065",
            "v-066",
            "v-074",
            "v-076",
        }

        self.assertEqual(len(results), 6)

        self.assertEqual(
            {vehicle["id"] for vehicle in results},
            expected_ids,
        )

        for vehicle in results:
            self.assertEqual(vehicle["type"], "SUV")
            self.assertLess(vehicle["price"], 30000)
            self.assertLess(vehicle["mileage"], 35000)
            self.assertIn(vehicle, VEHICLES)

        print("\nEVAL-001 qualifying vehicles:")

        for vehicle in results:
            print(
                vehicle["id"],
                vehicle["make"],
                vehicle["model"],
                vehicle["price"],
                vehicle["mileage"],
            )

    def test_func_005_price_boundary(self):
        fixture = [
            {
                "id": "below",
                "type": "SUV",
                "price": 29999,
            },
            {
                "id": "equal",
                "type": "SUV",
                "price": 30000,
            },
            {
                "id": "above",
                "type": "SUV",
                "price": 30001,
            },
        ]

        results = filter_vehicles(
            vehicles=fixture,
            max_price=30000,
            vehicle_type="SUV",
        )

        self.assertEqual(
            [vehicle["id"] for vehicle in results],
            ["below", "equal"],
        )

    def test_func_006_mileage_boundary(self):
        fixture = [
            {
                "id": "below",
                "type": "SUV",
                "price": 25000,
                "mileage": 34999,
            },
            {
                "id": "equal",
                "type": "SUV",
                "price": 25000,
                "mileage": 35000,
            },
            {
                "id": "above",
                "type": "SUV",
                "price": 25000,
                "mileage": 35001,
            },
        ]

        strict = filter_vehicles(
            vehicles=fixture,
            max_price=30000,
            vehicle_type="SUV",
            max_mileage=35000,
            strict_mileage=True,
        )

        inclusive = filter_vehicles(
            vehicles=fixture,
            max_price=30000,
            vehicle_type="SUV",
            max_mileage=35000,
            strict_mileage=False,
        )

        self.assertEqual(
            [vehicle["id"] for vehicle in strict],
            ["below"],
        )

        self.assertEqual(
            [vehicle["id"] for vehicle in inclusive],
            ["below", "equal"],
        )

    def test_func_007_eval_002_sedan_search(self):
        results = search_vehicles(
            max_price=25000,
            vehicle_type="Sedan",
        )

        expected = sorted(
            [
                vehicle
                for vehicle in VEHICLES
                if vehicle["type"] == "Sedan"
                and vehicle["price"] < 25000
            ],
            key=lambda vehicle: vehicle["price"],
        )

        self.assertEqual(len(results), 11)
        self.assertEqual(results, expected)

        print("\nEVAL-002 qualifying sedans:", len(results))

    def test_func_008_no_matching_inventory(self):
        results = search_vehicles(
            max_price=1,
            vehicle_type="SUV",
        )

        self.assertEqual(results, [])

    def test_func_009_vehicle_comparison(self):
        requested_ids = ["v-003", "v-075", "unknown-id"]

        results = compare_vehicles(
            vehicle_ids=requested_ids
        )

        expected = sorted(
            [
                vehicle
                for vehicle in VEHICLES
                if vehicle["id"] in requested_ids
            ],
            key=lambda vehicle: (
                vehicle["price"],
                vehicle["mileage"],
            ),
        )

        self.assertEqual(len(results), 2)
        self.assertEqual(results, expected)

        self.assertEqual(
            [vehicle["id"] for vehicle in results],
            ["v-075", "v-003"],
        )

    def test_func_010_eval_003_financing(self):
        result = calculate_payment(
            price=24500,
            down_payment=5000,
            annual_interest_rate=7,
            loan_months=60,
        )

        self.assertNotIn("error", result)
        self.assertEqual(result["amount_financed"], 19500)
        self.assertAlmostEqual(
            result["monthly_payment"], 386.12, places=2
        )
        self.assertAlmostEqual(
            result["total_interest"], 3667.40, places=2
        )

        disclaimer = result["disclaimer"].lower()

        for term in (
            "estimate",
            "taxes",
            "fees",
            "insurance",
        ):
            self.assertIn(term, disclaimer)

        print("\nEVAL-003 financing result:", result)

    def test_func_011_invalid_financing(self):
        invalid_cases = [
            ((0, 0, 7, 60), "Vehicle price must be positive."),
            ((24500, -1, 7, 60), "Invalid down payment."),
            ((24500, 25000, 7, 60), "Invalid down payment."),
            ((24500, 5000, -1, 60), "APR cannot be negative."),
            ((24500, 5000, 7, 0), "Loan term must be positive."),
        ]

        for arguments, expected_error in invalid_cases:
            with self.subTest(arguments=arguments):

                with self.assertRaisesRegex(
                    ValueError, expected_error
                ):
                    calculate_loan_payment(*arguments)

                result = calculate_payment(
                    price=arguments[0],
                    down_payment=arguments[1],
                    annual_interest_rate=arguments[2],
                    loan_months=arguments[3],
                )

                self.assertEqual(
                    result,
                    {"error": expected_error},
                )

    def test_func_012_invalid_agentcore_payloads(self):
        cases = [
            (None, "Payload must be a JSON object."),
            ([], "Payload must be a JSON object."),
            ("invalid", "Payload must be a JSON object."),
            ({}, "A non-empty prompt is required."),
            ({"prompt": None}, "A non-empty prompt is required."),
            ({"prompt": 123}, "A non-empty prompt is required."),
            ({"prompt": ""}, "A non-empty prompt is required."),
            ({"prompt": "   "}, "A non-empty prompt is required."),
        ]

        with patch("agentcore_app.create_agent") as factory:
            for payload, expected_error in cases:
                with self.subTest(payload=payload):
                    self.assertEqual(
                        agentcore_app.invoke(payload),
                        {"error": expected_error},
                    )

            factory.assert_not_called()

    def test_func_013_stateless_invocation(self):
        fake_agent = Mock(
            return_value="Mocked agent response"
        )

        with patch(
            "agentcore_app.create_agent",
            return_value=fake_agent,
        ) as factory:

            result = agentcore_app.invoke(
                {
                    "prompt": "Find SUVs",
                    "session_id": "untrusted-session",
                }
            )

            factory.assert_called_once_with(
                stateless=True
            )

            fake_agent.assert_called_once_with(
                "Find SUVs"
            )

            self.assertEqual(
                result,
                {"result": "Mocked agent response"},
            )

    def test_func_014_zero_interest_financing(self):
        result = calculate_loan_payment(
            price=25000,
            down_payment=5000,
            annual_interest_rate=0,
            loan_months=40,
        )

        self.assertEqual(
            result["amount_financed"], 20000
        )
        self.assertEqual(
            result["monthly_payment"], 500
        )
        self.assertEqual(
            result["total_interest"], 0
        )

    def test_func_015_advanced_filtering(self):
        results = search_vehicles(
            max_price=50000,
            vehicle_type="suv",
            sort_by="mileage",
            descending=True,
            limit=3,
        )

        self.assertEqual(len(results), 3)

        mileages = [
            vehicle["mileage"] for vehicle in results
        ]

        self.assertEqual(
            mileages,
            sorted(mileages, reverse=True),
        )

        for vehicle in results:
            self.assertEqual(vehicle["type"], "SUV")
            self.assertLessEqual(vehicle["price"], 50000)

        with self.assertRaises(ValueError):
            filter_vehicles(
                VEHICLES,
                max_price=50000,
                sort_by="unsupported",
            )

        with self.assertRaises(ValueError):
            filter_vehicles(
                VEHICLES,
                max_price=50000,
                limit=0,
            )

        with self.assertRaises(ValueError):
            filter_vehicles(
                VEHICLES,
                max_price=50000,
                max_mileage=-1,
            )


if __name__ == "__main__":
    print("Artifact SHA-256:", actual_sha)
    print("Operating system:", platform.system())
    print("Architecture:", platform.machine())
    print("Python:", platform.python_version())
    print("Application module origins: PASS")
    print("External network: disabled by Docker")
    print("AWS inference: mocked or not invoked")

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        TestPackagedApplication
    )

    result = unittest.TextTestRunner(
        stream=sys.stdout,
        verbosity=2
    ).run(suite)

    print("\n" + "=" * 60)
    print("LINUX APPLICATION FUNCTIONAL TEST SUMMARY")
    print("=" * 60)

    print("Tests executed:", result.testsRun)
    print("Failures:", len(result.failures))
    print("Errors:", len(result.errors))
    print("AWS deployment: NOT PERFORMED")

    if result.wasSuccessful():
        print("LINUX APPLICATION FUNCTIONAL TESTS: PASS")
        sys.exit(0)

    print("LINUX APPLICATION FUNCTIONAL TESTS: FAIL")
    sys.exit(1)
