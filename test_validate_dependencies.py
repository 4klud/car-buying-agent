"""Unit tests for AgentCore dependency validation."""

import io
import tempfile
import unittest

from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from validate_dependencies import (
    TARGET_ENVIRONMENT,
    ValidationResult,
    load_constraints,
    main,
    print_validation,
    read_installed_dependencies,
    validate_dependencies,
)


class TestValidateDependencies(unittest.TestCase):
    """Test locked dependency validation using local fixtures."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.root = Path(self.temp_dir.name)
        self.constraints = self.root / "constraints.txt"
        self.staging = self.root / "staging"

        self.staging.mkdir()

    def write_constraints(self, content):
        """Create a temporary constraints file."""

        self.constraints.write_text(
            content,
            encoding="utf-8",
        )

        return self.constraints

    def add_package(
        self,
        name,
        version,
        directory=None,
        metadata=None,
    ):
        """Create simulated installed package metadata."""

        directory = directory or (
            f"{name.replace('-', '_')}-{version}.dist-info"
        )

        package_dir = self.staging / directory
        package_dir.mkdir()

        if metadata is None:
            metadata = (
                "Metadata-Version: 2.1\n"
                f"Name: {name}\n"
                f"Version: {version}\n"
            )

        (package_dir / "METADATA").write_text(
            metadata,
            encoding="utf-8",
        )

    # ----------------------------------------
    # Constraint parsing
    # ----------------------------------------

    def test_valid_exact_constraints(self):
        self.write_constraints(
            "boto3==1.43.126\n"
            "strands-agents==1.62.0\n"
        )

        expected, excluded, errors = load_constraints(
            self.constraints
        )

        self.assertEqual(len(expected), 2)
        self.assertEqual(
            str(expected["boto3"]),
            "==1.43.126",
        )
        self.assertEqual(excluded, [])
        self.assertEqual(errors, [])

    def test_comments_and_blank_lines(self):
        self.write_constraints(
            "# Generated constraints\n"
            "\n"
            "boto3==1.43.126\n"
            "    \n"
            "# End of file\n"
        )

        expected, _, errors = load_constraints(
            self.constraints
        )

        self.assertEqual(len(expected), 1)
        self.assertEqual(errors, [])

    def test_package_name_normalization(self):
        self.write_constraints(
            "PyYAML==6.0.3\n"
            "pydantic_core==2.50.4\n"
        )

        expected, _, errors = load_constraints(
            self.constraints
        )

        self.assertIn("pyyaml", expected)
        self.assertIn("pydantic-core", expected)
        self.assertEqual(errors, [])

    def test_non_exact_constraints_rejected(self):
        self.write_constraints(
            "boto3>=1.0\n"
            "requests~=2.0\n"
            "pydantic==2.*\n"
            "uvicorn\n"
        )

        expected, _, errors = load_constraints(
            self.constraints
        )

        self.assertEqual(expected, {})

        non_exact = [
            error for error in errors
            if "Non-exact constraint" in error
        ]

        self.assertEqual(len(non_exact), 4)

    def test_invalid_constraint_rejected(self):
        self.write_constraints(
            "not a valid requirement !!!\n"
        )

        expected, _, errors = load_constraints(
            self.constraints
        )

        self.assertEqual(expected, {})
        self.assertTrue(
            any(
                "Invalid constraint" in error
                for error in errors
            )
        )

    def test_duplicate_constraints_rejected(self):
        self.write_constraints(
            "PyYAML==6.0.3\n"
            "pyyaml==6.0.3\n"
        )

        expected, _, errors = load_constraints(
            self.constraints
        )

        self.assertEqual(len(expected), 1)
        self.assertIn(
            "Duplicate constraint: pyyaml",
            errors,
        )

    def test_empty_constraints_rejected(self):
        self.write_constraints(
            "# No dependencies\n\n"
        )

        expected, _, errors = load_constraints(
            self.constraints
        )

        self.assertEqual(expected, {})
        self.assertIn(
            "No applicable locked dependencies found",
            errors,
        )

    # ----------------------------------------
    # Platform marker evaluation
    # ----------------------------------------

    def test_linux_platform_marker_included(self):
        self.write_constraints(
            'cffi==2.1.1; sys_platform == "linux"\n'
        )

        expected, excluded, errors = load_constraints(
            self.constraints
        )

        self.assertIn("cffi", expected)
        self.assertEqual(excluded, [])
        self.assertEqual(errors, [])

    def test_non_linux_dependencies_excluded(self):
        self.write_constraints(
            "boto3==1.43.126\n"
            'pywin32==312; sys_platform == "win32"\n'
            'httpx2-jsfetch==1.0; '
            'sys_platform == "emscripten"\n'
        )

        expected, excluded, errors = load_constraints(
            self.constraints
        )

        self.assertEqual(len(expected), 1)
        self.assertEqual(len(excluded), 2)
        self.assertNotIn("pywin32", expected)
        self.assertNotIn("httpx2-jsfetch", expected)
        self.assertEqual(errors, [])

    def test_custom_target_environment(self):
        self.write_constraints(
            'demo==1.0; python_version == "3.13"\n'
            'demo==2.0; python_version == "3.14"\n'
        )

        environment = {
            **TARGET_ENVIRONMENT,
            "python_version": "3.13",
            "python_full_version": "3.13.0",
            "implementation_version": "3.13.0",
        }

        expected, excluded, errors = load_constraints(
            self.constraints,
            environment,
        )

        self.assertEqual(
            str(expected["demo"]),
            "==1.0",
        )
        self.assertEqual(len(excluded), 1)
        self.assertEqual(errors, [])

    # ----------------------------------------
    # Installed package metadata
    # ----------------------------------------

    def test_valid_installed_metadata(self):
        self.add_package("boto3", "1.43.126")

        installed, errors = read_installed_dependencies(
            self.staging
        )

        self.assertEqual(
            str(installed["boto3"]),
            "1.43.126",
        )
        self.assertEqual(errors, [])

    def test_missing_staging_directory(self):
        installed, errors = read_installed_dependencies(
            self.root / "missing-staging"
        )

        self.assertEqual(installed, {})
        self.assertTrue(
            any(
                "Staging directory missing" in error
                for error in errors
            )
        )

    def test_empty_staging_directory(self):
        installed, errors = read_installed_dependencies(
            self.staging
        )

        self.assertEqual(installed, {})
        self.assertIn(
            "No installed dependency metadata found",
            errors,
        )

    def test_duplicate_installed_metadata(self):
        self.add_package(
            "demo",
            "1.0",
            directory="demo-1.0.dist-info",
        )

        self.add_package(
            "demo",
            "2.0",
            directory="demo-2.0.dist-info",
        )

        installed, errors = read_installed_dependencies(
            self.staging
        )

        self.assertEqual(len(installed), 1)
        self.assertIn(
            "Duplicate installed package: demo",
            errors,
        )

    def test_invalid_installed_metadata(self):
        self.add_package(
            "demo",
            "1.0",
            metadata=(
                "Metadata-Version: 2.1\n"
                "Name: demo\n"
            ),
        )

        installed, errors = read_installed_dependencies(
            self.staging
        )

        self.assertEqual(installed, {})
        self.assertIn(
            "Invalid package metadata",
            errors,
        )

    # ----------------------------------------
    # Dependency comparison
    # ----------------------------------------

    def test_matching_dependencies_pass(self):
        self.write_constraints(
            "boto3==1.43.126\n"
            "strands-agents==1.62.0\n"
        )

        self.add_package("boto3", "1.43.126")
        self.add_package("strands-agents", "1.62.0")

        result = validate_dependencies(
            self.constraints,
            self.staging,
        )

        self.assertTrue(result.passed)
        self.assertEqual(result.expected_count, 2)
        self.assertEqual(result.installed_count, 2)
        self.assertEqual(len(result.matched), 2)

    def test_missing_dependency_fails(self):
        self.write_constraints(
            "boto3==1.43.126\n"
            "requests==2.34.2\n"
        )

        self.add_package("boto3", "1.43.126")

        result = validate_dependencies(
            self.constraints,
            self.staging,
        )

        self.assertFalse(result.passed)
        self.assertEqual(
            result.missing,
            ["requests==2.34.2"],
        )

    def test_version_mismatch_fails(self):
        self.write_constraints(
            "boto3==1.43.126\n"
        )

        self.add_package("boto3", "1.44.19")

        result = validate_dependencies(
            self.constraints,
            self.staging,
        )

        self.assertFalse(result.passed)
        self.assertEqual(len(result.mismatched), 1)

        self.assertIn(
            "expected ==1.43.126",
            result.mismatched[0],
        )

        self.assertIn(
            "installed 1.44.19",
            result.mismatched[0],
        )

    def test_unexpected_dependency_fails(self):
        self.write_constraints(
            "boto3==1.43.126\n"
        )

        self.add_package("boto3", "1.43.126")
        self.add_package("requests", "2.34.2")

        result = validate_dependencies(
            self.constraints,
            self.staging,
        )

        self.assertFalse(result.passed)
        self.assertEqual(
            result.unexpected,
            ["requests==2.34.2"],
        )

    def test_prerelease_version_matches(self):
        self.write_constraints(
            "opentelemetry-distro==0.66b1\n"
        )

        self.add_package(
            "opentelemetry-distro",
            "0.66b1",
        )

        result = validate_dependencies(
            self.constraints,
            self.staging,
        )

        self.assertTrue(result.passed)
        self.assertEqual(len(result.matched), 1)

    # ----------------------------------------
    # Command-line behavior
    # ----------------------------------------

    def test_successful_validation_output(self):
        result = ValidationResult(
            expected_count=1,
            installed_count=1,
            matched=["demo==1.0"],
        )

        output = io.StringIO()

        with redirect_stdout(output):
            exit_code = print_validation(
                result,
                verbose=True,
            )

        self.assertEqual(exit_code, 0)

        self.assertIn(
            "[PASS] demo==1.0",
            output.getvalue(),
        )

        self.assertIn(
            "DEPENDENCY PARITY: PASS",
            output.getvalue(),
        )

    def test_failed_validation_output(self):
        result = ValidationResult(
            expected_count=1,
            missing=["demo==1.0"],
        )

        output = io.StringIO()

        with redirect_stdout(output):
            exit_code = print_validation(result)

        self.assertEqual(exit_code, 1)

        self.assertIn(
            "[MISSING] demo==1.0",
            output.getvalue(),
        )

        self.assertIn(
            "DEPENDENCY PARITY: FAIL",
            output.getvalue(),
        )

    def test_cli_success_exit_code(self):
        self.write_constraints("demo==1.0\n")
        self.add_package("demo", "1.0")

        arguments = [
            "validate_dependencies.py",
            "--constraints",
            str(self.constraints),
            "--staging-dir",
            str(self.staging),
        ]

        with patch("sys.argv", arguments):
            with redirect_stdout(io.StringIO()):
                exit_code = main()

        self.assertEqual(exit_code, 0)

    def test_cli_missing_constraints_exit_code(self):
        arguments = [
            "validate_dependencies.py",
            "--constraints",
            str(self.root / "missing.txt"),
            "--staging-dir",
            str(self.staging),
        ]

        output = io.StringIO()

        with patch("sys.argv", arguments):
            with redirect_stdout(output):
                exit_code = main()

        self.assertEqual(exit_code, 1)

        self.assertIn(
            "Dependency validation error:",
            output.getvalue(),
        )


    # ----------------------------------------
    # Dependency validator hardening
    # ----------------------------------------

    def test_direct_url_constraint_rejected(self):
        self.write_constraints(
            "demo @ https://example.com/demo.whl\n"
        )

        expected, _, errors = load_constraints(
            self.constraints
        )

        self.assertEqual(expected, {})
        self.assertTrue(
            any(
                "Non-exact constraint" in error
                for error in errors
            )
        )

    def test_constraint_with_extras_rejected(self):
        self.write_constraints(
            "demo[security]==1.0\n"
        )

        expected, _, errors = load_constraints(
            self.constraints
        )

        self.assertEqual(expected, {})
        self.assertTrue(
            any(
                "Non-exact constraint" in error
                for error in errors
            )
        )

    def test_invalid_installed_version_rejected(self):
        self.add_package(
            "demo",
            "1.0",
            metadata=(
                "Metadata-Version: 2.1\n"
                "Name: demo\n"
                "Version: invalid-version\n"
            ),
        )

        installed, errors = read_installed_dependencies(
            self.staging
        )

        self.assertEqual(installed, {})
        self.assertTrue(
            any(
                "Invalid package version" in error
                for error in errors
            )
        )

    def test_unexpected_local_version_rejected(self):
        self.write_constraints("demo==1.0\n")
        self.add_package("demo", "1.0+custom")

        result = validate_dependencies(
            self.constraints,
            self.staging,
        )

        self.assertFalse(result.passed)
        self.assertEqual(len(result.mismatched), 1)

    def test_explicit_local_version_matches(self):
        self.write_constraints("demo==1.0+custom\n")
        self.add_package("demo", "1.0+custom")

        result = validate_dependencies(
            self.constraints,
            self.staging,
        )

        self.assertTrue(result.passed)

    def test_normalized_version_matches(self):
        self.write_constraints("demo==1.0\n")
        self.add_package("demo", "1.0.0")

        result = validate_dependencies(
            self.constraints,
            self.staging,
        )

        self.assertTrue(result.passed)

    def test_undefined_platform_markers_rejected(self):
        self.write_constraints(
            'demo==1.0; platform_release == "5.10"\n'
            'other==2.0; platform_version == "test"\n'
        )

        expected, _, errors = load_constraints(
            self.constraints
        )

        self.assertEqual(expected, {})

        marker_errors = [
            error for error in errors
            if "Undefined target markers" in error
        ]

        self.assertEqual(len(marker_errors), 2)

    def test_explicit_target_marker_override(self):
        self.write_constraints(
            'demo==1.0; platform_release == "5.10" '
            'and sys_platform == "linux"\n'
        )

        expected, excluded, errors = load_constraints(
            self.constraints,
            environment={
                "platform_release": "5.10",
            },
        )

        self.assertIn("demo", expected)
        self.assertEqual(excluded, [])
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
