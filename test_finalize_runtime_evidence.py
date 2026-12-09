"""Focused tests for runtime evidence finalization."""

import unittest
from unittest.mock import patch

import test_validate_runtime_evidence as fixtures

from finalize_runtime_evidence import (
    GENERATED_FILES,
    MANIFEST_FILE,
    PROTECTED_FILES,
    FinalizationError,
    finalize_runtime_evidence,
    verify_manifest,
)


class RuntimeFinalizationTests(unittest.TestCase):

    def setUp(self):
        fixture = fixtures.RuntimeEvidenceTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()

        self.audit = fixture.audit
        self.sha = fixtures.EXPECTED_SHA

    def finalize(self):
        return finalize_runtime_evidence(
            self.audit,
            self.sha,
        )

    def assert_no_outputs(self):
        for name in GENERATED_FILES:
            self.assertFalse((self.audit / name).exists())

    def test_successful_finalization(self):
        result = self.finalize()

        self.assertTrue(result.passed)
        self.assertEqual(result.passed_count, 101)
        self.assertEqual(verify_manifest(self.audit), 10)

        self.assertEqual(
            {path.name for path in self.audit.iterdir()},
            {*PROTECTED_FILES, MANIFEST_FILE},
        )

    def test_incorrect_artifact_identity(self):
        with self.assertRaises(FinalizationError):
            finalize_runtime_evidence(
                self.audit,
                "d" * 64,
            )

        self.assert_no_outputs()

    def test_invalid_evidence(self):
        path = self.audit / "preflight.log"
        path.write_text("Invalid evidence\n")

        with self.assertRaises(FinalizationError):
            self.finalize()

        self.assert_no_outputs()

    def test_overwrite_rejected(self):
        self.finalize()

        before = {
            path.name: path.read_bytes()
            for path in self.audit.iterdir()
        }

        with self.assertRaises(FinalizationError):
            self.finalize()

        after = {
            path.name: path.read_bytes()
            for path in self.audit.iterdir()
        }

        self.assertEqual(before, after)

    def test_modified_evidence_rejected(self):
        self.finalize()

        path = self.audit / "preflight.log"

        with path.open("a") as handle:
            handle.write("Modified evidence\n")

        with self.assertRaises(FinalizationError):
            verify_manifest(self.audit)

    def test_partial_output_cleanup(self):
        with patch(
            "finalize_runtime_evidence.verify_manifest",
            side_effect=FinalizationError(
                "Simulated verification failure"
            ),
        ):
            with self.assertRaises(FinalizationError):
                self.finalize()

        self.assert_no_outputs()


if __name__ == "__main__":
    unittest.main()
