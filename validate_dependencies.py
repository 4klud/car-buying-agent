"""Validate locked AgentCore runtime dependency versions."""

import argparse
import re
from dataclasses import dataclass, field
from importlib.metadata import distributions
from pathlib import Path

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import Version


PROJECT_ROOT = Path(__file__).resolve().parent

STAGING_DIR = (
    PROJECT_ROOT
    / "agentcore"
    / ".cache"
    / "carbuyingruntime"
    / "staging"
)

TARGET_ENVIRONMENT = {
    "implementation_name": "cpython",
    "implementation_version": "3.14.0",
    "os_name": "posix",
    "platform_machine": "aarch64",
    "platform_python_implementation": "CPython",
    "platform_system": "Linux",
    "python_full_version": "3.14.0",
    "python_version": "3.14",
    "sys_platform": "linux",
    "extra": "",
}


@dataclass
class ValidationResult:
    """Represent dependency validation findings."""

    expected_count: int = 0
    installed_count: int = 0

    matched: list[str] = field(default_factory=list)
    excluded: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    mismatched: list[str] = field(default_factory=list)
    unexpected: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        """Return whether dependency validation succeeded."""

        return (
            self.expected_count > 0
            and len(self.matched) == self.expected_count
            and not self.missing
            and not self.mismatched
            and not self.unexpected
            and not self.errors
        )


def load_constraints(
    constraints_path: Path,
    environment: dict[str, str] | None = None,
) -> tuple[
    dict[str, SpecifierSet],
    list[str],
    list[str],
]:
    """Load applicable exact dependency version constraints."""

    target = {
        **TARGET_ENVIRONMENT,
        **(environment or {}),
    }

    expected = {}
    excluded = []
    errors = []

    for number, line in enumerate(
        constraints_path.read_text(
            encoding="utf-8"
        ).splitlines(),
        start=1,
    ):
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        try:
            requirement = Requirement(line)

            if requirement.marker:
                marker_text = str(requirement.marker)

                unknown_markers = [
                    name
                    for name in (
                        "platform_release",
                        "platform_version",
                    )
                    if name not in target
                    and re.search(
                        rf"\b{name}\b",
                        marker_text,
                    )
                ]

                if unknown_markers:
                    errors.append(
                        f"Undefined target markers at line "
                        f"{number}: "
                        f"{', '.join(unknown_markers)}"
                    )
                    continue

            if (
                requirement.marker
                and not requirement.marker.evaluate(
                    environment=target
                )
            ):
                excluded.append(str(requirement))
                continue

            name = canonicalize_name(requirement.name)

            specifiers = list(requirement.specifier)

            if (
                requirement.url
                or requirement.extras
                or len(specifiers) != 1
                or specifiers[0].operator != "=="
                or "*" in specifiers[0].version
            ):
                errors.append(
                    f"Non-exact constraint at line "
                    f"{number}: {line}"
                )
                continue

            if name in expected:
                errors.append(
                    f"Duplicate constraint: {name}"
                )
                continue

            expected[name] = requirement.specifier

        except ValueError as error:
            errors.append(
                f"Invalid constraint at line "
                f"{number}: {error}"
            )

    if not expected:
        errors.append(
            "No applicable locked dependencies found"
        )

    return expected, excluded, errors


def read_installed_dependencies(
    staging_dir: Path,
) -> tuple[dict[str, Version], list[str]]:
    """Read installed dependency names and versions."""

    installed = {}
    errors = []

    if not staging_dir.is_dir():
        return {}, [
            f"Staging directory missing: {staging_dir}"
        ]

    for distribution in distributions(
        path=[str(staging_dir)]
    ):
        name = distribution.metadata.get("Name")
        version = distribution.metadata.get("Version")

        if not name or not version:
            errors.append("Invalid package metadata")
            continue

        name = canonicalize_name(name)

        if name in installed:
            errors.append(
                f"Duplicate installed package: {name}"
            )
            continue

        try:
            installed[name] = Version(version)

        except ValueError:
            errors.append(
                f"Invalid package version: "
                f"{name}=={version}"
            )

    if not installed:
        errors.append(
            "No installed dependency metadata found"
        )

    return installed, errors


def validate_dependencies(
    constraints_path: Path,
    staging_dir: Path = STAGING_DIR,
    environment: dict[str, str] | None = None,
) -> ValidationResult:
    """Compare installed dependencies with locked versions."""

    expected, excluded, constraint_errors = (
        load_constraints(
            constraints_path,
            environment,
        )
    )

    installed, metadata_errors = (
        read_installed_dependencies(staging_dir)
    )

    result = ValidationResult(
        expected_count=len(expected),
        installed_count=len(installed),
        excluded=excluded,
        errors=constraint_errors + metadata_errors,
    )

    for name, specifier in sorted(expected.items()):
        if name not in installed:
            result.missing.append(
                f"{name}{specifier}"
            )

        elif installed[name] != Version(
            next(iter(specifier)).version
        ):
            result.mismatched.append(
                f"{name}: expected {specifier}, "
                f"installed {installed[name]}"
            )

        else:
            result.matched.append(
                f"{name}=={installed[name]}"
            )

    for name in sorted(
        installed.keys() - expected.keys()
    ):
        result.unexpected.append(
            f"{name}=={installed[name]}"
        )

    return result


def print_validation(
    result: ValidationResult,
    verbose: bool = False,
) -> int:
    """Display validation findings and return an exit code."""

    print("=" * 65)
    print("AGENTCORE LOCKED DEPENDENCY VALIDATION")
    print("=" * 65)

    if verbose:
        for package in result.matched:
            print(f"[PASS] {package}")

    for package in result.excluded:
        print(f"[EXCLUDED] {package}")

    for package in result.missing:
        print(f"[MISSING] {package}")

    for package in result.mismatched:
        print(f"[MISMATCH] {package}")

    for package in result.unexpected:
        print(f"[UNEXPECTED] {package}")

    for error in result.errors:
        print(f"[ERROR] {error}")

    print("\n" + "=" * 65)
    print("DEPENDENCY VALIDATION SUMMARY")
    print("=" * 65)

    print(
        "Applicable locked packages:",
        result.expected_count,
    )

    print(
        "Installed packages:",
        result.installed_count,
    )

    print(
        "Matching versions:",
        len(result.matched),
    )

    print(
        "Platform-excluded requirements:",
        len(result.excluded),
    )

    print("Missing packages:", len(result.missing))

    print(
        "Version mismatches:",
        len(result.mismatched),
    )

    print(
        "Unexpected packages:",
        len(result.unexpected),
    )

    print(
        "Validation errors:",
        len(result.errors),
    )

    print(
        "\nDEPENDENCY PARITY:",
        "PASS" if result.passed else "FAIL",
    )

    return 0 if result.passed else 1


def main() -> int:
    """Run dependency validation from the command line."""

    parser = argparse.ArgumentParser(
        description=(
            "Validate AgentCore runtime dependencies "
            "against exported locked constraints."
        )
    )

    parser.add_argument(
        "--constraints",
        type=Path,
        required=True,
        help="Path to exported locked requirements.",
    )

    parser.add_argument(
        "--staging-dir",
        type=Path,
        default=STAGING_DIR,
        help="Runtime dependency staging directory.",
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Display every matching dependency.",
    )

    args = parser.parse_args()

    try:
        result = validate_dependencies(
            constraints_path=args.constraints,
            staging_dir=args.staging_dir,
        )

        return print_validation(
            result,
            verbose=args.verbose,
        )

    except (OSError, ValueError) as error:
        print(f"Dependency validation error: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
