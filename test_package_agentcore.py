
"""Unit tests for AgentCore runtime packaging and source parity."""

import hashlib
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from package_agentcore import (
    SOURCE_FILES,
    file_checksum,
    validate_source,
    validate_runtime,
    package_runtime,
    print_validation,
    main,
)


class TestPackageAgentCore(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.root = Path(self.temp_dir.name) / "project"
        self.runtime = self.root / "app" / "carbuyingruntime"

        self.root.mkdir()

        for filename in SOURCE_FILES:
            (self.root / filename).write_text(
                f"# Test source: {filename}\n",
                encoding="utf-8",
            )

        self.skill = (
            self.root
            / "skills"
            / "vehicle-evaluation"
            / "SKILL.md"
        )

        self.skill.parent.mkdir(parents=True)

        self.skill.write_text(
            "# Vehicle evaluation skill\n",
            encoding="utf-8",
        )

    def package(self):
        with redirect_stdout(io.StringIO()):
            package_runtime(self.root, self.runtime)

    def test_file_checksum(self):
        source = self.root / "inventory.py"

        expected = hashlib.sha256(
            source.read_bytes()
        ).hexdigest()

        self.assertEqual(file_checksum(source), expected)

    def test_valid_source(self):
        self.assertEqual(validate_source(self.root), [])

    def test_missing_source_module(self):
        (self.root / "inventory.py").unlink()

        errors = validate_source(self.root)

        self.assertIn(
            "Required source file missing: inventory.py",
            errors,
        )

    def test_missing_required_skill(self):
        self.skill.unlink()

        errors = validate_source(self.root)

        self.assertIn(
            "Required vehicle-evaluation skill missing",
            errors,
        )

    def test_valid_runtime_package(self):
        self.package()

        self.assertEqual(
            validate_runtime(self.root, self.runtime),
            [],
        )

    def test_modified_runtime_module(self):
        self.package()

        (self.runtime / "inventory.py").write_text(
            "# Modified runtime inventory\n",
            encoding="utf-8",
        )

        errors = validate_runtime(self.root, self.runtime)

        self.assertIn(
            "Source mismatch: inventory.py",
            errors,
        )

    def test_missing_runtime_module(self):
        self.package()

        (self.runtime / "tools.py").unlink()

        errors = validate_runtime(self.root, self.runtime)

        self.assertIn(
            "Missing runtime file: tools.py",
            errors,
        )

    def test_missing_runtime_skill(self):
        self.package()

        runtime_skill = (
            self.runtime
            / "skills"
            / "vehicle-evaluation"
            / "SKILL.md"
        )

        runtime_skill.unlink()

        errors = validate_runtime(self.root, self.runtime)

        self.assertIn(
            "Missing runtime skill file: "
            "vehicle-evaluation/SKILL.md",
            errors,
        )

    def test_modified_runtime_skill(self):
        self.package()

        runtime_skill = (
            self.runtime
            / "skills"
            / "vehicle-evaluation"
            / "SKILL.md"
        )

        runtime_skill.write_text(
            "# Modified skill\n",
            encoding="utf-8",
        )

        errors = validate_runtime(self.root, self.runtime)

        self.assertIn(
            "Skill source mismatch: "
            "vehicle-evaluation/SKILL.md",
            errors,
        )

    def test_unexpected_runtime_skill(self):
        self.package()

        extra = self.runtime / "skills" / "unexpected.md"

        extra.write_text(
            "# Unexpected skill\n",
            encoding="utf-8",
        )

        errors = validate_runtime(self.root, self.runtime)

        self.assertIn(
            "Unexpected runtime skill file: unexpected.md",
            errors,
        )

    def test_repackage_restores_source_parity(self):
        self.package()

        (self.runtime / "inventory.py").write_text(
            "# Modified inventory\n",
            encoding="utf-8",
        )

        (self.runtime / "tools.py").unlink()

        extra = self.runtime / "skills" / "unexpected.md"
        extra.write_text("# Unexpected\n", encoding="utf-8")

        self.assertTrue(
            validate_runtime(self.root, self.runtime)
        )

        self.package()

        self.assertEqual(
            validate_runtime(self.root, self.runtime),
            [],
        )

        self.assertFalse(extra.exists())

    def test_packaging_rejects_missing_source(self):
        (self.root / "tools.py").unlink()

        with self.assertRaises(FileNotFoundError):
            self.package()

        self.assertFalse(self.runtime.exists())

    def test_validation_success_exit_code(self):
        with redirect_stdout(io.StringIO()):
            result = print_validation([])

        self.assertEqual(result, 0)

    def test_validation_failure_exit_code(self):
        with redirect_stdout(io.StringIO()):
            result = print_validation(
                ["Source mismatch: inventory.py"]
            )

        self.assertEqual(result, 1)

    def test_check_mode_does_not_package(self):
        with (
            patch(
                "sys.argv",
                ["package_agentcore.py", "--check"],
            ),
            patch(
                "package_agentcore.package_runtime"
            ) as mock_package,
            patch(
                "package_agentcore.validate_runtime",
                return_value=[],
            ) as mock_validate,
            redirect_stdout(io.StringIO()),
        ):
            result = main()

        self.assertEqual(result, 0)
        mock_package.assert_not_called()
        mock_validate.assert_called_once()

    def test_check_mode_returns_failure(self):
        with (
            patch(
                "sys.argv",
                ["package_agentcore.py", "--check"],
            ),
            patch(
                "package_agentcore.validate_runtime",
                return_value=["Source mismatch: inventory.py"],
            ),
            redirect_stdout(io.StringIO()),
        ):
            result = main()

        self.assertEqual(result, 1)


if __name__ == "__main__":
    unittest.main()
