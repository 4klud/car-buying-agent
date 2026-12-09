"""Deterministic tests for AgentCore artifact validation."""

import io
import stat
import tempfile
import unittest
import warnings

from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from package_agentcore import (
    SOURCE_FILES,
    package_runtime,
    file_checksum,
)

from validate_artifact import (
    RUNTIME_CONFIG_FILES,
    ArtifactValidationResult,
    archive_checksum,
    is_arm64_elf,
    is_native_library,
    main,
    print_validation,
    validate_artifact,
)


class TestValidateArtifact(unittest.TestCase):
    """Validate deployment artifacts using isolated fixtures."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.root = Path(self.temp_dir.name)
        self.project = self.root / "project"
        self.runtime = self.root / "runtime"
        self.staging = self.root / "staging"

        self.project.mkdir()
        self.runtime.mkdir()
        self.staging.mkdir()

        self.artifact = self.root / "artifact.zip"
        self.constraints = self.root / "constraints.txt"

        self.skill_name = (
            "skills/vehicle-evaluation/SKILL.md"
        )

        self.metadata_name = (
            "demo_package-1.0.dist-info/METADATA"
        )

        self.native_name = (
            "demo.cpython-314-aarch64-linux-gnu.so"
        )

        self.pem_name = "certificates/roots.pem"

        # Create authoritative application source.
        for filename in SOURCE_FILES:
            (self.project / filename).write_text(
                f"# Synthetic source: {filename}\n",
                encoding="utf-8",
            )

        skill = self.project / self.skill_name
        skill.parent.mkdir(parents=True)
        skill.write_text(
            "# Synthetic evaluation skill\n",
            encoding="utf-8",
        )

        with redirect_stdout(io.StringIO()):
            package_runtime(
                project_root=self.project,
                runtime_dir=self.runtime,
            )

        for filename in RUNTIME_CONFIG_FILES:
            (self.runtime / filename).write_text(
                f"# Synthetic config: {filename}\n",
                encoding="utf-8",
            )

        self.constraints.write_text(
            "demo-package==1.0\n",
            encoding="utf-8",
        )

        self.entries = {}

        for filename in SOURCE_FILES:
            self.entries[filename] = (
                self.project / filename
            ).read_bytes()

        self.entries[self.skill_name] = (
            skill.read_bytes()
        )

        for filename in RUNTIME_CONFIG_FILES:
            self.entries[filename] = (
                self.runtime / filename
            ).read_bytes()

        metadata = self.make_metadata(
            "demo-package",
            "1.0",
        )

        self.write_staging(
            self.metadata_name,
            metadata,
        )

        self.entries[self.metadata_name] = metadata

        native = self.make_elf()

        self.write_staging(
            self.native_name,
            native,
        )

        self.entries[self.native_name] = native

        self.entries[self.pem_name] = (
            b"-----BEGIN CERTIFICATE-----\n"
            b"SYNTHETIC_TEST_CERTIFICATE\n"
            b"-----END CERTIFICATE-----\n"
        )

    @staticmethod
    def make_metadata(name, version):
        """Create synthetic package metadata."""

        return (
            "Metadata-Version: 2.1\n"
            f"Name: {name}\n"
            f"Version: {version}\n\n"
        ).encode("utf-8")

    @staticmethod
    def make_elf(
        machine=183,
        elf_class=2,
        endian=1,
    ):
        """Create a synthetic ELF header for static tests."""

        header = bytearray(64)

        header[:4] = b"\x7fELF"
        header[4] = elf_class
        header[5] = endian
        header[6] = 1

        header[18:20] = machine.to_bytes(
            2,
            byteorder="little",
        )

        return bytes(header)

    def write_staging(self, filename, content):
        """Write a fixture into the staging directory."""

        path = self.staging / filename
        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        path.write_bytes(content)

    def build_archive(self):
        """Create an archive from the current fixture entries."""

        with ZipFile(self.artifact, "w") as archive:
            for filename, content in self.entries.items():
                archive.writestr(
                    filename,
                    content,
                )

    def run_validation(self):
        """Execute validation against isolated test paths."""

        return validate_artifact(
            artifact=self.artifact,
            constraints_path=self.constraints,
            staging_dir=self.staging,
            project_root=self.project,
            runtime_dir=self.runtime,
        )

    def assert_validation_failure(self, message):
        """Require a failed validation and matching finding."""

        result = self.run_validation()

        self.assertFalse(result.passed)

        self.assertTrue(
            any(
                message in error
                for error in result.errors
            ),
            msg=(
                f"Expected finding: {message}\n"
                f"Actual findings: {result.errors}"
            ),
        )

        return result

    # -----------------------------------------------------
    # Archive integrity and security: 12 tests
    # -----------------------------------------------------

    def test_valid_artifact(self):
        self.build_archive()

        result = self.run_validation()

        self.assertTrue(
            result.passed,
            result.errors,
        )

        self.assertTrue(result.crc_passed)
        self.assertEqual(result.source_expected, 15)
        self.assertEqual(result.source_matched, 15)
        self.assertEqual(result.dependencies_matched, 1)
        self.assertEqual(result.native_libraries_matched, 1)
        self.assertEqual(result.pem_files, 1)
        self.assertEqual(result.certificate_count, 1)
        self.assertEqual(result.errors, [])

    def test_missing_artifact(self):
        self.assert_validation_failure(
            "Artifact missing"
        )

    def test_invalid_zip(self):
        self.artifact.write_bytes(
            b"Not a ZIP archive"
        )

        self.assert_validation_failure(
            "Artifact validation error"
        )

    def test_empty_zip(self):
        with ZipFile(self.artifact, "w"):
            pass

        self.assert_validation_failure(
            "Archive is empty"
        )

    def test_duplicate_archive_entry(self):
        self.build_archive()

        with warnings.catch_warnings():
            warnings.simplefilter(
                "ignore",
                UserWarning,
            )

            with ZipFile(
                self.artifact,
                "a",
            ) as archive:
                archive.writestr(
                    "agent.py",
                    b"Duplicate source",
                )

        self.assert_validation_failure(
            "Duplicate archive entry"
        )

    def test_path_traversal_rejected(self):
        self.entries["../outside.txt"] = b"test"
        self.build_archive()

        self.assert_validation_failure(
            "Unsafe archive path"
        )

    def test_absolute_path_rejected(self):
        self.entries["/outside.txt"] = b"test"
        self.build_archive()

        self.assert_validation_failure(
            "Unsafe archive path"
        )

    def test_windows_path_rejected(self):
        self.entries["C:\\outside.txt"] = b"test"
        self.build_archive()

        self.assert_validation_failure(
            "Unsafe archive path"
        )

    def test_symbolic_link_rejected(self):
        self.build_archive()

        link = ZipInfo("unexpected-link")
        link.create_system = 3

        link.external_attr = (
            stat.S_IFLNK | 0o777
        ) << 16

        with ZipFile(
            self.artifact,
            "a",
        ) as archive:
            archive.writestr(
                link,
                "agent.py",
            )

        self.assert_validation_failure(
            "Symbolic link detected"
        )

    def test_excluded_files_rejected(self):
        filenames = [
            ".env",
            ".env.production",
            "credentials",
            "id_rsa",
            "id_ed25519",
            ".DS_Store",
            "private.key",
            "agent.pyc",
        ]

        for filename in filenames:
            with self.subTest(filename=filename):
                self.entries[filename] = b"test"
                self.build_archive()

                self.assert_validation_failure(
                    "Excluded file"
                )

                del self.entries[filename]

    def test_excluded_directories_rejected(self):
        filenames = [
            ".venv/test.txt",
            ".git/config",
            ".aws/config",
            "__pycache__/test.txt",
            "node_modules/test.txt",
            "sessions/test.json",
            "evaluations/report.json",
        ]

        for filename in filenames:
            with self.subTest(filename=filename):
                self.entries[filename] = b"test"
                self.build_archive()

                self.assert_validation_failure(
                    "Excluded"
                )

                del self.entries[filename]

    def test_file_directory_conflict(self):
        self.entries["conflict"] = b"file"
        self.entries["conflict/child.txt"] = b"child"

        self.build_archive()

        self.assert_validation_failure(
            "File/directory path conflict"
        )

    # -----------------------------------------------------
    # Source integrity: 6 tests
    # -----------------------------------------------------

    def test_missing_source_file(self):
        del self.entries["agent.py"]
        self.build_archive()

        self.assert_validation_failure(
            "Required archive source missing"
        )

    def test_modified_source_file(self):
        self.entries["agent.py"] = b"Modified source"
        self.build_archive()

        self.assert_validation_failure(
            "Archive source mismatch"
        )

    def test_missing_skill_file(self):
        del self.entries[self.skill_name]
        self.build_archive()

        self.assert_validation_failure(
            "Required archive source missing"
        )

    def test_modified_skill_file(self):
        self.entries[self.skill_name] = (
            b"Modified skill"
        )

        self.build_archive()

        self.assert_validation_failure(
            "Archive source mismatch"
        )

    def test_unexpected_skill_file(self):
        self.entries["skills/unexpected.md"] = (
            b"Unexpected skill"
        )

        self.build_archive()

        self.assert_validation_failure(
            "Unexpected archive skill"
        )

    def test_modified_runtime_config(self):
        self.entries["uv.lock"] = (
            b"Modified lockfile"
        )

        self.build_archive()

        self.assert_validation_failure(
            "Archive source mismatch: uv.lock"
        )

    # -----------------------------------------------------
    # Dependency integrity: 8 tests
    # -----------------------------------------------------

    def test_missing_archive_dependency(self):
        del self.entries[self.metadata_name]
        self.build_archive()

        self.assert_validation_failure(
            "Missing archive dependency"
        )

    def test_archive_dependency_version_mismatch(self):
        del self.entries[self.metadata_name]

        self.entries[
            "demo_package-2.0.dist-info/METADATA"
        ] = self.make_metadata(
            "demo-package",
            "2.0",
        )

        self.build_archive()

        self.assert_validation_failure(
            "Archive dependency mismatch"
        )

    def test_unexpected_archive_dependency(self):
        self.entries[
            "unexpected-1.0.dist-info/METADATA"
        ] = self.make_metadata(
            "unexpected",
            "1.0",
        )

        self.build_archive()

        self.assert_validation_failure(
            "Unexpected archive dependency"
        )

    def test_duplicate_archive_dependency(self):
        self.entries[
            "demo_package-2.0.dist-info/METADATA"
        ] = self.make_metadata(
            "demo-package",
            "2.0",
        )

        self.build_archive()

        self.assert_validation_failure(
            "Duplicate archive dependency"
        )

    def test_invalid_archive_metadata(self):
        self.entries[self.metadata_name] = (
            b"Metadata-Version: 2.1\n"
            b"Name: demo-package\n"
        )

        self.build_archive()

        self.assert_validation_failure(
            "Invalid archive metadata"
        )

    def test_invalid_archive_version(self):
        self.entries[self.metadata_name] = (
            self.make_metadata(
                "demo-package",
                "invalid-version",
            )
        )

        self.build_archive()

        self.assert_validation_failure(
            "Invalid archive package version"
        )

    def test_unexpected_metadata_location(self):
        self.entries[
            "nested/package-1.0.dist-info/METADATA"
        ] = self.make_metadata(
            "package",
            "1.0",
        )

        self.build_archive()

        self.assert_validation_failure(
            "Unexpected metadata location"
        )

    def test_staged_dependency_lock_mismatch(self):
        self.constraints.write_text(
            "demo-package==9.0\n",
            encoding="utf-8",
        )

        self.build_archive()

        self.assert_validation_failure(
            "Staged locked dependency validation failed"
        )

    # -----------------------------------------------------
    # Certificate inspection: 4 tests
    # -----------------------------------------------------

    def test_valid_certificate_markers(self):
        self.build_archive()

        result = self.run_validation()

        self.assertTrue(result.passed)
        self.assertEqual(result.pem_files, 1)
        self.assertEqual(result.certificate_count, 1)

    def test_private_key_marker_rejected(self):
        self.entries[self.pem_name] += (
            b"\n-----BEGIN PRIVATE KEY-----\n"
            b"SYNTHETIC_PLACEHOLDER\n"
            b"-----END PRIVATE KEY-----\n"
        )

        self.build_archive()

        self.assert_validation_failure(
            "Private key marker detected"
        )

    def test_missing_certificate_marker(self):
        self.entries[self.pem_name] = (
            b"Not a certificate bundle"
        )

        self.build_archive()

        self.assert_validation_failure(
            "PEM file has no certificate marker"
        )

    def test_unbalanced_certificate_markers(self):
        self.entries[self.pem_name] = (
            b"-----BEGIN CERTIFICATE-----\n"
            b"SYNTHETIC_PLACEHOLDER\n"
        )

        self.build_archive()

        self.assert_validation_failure(
            "Unbalanced certificate markers"
        )

    # -----------------------------------------------------
    # Native library validation: 8 tests
    # -----------------------------------------------------

    def test_valid_arm64_elf_header(self):
        self.assertTrue(
            is_arm64_elf(self.make_elf())
        )

    def test_x86_64_elf_rejected(self):
        self.entries[self.native_name] = (
            self.make_elf(machine=62)
        )

        self.build_archive()

        self.assert_validation_failure(
            "Invalid native library architecture"
        )

    def test_invalid_elf_headers_rejected(self):
        headers = [
            b"Not an ELF file",
            b"\x7fELF",
            self.make_elf(elf_class=1),
            self.make_elf(endian=2),
        ]

        for header in headers:
            with self.subTest(header=header):
                self.assertFalse(
                    is_arm64_elf(header)
                )

    def test_missing_native_library(self):
        del self.entries[self.native_name]
        self.build_archive()

        self.assert_validation_failure(
            "Missing archive native library"
        )

    def test_unexpected_native_library(self):
        self.entries["unexpected.so"] = (
            self.make_elf()
        )

        self.build_archive()

        self.assert_validation_failure(
            "Unexpected archive native library"
        )

    def test_native_library_checksum_mismatch(self):
        self.entries[self.native_name] += (
            b"Modified native library"
        )

        self.build_archive()

        self.assert_validation_failure(
            "Native library checksum mismatch"
        )

    def test_no_staged_native_libraries(self):
        (self.staging / self.native_name).unlink()

        del self.entries[self.native_name]

        self.build_archive()

        self.assert_validation_failure(
            "No staged native libraries found"
        )

    def test_native_library_filename_patterns(self):
        for filename in [
            "module.so",
            "libexample.so.1",
            "module.dylib",
            "module.dll",
            "module.pyd",
        ]:
            with self.subTest(filename=filename):
                self.assertTrue(
                    is_native_library(filename)
                )

        self.assertFalse(
            is_native_library("module.py")
        )

    # -----------------------------------------------------
    # CLI and validation results: 6 tests
    # -----------------------------------------------------

    def test_missing_constraints(self):
        self.build_archive()
        self.constraints.unlink()

        self.assert_validation_failure(
            "Constraints file missing"
        )

    def test_missing_staging_directory(self):
        self.build_archive()

        result = validate_artifact(
            artifact=self.artifact,
            constraints_path=self.constraints,
            staging_dir=self.root / "missing",
            project_root=self.project,
            runtime_dir=self.runtime,
        )

        self.assertFalse(result.passed)

        self.assertTrue(
            any(
                "Staging directory missing" in error
                for error in result.errors
            )
        )

    def test_successful_validation_output(self):
        self.build_archive()

        result = self.run_validation()

        output = io.StringIO()

        with redirect_stdout(output):
            exit_code = print_validation(result)

        self.assertEqual(exit_code, 0)

        self.assertIn(
            "ARTIFACT VALIDATION: PASS",
            output.getvalue(),
        )

    def test_failed_validation_output(self):
        result = ArtifactValidationResult(
            errors=["Synthetic validation failure"]
        )

        output = io.StringIO()

        with redirect_stdout(output):
            exit_code = print_validation(result)

        self.assertEqual(exit_code, 1)

        self.assertIn(
            "ARTIFACT VALIDATION: FAIL",
            output.getvalue(),
        )

    def test_cli_success_exit_code(self):
        self.build_archive()

        result = self.run_validation()

        self.assertTrue(result.passed)

        arguments = [
            "validate_artifact.py",
            "--artifact",
            str(self.artifact),
            "--constraints",
            str(self.constraints),
            "--staging-dir",
            str(self.staging),
        ]

        with patch("sys.argv", arguments):
            with patch(
                "validate_artifact.validate_artifact",
                return_value=result,
            ) as validator:
                with redirect_stdout(io.StringIO()):
                    exit_code = main()

        self.assertEqual(exit_code, 0)

        validator.assert_called_once_with(
            artifact=self.artifact,
            constraints_path=self.constraints,
            staging_dir=self.staging,
        )

    def test_archive_checksum_matches_source(self):
        self.build_archive()

        with ZipFile(self.artifact) as archive:
            checksum = archive_checksum(
                archive,
                "agent.py",
            )

        self.assertEqual(
            checksum,
            file_checksum(
                self.project / "agent.py"
            ),
        )


    # -----------------------------------------------------
    # Hardened artifact validation: 16 tests
    # -----------------------------------------------------

    def test_actual_archive_crc_corruption(self):
        """Reject an archive with corrupted stored data."""

        import struct

        self.build_archive()

        with ZipFile(self.artifact) as archive:
            entry = archive.getinfo("agent.py")

            self.assertEqual(
                entry.compress_type,
                0,
            )

            header_offset = entry.header_offset

        content = bytearray(
            self.artifact.read_bytes()
        )

        self.assertEqual(
            content[header_offset:header_offset + 4],
            b"PK\x03\x04",
        )

        filename_length, extra_length = (
            struct.unpack_from(
                "<HH",
                content,
                header_offset + 26,
            )
        )

        data_offset = (
            header_offset
            + 30
            + filename_length
            + extra_length
        )

        content[data_offset] ^= 0x01

        self.artifact.write_bytes(content)

        result = self.assert_validation_failure(
            "Archive CRC failure: agent.py"
        )

        self.assertFalse(result.crc_passed)

    def test_compressed_archive_size_limit(self):
        """Reject archives exceeding the compressed limit."""

        self.build_archive()

        with patch(
            "validate_artifact.MAX_ARCHIVE_BYTES",
            self.artifact.stat().st_size - 1,
        ):
            result = self.assert_validation_failure(
                "Compressed archive size exceeds limit"
            )

        self.assertFalse(result.crc_passed)

    def test_uncompressed_archive_size_limit(self):
        """Reject archives exceeding the expanded limit."""

        self.build_archive()

        total_size = sum(
            len(content)
            for content in self.entries.values()
        )

        with patch(
            "validate_artifact.MAX_UNCOMPRESSED_BYTES",
            total_size - 1,
        ):
            result = self.assert_validation_failure(
                "Uncompressed archive size exceeds limit"
            )

        self.assertFalse(result.crc_passed)

    def test_individual_archive_entry_size_limit(self):
        """Reject an oversized individual archive entry."""

        self.entries["oversized.bin"] = b"A" * 1024

        self.build_archive()

        with patch(
            "validate_artifact.MAX_ENTRY_BYTES",
            512,
        ):
            result = self.assert_validation_failure(
                "Archive entry size exceeds limit: "
                "oversized.bin"
            )

        self.assertFalse(result.crc_passed)

    def test_archive_entry_count_limit(self):
        """Reject archives with too many entries."""

        self.build_archive()

        with patch(
            "validate_artifact.MAX_ARCHIVE_ENTRIES",
            len(self.entries) - 1,
        ):
            result = self.assert_validation_failure(
                "Archive entry count exceeds limit"
            )

        self.assertFalse(result.crc_passed)

    def test_archive_compression_ratio_limit(self):
        """Reject excessively compressed archive entries."""

        from zipfile import ZIP_DEFLATED

        self.build_archive()

        with ZipFile(
            self.artifact,
            "a",
            compression=ZIP_DEFLATED,
        ) as archive:
            archive.writestr(
                "highly-compressed.bin",
                b"A" * 16384,
            )

        with patch(
            "validate_artifact.MAX_COMPRESSION_RATIO",
            10,
        ):
            result = self.assert_validation_failure(
                "Archive compression ratio exceeds limit: "
                "highly-compressed.bin"
            )

        self.assertFalse(result.crc_passed)

    def test_explicit_file_directory_conflict(self):
        """Reject a file and directory sharing a path."""

        self.build_archive()

        with ZipFile(self.artifact, "a") as archive:
            archive.writestr(
                "conflict",
                b"Synthetic file",
            )

            archive.writestr(
                "conflict/",
                b"",
            )

        self.assert_validation_failure(
            "File/directory path conflict: conflict"
        )

    def test_inconsistent_archive_entry_type(self):
        """Reject inconsistent Unix entry metadata."""

        self.build_archive()

        entry = ZipInfo("invalid-directory")

        entry.create_system = 3

        entry.external_attr = (
            stat.S_IFDIR | 0o755
        ) << 16

        with ZipFile(self.artifact, "a") as archive:
            archive.writestr(entry, b"")

        self.assert_validation_failure(
            "Inconsistent archive entry type: "
            "invalid-directory"
        )

    def test_directory_entry_contains_data(self):
        """Reject directory entries with nonempty data."""

        self.build_archive()

        with ZipFile(self.artifact, "a") as archive:
            archive.writestr(
                "invalid-directory/",
                b"Unexpected directory data",
            )

        self.assert_validation_failure(
            "Directory entry contains data: "
            "invalid-directory/"
        )

    def test_private_key_outside_pem_rejected(self):
        """Detect private key markers in non-PEM files."""

        self.entries["configuration.txt"] = (
            b"Synthetic configuration\n"
            b"-----BEGIN PRIVATE KEY-----\n"
            b"SYNTHETIC_TEST_DATA\n"
            b"-----END PRIVATE KEY-----\n"
        )

        self.build_archive()

        self.assert_validation_failure(
            "Private key marker detected: "
            "configuration.txt"
        )

    def test_private_key_across_chunk_boundary(self):
        """Detect a key header split across read chunks."""

        chunk_size = 1024 * 1024

        prefix = (
            b"A" * (chunk_size - 11)
            + b"\n"
        )

        marker = (
            b"-----BEGIN RSA PRIVATE KEY-----\n"
        )

        self.assertLess(
            len(prefix),
            chunk_size,
        )

        self.assertGreater(
            len(prefix) + len(marker),
            chunk_size,
        )

        self.entries["boundary-test.txt"] = (
            prefix
            + marker
            + b"SYNTHETIC_TEST_DATA\n"
        )

        self.build_archive()

        self.assert_validation_failure(
            "Private key marker detected: "
            "boundary-test.txt"
        )

    def test_metadata_directory_name_mismatch(self):
        """Reject metadata inconsistent with package name."""

        metadata = self.entries.pop(
            self.metadata_name
        )

        self.entries[
            "different_package-1.0.dist-info/METADATA"
        ] = metadata

        self.build_archive()

        self.assert_validation_failure(
            "Dependency metadata directory mismatch"
        )

    def test_metadata_directory_version_mismatch(self):
        """Reject metadata inconsistent with directory version."""

        metadata = self.entries.pop(
            self.metadata_name
        )

        self.entries[
            "demo_package-2.0.dist-info/METADATA"
        ] = metadata

        self.build_archive()

        self.assert_validation_failure(
            "Dependency metadata directory mismatch"
        )

    def test_missing_local_runtime_source(self):
        """Reject missing generated runtime source."""

        self.build_archive()

        (self.runtime / "agent.py").unlink()

        result = self.assert_validation_failure(
            "agent.py"
        )

        self.assertTrue(
            any(
                "missing" in error.lower()
                and "agent.py" in error
                for error in result.errors
            ),
            result.errors,
        )

    def test_modified_local_runtime_source(self):
        """Reject drift in generated runtime source."""

        self.build_archive()

        (self.runtime / "agent.py").write_text(
            "# Modified runtime source\n",
            encoding="utf-8",
        )

        self.assert_validation_failure(
            "agent.py"
        )

    def test_cli_failure_exit_code(self):
        """Propagate validation failure to the CLI caller."""

        arguments = [
            "validate_artifact.py",
            "--artifact",
            str(self.artifact),
            "--constraints",
            str(self.constraints),
            "--staging-dir",
            str(self.staging),
        ]

        output = io.StringIO()

        # The fixture artifact does not exist.
        self.assertFalse(self.artifact.exists())

        with patch("sys.argv", arguments):
            with redirect_stdout(output):
                exit_code = main()

        self.assertEqual(exit_code, 1)

        self.assertIn(
            "Artifact missing",
            output.getvalue(),
        )

        self.assertIn(
            "ARTIFACT VALIDATION: FAIL",
            output.getvalue(),
        )


if __name__ == "__main__":
    unittest.main()
