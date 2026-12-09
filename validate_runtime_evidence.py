"""Validate AgentCore Linux ARM64 runtime regression evidence."""

from __future__ import annotations

import argparse
import csv
import io
import math
import re
import stat
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


SUITES = (
    "packaged-launcher",
    "artifact-smoke",
    "application-functional",
    "http-integration",
    "otel-span",
)

STATUS_COLUMNS = (
    "suite",
    "status",
    "exit_code",
    "duration_seconds",
)

LOG_FILES = (
    "preflight.log",
    *(f"{suite}-test.log" for suite in SUITES),
)

EVIDENCE_FILES = (
    "execution-baseline.txt",
    "execution-status.tsv",
    *LOG_FILES,
)

SHA256_PATTERN = re.compile(r"[a-f0-9]{64}")

CLEANUP_PATTERN = re.compile(
    r"^Container cleanup confirmed: "
    r"(agentcore-regression-[a-f0-9]{32})$",
    re.MULTILINE,
)

MAX_EVIDENCE_BYTES = 10 * 1024 * 1024

REQUIRED_MARKERS = {
    "preflight.log": (
        "RUNTIME CONTAINER PREFLIGHT: PASS",
        "AWS credential isolation: PASS",
        "Network isolation: PASS",
        "Linux capability isolation: PASS",
        "Privilege escalation protection: PASS",
    ),
    "packaged-launcher-test.log": (
        "PACKAGED_LAUNCHER_CHILD: PASS",
        "PACKAGED OPENTELEMETRY LAUNCHER: PASS",
    ),
    "artifact-smoke-test.log": (
        "ARTIFACT CHECKSUM: PASS",
        "DEPENDENCY IMPORTS: PASS (13/13)",
        "APPLICATION IMPORTS: PASS (11/11)",
        "NATIVE EXTENSION EXECUTION: PASS",
        "LINUX ARM64 ARTIFACT SMOKE TEST: PASS",
    ),
    "application-functional-test.log": (
        "Failures: 0",
        "Errors: 0",
        "LINUX APPLICATION FUNCTIONAL TESTS: PASS",
    ),
    "http-integration-test.log": (
        "Startup modes completed: 2/2",
        "Acceptance checks passed: 18",
        "Normal startup checks: 9",
        "Instrumented startup checks: 9",
        "HTTP INTEGRATION TESTS: PASS",
    ),
    "otel-span-test.log": (
        "OPENTELEMETRY SPAN TEST: PASS",
        "PACKAGED OTEL SPAN REGRESSION: PASS",
    ),
}


@dataclass(frozen=True)
class AcceptanceCheck:
    description: str
    passed: bool


@dataclass
class ValidationResult:
    checks: list[AcceptanceCheck] = field(
        default_factory=list
    )
    suite_count: int = 0
    total_duration: float = 0.0
    artifact_sha256: str = ""

    def add(self, description: str, condition: bool) -> None:
        self.checks.append(
            AcceptanceCheck(description, bool(condition))
        )

    @property
    def passed_count(self) -> int:
        return sum(check.passed for check in self.checks)

    @property
    def failed_count(self) -> int:
        return len(self.checks) - self.passed_count

    @property
    def passed(self) -> bool:
        return bool(self.checks) and self.failed_count == 0


def read_evidence(
    audit_dir: Path,
    result: ValidationResult,
) -> dict[str, str]:
    """Read required evidence after validating file metadata."""

    contents = {}

    for name in EVIDENCE_FILES:
        path = audit_dir / name

        try:
            metadata = path.lstat()

            regular = stat.S_ISREG(metadata.st_mode)

            valid_size = (
                0 < metadata.st_size <= MAX_EVIDENCE_BYTES
            )

            secure = (
                stat.S_IMODE(metadata.st_mode) == 0o600
            )

            result.add(
                f"Regular evidence file: {name}",
                regular,
            )

            result.add(
                f"Valid evidence size: {name}",
                valid_size,
            )

            result.add(
                f"Secure evidence permissions: {name}",
                secure,
            )

            if not (regular and valid_size and secure):
                continue

            contents[name] = path.read_text(
                encoding="utf-8",
                errors="strict",
            )

            result.add(
                f"Readable evidence: {name}",
                True,
            )

        except (OSError, UnicodeError):
            result.add(
                f"Readable evidence: {name}",
                False,
            )

    return contents


def validate_baseline(
    content: str,
    result: ValidationResult,
    expected_sha: str | None = None,
) -> None:
    """Validate execution provenance and configuration."""

    lines = content.splitlines()

    result.add(
        "Valid execution baseline heading",
        bool(lines)
        and lines[0] == "AgentCore runtime regression baseline",
    )

    fields = {}
    malformed = False

    for line in lines[1:]:
        key, separator, value = line.partition(": ")

        if not separator or not key or not value:
            malformed = True
            continue

        if key in fields:
            malformed = True

        fields[key] = value

    result.add(
        "Baseline fields are well formed and unique",
        not malformed,
    )

    required = {
        "Started UTC",
        "Git commit",
        "Artifact",
        "Artifact SHA-256",
        "Runtime image",
        "Runtime platform",
        "Timeout seconds",
        "Memory limit",
        "CPU limit",
        "AWS deployment",
    }

    result.add(
        "Required baseline fields present",
        required.issubset(fields),
    )

    try:
        started = datetime.fromisoformat(
            fields.get("Started UTC", "")
        )

        valid_timestamp = (
            started.tzinfo is not None
            and started.utcoffset() is not None
            and started.utcoffset().total_seconds() == 0
        )

    except (ValueError, OverflowError):
        valid_timestamp = False

    result.add(
        "Valid UTC execution timestamp",
        valid_timestamp,
    )

    result.add(
        "Valid Git commit reference",
        bool(
            re.fullmatch(
                r"[a-f0-9]{40}",
                fields.get("Git commit", ""),
            )
        ),
    )

    artifact = Path(fields.get("Artifact", ""))

    result.add(
        "Valid artifact path",
        artifact.is_absolute()
        and artifact.suffix == ".zip",
    )

    digest = fields.get("Artifact SHA-256", "")

    result.artifact_sha256 = digest

    result.add(
        "Valid artifact SHA-256",
        bool(SHA256_PATTERN.fullmatch(digest)),
    )

    if expected_sha is not None:
        result.add(
            "Artifact SHA-256 matches expected identity",
            bool(SHA256_PATTERN.fullmatch(expected_sha))
            and digest == expected_sha,
        )

    result.add(
        "Runtime image pinned by SHA-256",
        bool(
            re.fullmatch(
                r"python@sha256:[a-f0-9]{64}",
                fields.get("Runtime image", ""),
            )
        ),
    )

    result.add(
        "Runtime platform is Linux ARM64",
        fields.get("Runtime platform") == "linux/arm64",
    )

    timeout = fields.get("Timeout seconds", "")

    result.add(
        "Valid runtime timeout",
        bool(re.fullmatch(r"[1-9][0-9]{0,3}", timeout))
        and 1 <= int(timeout) <= 1800,
    )

    result.add(
        "Expected runtime memory limit",
        fields.get("Memory limit") == "1g",
    )

    result.add(
        "Expected runtime CPU limit",
        fields.get("CPU limit") == "2",
    )

    result.add(
        "No AWS deployment recorded",
        fields.get("AWS deployment") == "NOT PERFORMED",
    )


def validate_execution_records(
    content: str,
    result: ValidationResult,
) -> None:
    """Validate suite execution records and durations."""

    try:
        reader = csv.reader(
            io.StringIO(content),
            delimiter="\t",
            strict=True,
        )

        rows = list(reader)

    except csv.Error:
        result.add("Readable execution records", False)
        return

    header = tuple(rows[0]) if rows else ()

    result.add(
        "Exact execution status schema",
        header == STATUS_COLUMNS,
    )

    records = rows[1:]

    result.suite_count = len(records)

    result.add(
        "Exactly five suite records",
        len(records) == len(SUITES),
    )

    valid_shape = all(
        len(record) == len(STATUS_COLUMNS)
        for record in records
    )

    result.add(
        "Valid execution record structure",
        valid_shape,
    )

    if header != STATUS_COLUMNS or not valid_shape:
        return

    result.add(
        "Correct suite execution order",
        tuple(record[0] for record in records) == SUITES,
    )

    durations = []

    for suite, status, exit_code, duration_text in records:
        result.add(
            f"{suite}: successful execution",
            status == "PASS" and exit_code == "0",
        )

        try:
            duration = float(duration_text)

            valid_duration = (
                math.isfinite(duration)
                and duration >= 0
            )

        except (ValueError, OverflowError):
            duration = 0.0
            valid_duration = False

        result.add(
            f"{suite}: valid duration",
            valid_duration,
        )

        if valid_duration:
            durations.append(duration)

    result.total_duration = sum(durations)

    result.add(
        "Finite total execution duration",
        math.isfinite(result.total_duration),
    )


def validate_log_markers(
    contents: dict[str, str],
    result: ValidationResult,
) -> None:
    """Validate mandatory acceptance markers."""

    for name, markers in REQUIRED_MARKERS.items():
        lines = contents.get(name, "").splitlines()

        for marker in markers:
            result.add(
                f"{name}: {marker}",
                lines.count(marker) == 1,
            )

    functional = contents.get(
        "application-functional-test.log",
        "",
    )

    test_counts = re.findall(
        r"^Ran ([0-9]+) tests? in ",
        functional,
        re.MULTILINE,
    )

    result.add(
        "Exactly 15 application tests",
        test_counts == ["15"],
    )

    otel = contents.get("otel-span-test.log", "")

    result.add(
        "Exactly five OpenTelemetry checks",
        len(
            re.findall(
                r"^\[PASS\] OTEL-",
                otel,
                re.MULTILINE,
            )
        ) == 5,
    )


def validate_container_cleanup(
    contents: dict[str, str],
    result: ValidationResult,
) -> None:
    """Require successful cleanup for six distinct containers."""

    container_names = []

    for name in LOG_FILES:
        content = contents.get(name, "")

        matches = CLEANUP_PATTERN.findall(content)

        result.add(
            f"{name}: cleanup confirmed",
            len(matches) == 1,
        )

        container_names.extend(matches)

        result.add(
            f"{name}: no explicit failure marker",
            not re.search(
                r"^\[FAIL\]",
                content,
                re.MULTILINE,
            ),
        )

    result.add(
        "Six distinct isolated containers",
        len(container_names) == 6
        and len(set(container_names)) == 6,
    )


def validate_runtime_evidence(
    audit_dir: Path,
    expected_sha: str | None = None,
) -> ValidationResult:
    """Validate all required runtime acceptance evidence."""

    result = ValidationResult()

    audit_dir = Path(audit_dir).expanduser()

    try:
        metadata = audit_dir.lstat()

        directory_valid = stat.S_ISDIR(metadata.st_mode)

        result.add(
            "Regular audit directory",
            directory_valid,
        )

        result.add(
            "Secure audit directory permissions",
            stat.S_IMODE(metadata.st_mode) == 0o700,
        )

        if not directory_valid:
            return result

    except OSError:
        result.add("Accessible audit directory", False)
        return result

    contents = read_evidence(audit_dir, result)

    result.add(
        "All eight evidence files available",
        set(contents) == set(EVIDENCE_FILES),
    )

    validate_baseline(
        contents.get("execution-baseline.txt", ""),
        result,
        expected_sha,
    )

    validate_execution_records(
        contents.get("execution-status.tsv", ""),
        result,
    )

    validate_log_markers(contents, result)

    validate_container_cleanup(contents, result)

    return result


def print_validation(result: ValidationResult) -> None:
    """Print a deterministic acceptance report."""

    print("===== RUNTIME EVIDENCE VALIDATION =====")

    for check in result.checks:
        status = "PASS" if check.passed else "FAIL"

        print(f"[{status}] {check.description}")

    print()
    print("===== RUNTIME ACCEPTANCE SUMMARY =====")

    print(f"Regression suites: {result.suite_count}/5")

    print(
        f"Total suite duration: "
        f"{result.total_duration:.3f}s"
    )

    print(
        f"Acceptance checks: "
        f"{result.passed_count}/{len(result.checks)}"
    )

    print(f"Failed checks: {result.failed_count}")

    print(
        "RUNTIME EVIDENCE VALIDATION: "
        + ("PASS" if result.passed else "FAIL")
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
    )

    parser.add_argument(
        "--audit-dir",
        type=Path,
        required=True,
        help="Runtime execution evidence directory",
    )

    parser.add_argument(
        "--expected-sha",
        required=True,
        help="Expected artifact SHA-256",
    )

    args = parser.parse_args(argv)

    if not SHA256_PATTERN.fullmatch(args.expected_sha):
        parser.error(
            "--expected-sha must contain "
            "64 lowercase hexadecimal characters"
        )

    result = validate_runtime_evidence(
        args.audit_dir,
        args.expected_sha,
    )

    print_validation(result)

    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
