"""Tests for AgentCore runtime evidence acceptance validation."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from validate_runtime_evidence import (
    MAX_EVIDENCE_BYTES,
    main,
    validate_runtime_evidence,
)


EXPECTED_SHA = "a" * 64

SUITES = (
    "packaged-launcher",
    "artifact-smoke",
    "application-functional",
    "http-integration",
    "otel-span",
)

BASELINE = (
    "AgentCore runtime regression baseline\n"
    "Started UTC: 2026-12-08T12:00:00Z\n"
    f"Git commit: {'b' * 40}\n"
    "Artifact: /diagnostic/artifact.zip\n"
    f"Artifact SHA-256: {EXPECTED_SHA}\n"
    f"Runtime image: python@sha256:{'c' * 64}\n"
    "Runtime platform: linux/arm64\n"
    "Timeout seconds: 180\n"
    "Memory limit: 1g\n"
    "CPU limit: 2\n"
    "AWS deployment: NOT PERFORMED\n"
)

STATUS_HEADER = (
    "suite\tstatus\texit_code\tduration_seconds\n"
)

LOG_CONTENTS = {
    "preflight.log": [
        "RUNTIME CONTAINER PREFLIGHT: PASS",
        "AWS credential isolation: PASS",
        "Network isolation: PASS",
        "Linux capability isolation: PASS",
        "Privilege escalation protection: PASS",
    ],
    "packaged-launcher-test.log": [
        "PACKAGED_LAUNCHER_CHILD: PASS",
        "PACKAGED OPENTELEMETRY LAUNCHER: PASS",
    ],
    "artifact-smoke-test.log": [
        "ARTIFACT CHECKSUM: PASS",
        "DEPENDENCY IMPORTS: PASS (13/13)",
        "APPLICATION IMPORTS: PASS (11/11)",
        "NATIVE EXTENSION EXECUTION: PASS",
        "LINUX ARM64 ARTIFACT SMOKE TEST: PASS",
    ],
    "application-functional-test.log": [
        "Ran 15 tests in 0.002s",
        "Tests executed: 15",
        "Failures: 0",
        "Errors: 0",
        "LINUX APPLICATION FUNCTIONAL TESTS: PASS",
    ],
    "http-integration-test.log": [
        "Startup modes completed: 2/2",
        "Acceptance checks passed: 18",
        "Normal startup checks: 9",
        "Instrumented startup checks: 9",
        "HTTP INTEGRATION TESTS: PASS",
    ],
    "otel-span-test.log": [
        "[PASS] OTEL-001",
        "[PASS] OTEL-002",
        "[PASS] OTEL-003",
        "[PASS] OTEL-004",
        "[PASS] OTEL-005",
        "OPENTELEMETRY SPAN TEST: PASS",
        "PACKAGED OTEL SPAN REGRESSION: PASS",
    ],
}


class RuntimeEvidenceTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.audit = self.root / "runtime-audit"

        self.audit.mkdir(mode=0o700)
        self.audit.chmod(0o700)

        self.write("execution-baseline.txt", BASELINE)

        status = STATUS_HEADER + "".join(
            f"{suite}\tPASS\t0\t1.250\n"
            for suite in SUITES
        )

        self.write("execution-status.tsv", status)

        for index, (name, markers) in enumerate(
            LOG_CONTENTS.items(), start=1
        ):
            cleanup = (
                "Container cleanup confirmed: "
                f"agentcore-regression-{index:032x}"
            )

            self.write(
                name,
                "\n".join([*markers, cleanup]) + "\n",
            )

    def write(self, name, content):
        path = self.audit / name
        path.write_text(content, encoding="utf-8")
        path.chmod(0o600)
        return path

    def replace(self, name, old, new):
        path = self.audit / name
        content = path.read_text(encoding="utf-8")

        self.assertIn(old, content)

        self.write(name, content.replace(old, new, 1))

    def validate(self, expected_sha=EXPECTED_SHA):
        return validate_runtime_evidence(
            self.audit,
            expected_sha,
        )

    def assert_rejected(self, description):
        result = self.validate()

        self.assertFalse(result.passed)
        self.assertGreater(result.failed_count, 0)

        failures = [
            check.description
            for check in result.checks
            if not check.passed
        ]

        self.assertIn(description, failures)

    # Positive validation

    def test_valid_evidence(self):
        result = self.validate()

        self.assertTrue(result.passed)
        self.assertEqual(result.passed_count, 101)
        self.assertEqual(result.failed_count, 0)
        self.assertEqual(result.suite_count, 5)
        self.assertAlmostEqual(result.total_duration, 6.25)
        self.assertEqual(
            result.artifact_sha256,
            EXPECTED_SHA,
        )

    def test_validation_is_read_only(self):
        before = {
            path.name: path.read_bytes()
            for path in self.audit.iterdir()
        }

        self.assertTrue(self.validate().passed)

        after = {
            path.name: path.read_bytes()
            for path in self.audit.iterdir()
        }

        self.assertEqual(before, after)

    # Directory and file security

    def test_missing_audit_directory(self):
        result = validate_runtime_evidence(
            self.root / "missing",
            EXPECTED_SHA,
        )

        self.assertFalse(result.passed)

    def test_audit_path_is_file(self):
        path = self.root / "not-a-directory"
        path.write_text("invalid")

        result = validate_runtime_evidence(
            path,
            EXPECTED_SHA,
        )

        self.assertFalse(result.passed)

    def test_symlink_audit_directory(self):
        link = self.root / "linked-audit"
        link.symlink_to(
            self.audit,
            target_is_directory=True,
        )

        result = validate_runtime_evidence(
            link,
            EXPECTED_SHA,
        )

        self.assertFalse(result.passed)

    def test_insecure_directory_permissions(self):
        self.audit.chmod(0o755)

        self.assert_rejected(
            "Secure audit directory permissions"
        )

    def test_missing_evidence_file(self):
        (self.audit / "preflight.log").unlink()

        self.assert_rejected(
            "All eight evidence files available"
        )

    def test_symlink_evidence_file(self):
        path = self.audit / "preflight.log"

        target = self.root / "external.log"
        target.write_bytes(path.read_bytes())
        target.chmod(0o600)

        path.unlink()
        path.symlink_to(target)

        self.assert_rejected(
            "Regular evidence file: preflight.log"
        )

    def test_evidence_path_is_directory(self):
        path = self.audit / "preflight.log"
        path.unlink()
        path.mkdir()

        self.assert_rejected(
            "Regular evidence file: preflight.log"
        )

    def test_insecure_file_permissions(self):
        (self.audit / "preflight.log").chmod(0o644)

        self.assert_rejected(
            "Secure evidence permissions: preflight.log"
        )

    def test_empty_evidence_file(self):
        self.write("preflight.log", "")

        self.assert_rejected(
            "Valid evidence size: preflight.log"
        )

    def test_oversized_evidence_file(self):
        path = self.audit / "preflight.log"

        with path.open("wb") as handle:
            handle.truncate(MAX_EVIDENCE_BYTES + 1)

        self.assert_rejected(
            "Valid evidence size: preflight.log"
        )

    def test_invalid_utf8_evidence(self):
        path = self.audit / "preflight.log"
        path.write_bytes(b"\xff\xfe\xff")

        self.assert_rejected(
            "Readable evidence: preflight.log"
        )

    # Execution baseline

    def test_invalid_baseline_heading(self):
        self.replace(
            "execution-baseline.txt",
            "AgentCore runtime regression baseline",
            "Invalid baseline",
        )

        self.assert_rejected(
            "Valid execution baseline heading"
        )

    def test_duplicate_baseline_field(self):
        self.write(
            "execution-baseline.txt",
            BASELINE + "CPU limit: 2\n",
        )

        self.assert_rejected(
            "Baseline fields are well formed and unique"
        )

    def test_missing_baseline_field(self):
        self.replace(
            "execution-baseline.txt",
            "Memory limit: 1g\n",
            "",
        )

        self.assert_rejected(
            "Required baseline fields present"
        )

    def test_invalid_timestamp(self):
        self.replace(
            "execution-baseline.txt",
            "2026-12-08T12:00:00Z",
            "invalid-timestamp",
        )

        self.assert_rejected(
            "Valid UTC execution timestamp"
        )

    def test_non_utc_timestamp(self):
        self.replace(
            "execution-baseline.txt",
            "2026-12-08T12:00:00Z",
            "2026-12-08T12:00:00-06:00",
        )

        self.assert_rejected(
            "Valid UTC execution timestamp"
        )

    def test_invalid_git_commit(self):
        self.replace(
            "execution-baseline.txt",
            "b" * 40,
            "invalid-commit",
        )

        self.assert_rejected(
            "Valid Git commit reference"
        )

    def test_relative_artifact_path(self):
        self.replace(
            "execution-baseline.txt",
            "/diagnostic/artifact.zip",
            "artifact.zip",
        )

        self.assert_rejected("Valid artifact path")

    def test_invalid_artifact_checksum(self):
        self.replace(
            "execution-baseline.txt",
            EXPECTED_SHA,
            "invalid-checksum",
        )

        self.assert_rejected("Valid artifact SHA-256")

    def test_incorrect_expected_checksum(self):
        result = self.validate("d" * 64)

        self.assertFalse(result.passed)
        self.assertEqual(result.failed_count, 1)

        self.assertIn(
            "Artifact SHA-256 matches expected identity",
            [
                check.description
                for check in result.checks
                if not check.passed
            ],
        )

    def test_unpinned_runtime_image(self):
        self.replace(
            "execution-baseline.txt",
            f"python@sha256:{'c' * 64}",
            "python:latest",
        )

        self.assert_rejected(
            "Runtime image pinned by SHA-256"
        )

    def test_incorrect_runtime_platform(self):
        self.replace(
            "execution-baseline.txt",
            "linux/arm64",
            "linux/amd64",
        )

        self.assert_rejected(
            "Runtime platform is Linux ARM64"
        )

    def test_invalid_runtime_timeout(self):
        for value in ("0", "-1", "1801", "abc"):
            with self.subTest(value=value):
                self.write(
                    "execution-baseline.txt",
                    BASELINE.replace(
                        "Timeout seconds: 180",
                        f"Timeout seconds: {value}",
                    ),
                )

                self.assert_rejected(
                    "Valid runtime timeout"
                )

    def test_incorrect_resource_limits(self):
        for field, old, new, description in (
            (
                "memory",
                "Memory limit: 1g",
                "Memory limit: 8g",
                "Expected runtime memory limit",
            ),
            (
                "cpu",
                "CPU limit: 2",
                "CPU limit: 8",
                "Expected runtime CPU limit",
            ),
        ):
            with self.subTest(field=field):
                self.write(
                    "execution-baseline.txt",
                    BASELINE.replace(old, new),
                )

                self.assert_rejected(description)

    def test_aws_deployment_recorded(self):
        self.replace(
            "execution-baseline.txt",
            "NOT PERFORMED",
            "PERFORMED",
        )

        self.assert_rejected(
            "No AWS deployment recorded"
        )

    # Structured execution records

    def test_invalid_status_header(self):
        self.replace(
            "execution-status.tsv",
            STATUS_HEADER,
            "invalid\theader\n",
        )

        self.assert_rejected(
            "Exact execution status schema"
        )

    def test_missing_suite_record(self):
        self.replace(
            "execution-status.tsv",
            "otel-span\tPASS\t0\t1.250\n",
            "",
        )

        self.assert_rejected(
            "Exactly five suite records"
        )

    def test_malformed_suite_record(self):
        self.replace(
            "execution-status.tsv",
            "otel-span\tPASS\t0\t1.250",
            "otel-span\tPASS",
        )

        self.assert_rejected(
            "Valid execution record structure"
        )

    def test_duplicate_suite(self):
        self.replace(
            "execution-status.tsv",
            "otel-span\t",
            "artifact-smoke\t",
        )

        self.assert_rejected(
            "Correct suite execution order"
        )

    def test_failed_suite_status(self):
        self.replace(
            "execution-status.tsv",
            "packaged-launcher\tPASS",
            "packaged-launcher\tFAIL",
        )

        self.assert_rejected(
            "packaged-launcher: successful execution"
        )

    def test_nonzero_suite_exit(self):
        self.replace(
            "execution-status.tsv",
            "packaged-launcher\tPASS\t0",
            "packaged-launcher\tPASS\t42",
        )

        self.assert_rejected(
            "packaged-launcher: successful execution"
        )

    def test_invalid_suite_duration(self):
        original = (
            self.audit / "execution-status.tsv"
        ).read_text()

        for value in (
            "-1",
            "nan",
            "inf",
            "-inf",
            "invalid",
        ):
            with self.subTest(value=value):
                self.write(
                    "execution-status.tsv",
                    original.replace(
                        "1.250",
                        value,
                        1,
                    ),
                )

                self.assert_rejected(
                    "packaged-launcher: valid duration"
                )

    # Mandatory log evidence

    def test_missing_acceptance_marker(self):
        self.replace(
            "preflight.log",
            "Network isolation: PASS\n",
            "",
        )

        self.assert_rejected(
            "preflight.log: Network isolation: PASS"
        )

    def test_duplicate_acceptance_marker(self):
        self.replace(
            "preflight.log",
            "Network isolation: PASS\n",
            "Network isolation: PASS\n"
            "Network isolation: PASS\n",
        )

        self.assert_rejected(
            "preflight.log: Network isolation: PASS"
        )

    def test_incorrect_application_test_count(self):
        self.replace(
            "application-functional-test.log",
            "Ran 15 tests",
            "Ran 14 tests",
        )

        self.assert_rejected(
            "Exactly 15 application tests"
        )

    def test_incorrect_otel_check_count(self):
        self.replace(
            "otel-span-test.log",
            "[PASS] OTEL-005\n",
            "",
        )

        self.assert_rejected(
            "Exactly five OpenTelemetry checks"
        )

    def test_explicit_failure_marker(self):
        self.replace(
            "preflight.log",
            "Network isolation: PASS",
            "Network isolation: PASS\n"
            "[FAIL] Injected failure",
        )

        self.assert_rejected(
            "preflight.log: no explicit failure marker"
        )

    def test_duplicate_container_identity(self):
        self.replace(
            "packaged-launcher-test.log",
            f"agentcore-regression-{2:032x}",
            f"agentcore-regression-{1:032x}",
        )

        self.assert_rejected(
            "Six distinct isolated containers"
        )

    # CLI acceptance

    def test_cli_success(self):
        output = io.StringIO()

        with contextlib.redirect_stdout(output):
            exit_code = main([
                "--audit-dir",
                str(self.audit),
                "--expected-sha",
                EXPECTED_SHA,
            ])

        self.assertEqual(exit_code, 0)

        self.assertIn(
            "RUNTIME EVIDENCE VALIDATION: PASS",
            output.getvalue(),
        )

    def test_cli_validation_failure(self):
        output = io.StringIO()

        with contextlib.redirect_stdout(output):
            exit_code = main([
                "--audit-dir",
                str(self.audit),
                "--expected-sha",
                "d" * 64,
            ])

        self.assertEqual(exit_code, 1)

        self.assertIn(
            "RUNTIME EVIDENCE VALIDATION: FAIL",
            output.getvalue(),
        )

    def test_cli_invalid_checksum_argument(self):
        output = io.StringIO()

        with contextlib.redirect_stderr(output):
            with self.assertRaises(SystemExit) as error:
                main([
                    "--audit-dir",
                    str(self.audit),
                    "--expected-sha",
                    "invalid",
                ])

        self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
