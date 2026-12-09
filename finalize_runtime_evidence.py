"""Finalize validated AgentCore runtime regression evidence."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import math
import os
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path

from validate_runtime_evidence import (
    EVIDENCE_FILES,
    MAX_EVIDENCE_BYTES,
    SHA256_PATTERN,
    ValidationResult,
    print_validation,
    validate_runtime_evidence,
)


VALIDATION_LOG = "runtime-evidence-validation.log"
SUMMARY_FILE = "runtime-summary.txt"
MANIFEST_FILE = "runtime-checksums.sha256"

PROTECTED_FILES = (
    *EVIDENCE_FILES,
    VALIDATION_LOG,
    SUMMARY_FILE,
)

GENERATED_FILES = (
    VALIDATION_LOG,
    SUMMARY_FILE,
    MANIFEST_FILE,
)


class FinalizationError(RuntimeError):
    """Raised when runtime evidence cannot be finalized."""


def validate_audit_directory(audit_dir: Path) -> Path:
    """Require a regular audit directory with secure permissions."""

    audit_dir = Path(audit_dir).expanduser()

    metadata = audit_dir.lstat()

    if not stat.S_ISDIR(metadata.st_mode):
        raise FinalizationError(
            "Audit path must be a regular directory"
        )

    if stat.S_IMODE(metadata.st_mode) != 0o700:
        raise FinalizationError(
            "Audit directory permissions must be 700"
        )

    return audit_dir.resolve(strict=True)


def validate_expected_sha(expected_sha: str) -> None:
    """Require a lowercase SHA-256 artifact identity."""

    if not SHA256_PATTERN.fullmatch(expected_sha):
        raise FinalizationError(
            "Invalid expected artifact SHA-256"
        )


def file_sha256(path: Path) -> str:
    """Hash a bounded, regular and securely permissioned file."""

    metadata = path.lstat()

    if not stat.S_ISREG(metadata.st_mode):
        raise FinalizationError(
            f"Not a regular evidence file: {path.name}"
        )

    if stat.S_IMODE(metadata.st_mode) != 0o600:
        raise FinalizationError(
            f"Insecure evidence permissions: {path.name}"
        )

    if not 0 < metadata.st_size <= MAX_EVIDENCE_BYTES:
        raise FinalizationError(
            f"Invalid evidence size: {path.name}"
        )

    with path.open("rb") as handle:
        return hashlib.file_digest(
            handle, "sha256"
        ).hexdigest()


def snapshot_evidence(
    audit_dir: Path,
    filenames: tuple[str, ...],
) -> dict[str, str]:
    """Record SHA-256 identities for required evidence files."""

    return {
        name: file_sha256(audit_dir / name)
        for name in filenames
    }


def ensure_outputs_absent(audit_dir: Path) -> None:
    """Reject existing output files, including dangling symlinks."""

    for name in GENERATED_FILES:
        path = audit_dir / name

        if os.path.lexists(path):
            raise FinalizationError(
                f"Acceptance output already exists: {name}"
            )


def write_new_file(
    path: Path,
    content: str,
    created: list[Path],
) -> None:
    """Create a secure output without replacing existing files."""

    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600,
    )

    created.append(path)

    with os.fdopen(
        descriptor,
        "w",
        encoding="utf-8",
        newline="\n",
    ) as handle:
        os.fchmod(handle.fileno(), 0o600)
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())


def render_validation_log(
    result: ValidationResult,
) -> str:
    """Reuse the production validator's report formatter."""

    output = io.StringIO()

    with contextlib.redirect_stdout(output):
        print_validation(result)

    return output.getvalue()


def render_summary(
    result: ValidationResult,
    expected_sha: str,
) -> str:
    """Build a deterministic-format acceptance summary."""

    if not result.passed:
        raise FinalizationError(
            "Cannot summarize failed runtime evidence"
        )

    if result.artifact_sha256 != expected_sha:
        raise FinalizationError(
            "Validated artifact identity mismatch"
        )

    if result.suite_count != 5:
        raise FinalizationError(
            "Expected five successful regression suites"
        )

    if (
        not math.isfinite(result.total_duration)
        or result.total_duration < 0
    ):
        raise FinalizationError(
            "Invalid total suite duration"
        )

    finalized = datetime.now(timezone.utc).isoformat()

    lines = (
        "AgentCore runtime acceptance summary",
        "Status: PASS",
        f"Finalized UTC: {finalized}",
        f"Artifact SHA-256: {result.artifact_sha256}",
        f"Regression suites: {result.suite_count}/5",
        f"Total suite duration: {result.total_duration:.3f}s",
        (
            f"Acceptance checks: "
            f"{result.passed_count}/{len(result.checks)}"
        ),
        f"Failed checks: {result.failed_count}",
        f"Original evidence files: {len(EVIDENCE_FILES)}",
        f"Manifest entries: {len(PROTECTED_FILES)}",
        "Evidence validation: PASS",
        "AWS deployment: NOT PERFORMED",
    )

    return "\n".join(lines) + "\n"


def render_manifest(
    checksums: dict[str, str],
) -> str:
    """Produce a portable SHA-256 manifest."""

    if set(checksums) != set(PROTECTED_FILES):
        raise FinalizationError(
            "Unexpected manifest file inventory"
        )

    return "".join(
        f"{checksums[name]}  {name}\n"
        for name in PROTECTED_FILES
    )


def verify_manifest(audit_dir: Path) -> int:
    """Verify exact manifest inventory and all protected files."""

    audit_dir = validate_audit_directory(audit_dir)

    manifest = audit_dir / MANIFEST_FILE

    file_sha256(manifest)

    lines = manifest.read_text(
        encoding="utf-8"
    ).splitlines()

    if len(lines) != len(PROTECTED_FILES):
        raise FinalizationError(
            "Incorrect manifest entry count"
        )

    for line, expected_name in zip(
        lines, PROTECTED_FILES, strict=True
    ):
        digest, separator, name = line.partition("  ")

        if (
            separator != "  "
            or not SHA256_PATTERN.fullmatch(digest)
            or name != expected_name
        ):
            raise FinalizationError(
                f"Invalid manifest entry: {expected_name}"
            )

        actual = file_sha256(audit_dir / name)

        if actual != digest:
            raise FinalizationError(
                f"Evidence checksum mismatch: {name}"
            )

    return len(PROTECTED_FILES)


def finalize_runtime_evidence(
    audit_dir: Path,
    expected_sha: str,
) -> ValidationResult:
    """Validate evidence and create verified acceptance records."""

    validate_expected_sha(expected_sha)

    audit_dir = validate_audit_directory(audit_dir)

    ensure_outputs_absent(audit_dir)

    original = snapshot_evidence(
        audit_dir,
        EVIDENCE_FILES,
    )

    result = validate_runtime_evidence(
        audit_dir,
        expected_sha,
    )

    if not result.passed:
        raise FinalizationError(
            f"Runtime evidence rejected: "
            f"{result.failed_count} failed checks"
        )

    if snapshot_evidence(
        audit_dir, EVIDENCE_FILES
    ) != original:
        raise FinalizationError(
            "Original evidence changed during validation"
        )

    created: list[Path] = []

    try:
        write_new_file(
            audit_dir / VALIDATION_LOG,
            render_validation_log(result),
            created,
        )

        write_new_file(
            audit_dir / SUMMARY_FILE,
            render_summary(result, expected_sha),
            created,
        )

        checksums = snapshot_evidence(
            audit_dir,
            PROTECTED_FILES,
        )

        if any(
            checksums[name] != digest
            for name, digest in original.items()
        ):
            raise FinalizationError(
                "Original evidence changed during finalization"
            )

        write_new_file(
            audit_dir / MANIFEST_FILE,
            render_manifest(checksums),
            created,
        )

        verified = verify_manifest(audit_dir)

        if verified != len(PROTECTED_FILES):
            raise FinalizationError(
                "Incomplete manifest verification"
            )

    except (Exception, KeyboardInterrupt):
        for path in reversed(created):
            try:
                path.unlink()
            except OSError as error:
                print(
                    f"Unable to remove partial output: "
                    f"{path.name}: {error}",
                    file=sys.stderr,
                )

        raise

    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
    )

    parser.add_argument(
        "--audit-dir",
        required=True,
        type=Path,
    )

    parser.add_argument(
        "--expected-sha",
        help="Expected artifact SHA-256",
    )

    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Verify an existing checksum manifest",
    )

    args = parser.parse_args(argv)

    if args.verify_only:
        if args.expected_sha is not None:
            parser.error(
                "--expected-sha is not used with --verify-only"
            )

    elif (
        args.expected_sha is None
        or not SHA256_PATTERN.fullmatch(args.expected_sha)
    ):
        parser.error(
            "--expected-sha must contain "
            "64 lowercase hexadecimal characters"
        )

    try:
        if args.verify_only:
            count = verify_manifest(args.audit_dir)

            print(f"Manifest entries verified: {count}")
            print("RUNTIME EVIDENCE MANIFEST: PASS")

            return 0

        result = finalize_runtime_evidence(
            args.audit_dir,
            args.expected_sha,
        )

        print(f"Regression suites: {result.suite_count}/5")
        print(
            f"Acceptance checks: "
            f"{result.passed_count}/{len(result.checks)}"
        )
        print(f"Failed checks: {result.failed_count}")
        print(f"Manifest entries verified: {len(PROTECTED_FILES)}")
        print(f"Runtime audit directory: {args.audit_dir}")
        print("RUNTIME EVIDENCE FINALIZATION: PASS")

        return 0

    except (
        FinalizationError,
        OSError,
        UnicodeError,
    ) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        print("RUNTIME EVIDENCE FINALIZATION: FAIL")

        return 1


if __name__ == "__main__":
    raise SystemExit(main())
