"""Validate AgentCore deployment archive integrity and readiness."""

import argparse
import hashlib
import re
import stat

from collections import Counter
from dataclasses import dataclass, field
from email.parser import BytesParser
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile

from packaging.utils import canonicalize_name
from packaging.version import Version

from package_agentcore import (
    PROJECT_ROOT,
    RUNTIME_DIR,
    SOURCE_FILES,
    directory_files,
    file_checksum,
    validate_runtime,
)

from validate_dependencies import (
    STAGING_DIR,
    read_installed_dependencies,
    validate_dependencies,
)


RUNTIME_CONFIG_FILES = [
    "main.py",
    "pyproject.toml",
    "uv.lock",
]

EXCLUDED_DIRECTORIES = {
    ".venv",
    "venv",
    ".git",
    "__pycache__",
    ".aws",
    ".vscode",
    "node_modules",
}

EXCLUDED_ROOT_DIRECTORIES = {
    "sessions",
    "evaluations",
}

EXCLUDED_FILENAMES = {
    ".env",
    "credentials",
    "id_rsa",
    "id_ed25519",
    ".ds_store",
}

EXCLUDED_SUFFIXES = {
    ".key",
    ".pyc",
    ".pyo",
}

PRIVATE_KEY_PATTERN = re.compile(
    rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"
)

CERTIFICATE_BEGIN = b"-----BEGIN CERTIFICATE-----"
CERTIFICATE_END = b"-----END CERTIFICATE-----"

MAX_ARCHIVE_BYTES = 100 * 1024**2
MAX_UNCOMPRESSED_BYTES = 250 * 1024**2
MAX_ENTRY_BYTES = 50 * 1024**2
MAX_ARCHIVE_ENTRIES = 20_000
MAX_COMPRESSION_RATIO = 100


ELF_MAGIC = b"\x7fELF"
ELF_CLASS_64 = 2
ELF_LITTLE_ENDIAN = 1
ELF_MACHINE_AARCH64 = 183


@dataclass
class ArtifactValidationResult:
    """Store artifact validation findings."""

    artifact: str = ""
    sha256: str = ""
    size_bytes: int = 0
    archive_entries: int = 0
    uncompressed_bytes: int = 0
    crc_passed: bool = False

    source_expected: int = 0
    source_matched: int = 0

    staged_dependencies: int = 0
    archived_dependencies: int = 0
    dependencies_matched: int = 0

    pem_files: int = 0
    certificate_count: int = 0

    staged_native_libraries: int = 0
    archived_native_libraries: int = 0
    native_libraries_matched: int = 0

    errors: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        """Return whether all required controls passed."""

        return (
            not self.errors
            and self.crc_passed
            and self.archive_entries > 0
            and self.source_expected > 0
            and self.source_matched == self.source_expected
            and self.staged_dependencies > 0
            and self.dependencies_matched
            == self.staged_dependencies
            == self.archived_dependencies
            and self.staged_native_libraries > 0
            and self.native_libraries_matched
            == self.staged_native_libraries
            == self.archived_native_libraries
        )


def archive_checksum(
    archive: ZipFile,
    filename: str,
) -> str:
    """Calculate SHA-256 without extracting an archive entry."""

    digest = hashlib.sha256()

    with archive.open(filename) as stream:
        for chunk in iter(
            lambda: stream.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def validate_archive_entries(
    archive: ZipFile,
    result: ArtifactValidationResult,
) -> set[str]:
    """Inspect archive paths, duplicates and security exclusions."""

    entries = archive.infolist()

    result.archive_entries = len(entries)

    result.uncompressed_bytes = sum(
        entry.file_size for entry in entries
    )

    if result.archive_entries > MAX_ARCHIVE_ENTRIES:
        result.errors.append(
            "Archive entry count exceeds limit"
        )

    if result.uncompressed_bytes > MAX_UNCOMPRESSED_BYTES:
        result.errors.append(
            "Uncompressed archive size exceeds limit"
        )

    counts = Counter(
        entry.filename for entry in entries
    )

    for filename, count in sorted(counts.items()):
        if count > 1:
            result.errors.append(
                f"Duplicate archive entry: {filename}"
            )

    if not entries:
        result.errors.append("Archive is empty")

    files = set()
    directories = set()

    for entry in entries:
        filename = entry.filename
        raw_name = entry.orig_filename
        path = PurePosixPath(filename)

        if entry.file_size > MAX_ENTRY_BYTES:
            result.errors.append(
                f"Archive entry size exceeds limit: {filename}"
            )

        if entry.file_size > 0:
            if (
                entry.compress_size == 0
                or entry.file_size / entry.compress_size
                > MAX_COMPRESSION_RATIO
            ):
                result.errors.append(
                    f"Archive compression ratio exceeds limit: "
                    f"{filename}"
                )

        raw_parts = filename.rstrip("/").split("/")

        if (
            not filename
            or "\x00" in raw_name
            or path.is_absolute()
            or "\\" in filename
            or any(
                part in {"", ".", ".."}
                for part in raw_parts
            )
            or any(":" in part for part in raw_parts)
        ):
            result.errors.append(
                f"Unsafe archive path: {filename}"
            )
            continue

        parts = tuple(
            part.casefold() for part in path.parts
        )

        mode = entry.external_attr >> 16
        file_type = stat.S_IFMT(mode)

        if stat.S_ISLNK(mode):
            result.errors.append(
                f"Symbolic link detected: {filename}"
            )

        elif file_type not in {
            0,
            stat.S_IFREG,
            stat.S_IFDIR,
        }:
            result.errors.append(
                f"Unsupported archive file type: {filename}"
            )

        if (
            file_type == stat.S_IFDIR
            and not entry.is_dir()
        ) or (
            file_type == stat.S_IFREG
            and entry.is_dir()
        ):
            result.errors.append(
                f"Inconsistent archive entry type: {filename}"
            )

        if entry.is_dir() and entry.file_size != 0:
            result.errors.append(
                f"Directory entry contains data: {filename}"
            )

        if any(
            part in EXCLUDED_DIRECTORIES
            for part in parts
        ):
            result.errors.append(
                f"Excluded directory: {filename}"
            )

        if (
            parts
            and parts[0] in EXCLUDED_ROOT_DIRECTORIES
        ):
            result.errors.append(
                f"Excluded root directory: {filename}"
            )

        basename = path.name.casefold()

        if (
            basename in EXCLUDED_FILENAMES
            or basename.startswith(".env.")
            or path.suffix.casefold()
            in EXCLUDED_SUFFIXES
        ):
            result.errors.append(
                f"Excluded file: {filename}"
            )

        if entry.is_dir():
            directories.add(filename.rstrip("/"))
        else:
            files.add(filename)

    for filename in sorted(files & directories):
        result.errors.append(
            f"File/directory path conflict: {filename}"
        )

    for filename in sorted(files | directories):
        for parent in PurePosixPath(filename).parents:
            if parent.as_posix() in files:
                result.errors.append(
                    f"File/directory path conflict: {filename}"
                )
                break

    return files


def validate_source_files(
    archive: ZipFile,
    files: set[str],
    result: ArtifactValidationResult,
    project_root: Path,
    runtime_dir: Path,
) -> None:
    """Compare archived source with authoritative local files."""

    runtime_errors = validate_runtime(
        project_root,
        runtime_dir,
    )

    result.errors.extend(runtime_errors)

    expected = {
        filename: project_root / filename
        for filename in SOURCE_FILES
    }

    for filename, path in directory_files(
        project_root / "skills"
    ).items():
        expected[f"skills/{filename}"] = path

    for filename in RUNTIME_CONFIG_FILES:
        expected[filename] = runtime_dir / filename

    result.source_expected = len(expected)

    for filename, path in sorted(expected.items()):
        if not path.is_file():
            result.errors.append(
                f"Required local source missing: {filename}"
            )
            continue

        if filename not in files:
            result.errors.append(
                f"Required archive source missing: {filename}"
            )
            continue

        if (
            archive_checksum(archive, filename)
            != file_checksum(path)
        ):
            result.errors.append(
                f"Archive source mismatch: {filename}"
            )
            continue

        result.source_matched += 1

    unexpected_skills = {
        filename
        for filename in files
        if filename.startswith("skills/")
    } - set(expected)

    for filename in sorted(unexpected_skills):
        result.errors.append(
            f"Unexpected archive skill: {filename}"
        )


def read_archive_dependencies(
    archive: ZipFile,
    files: set[str],
) -> tuple[dict[str, Version], list[str]]:
    """Read dependency metadata directly from the archive."""

    installed = {}
    errors = []

    for filename in sorted(files):
        path = PurePosixPath(filename)

        if not filename.endswith(".dist-info/METADATA"):
            continue

        if len(path.parts) != 2:
            errors.append(
                f"Unexpected metadata location: {filename}"
            )
            continue

        metadata = BytesParser().parsebytes(
            archive.read(filename)
        )

        names = metadata.get_all("Name", [])
        versions = metadata.get_all("Version", [])

        if (
            len(names) != 1
            or len(versions) != 1
            or not names[0].strip()
            or not versions[0].strip()
        ):
            errors.append(
                f"Invalid archive metadata: {filename}"
            )
            continue

        name = canonicalize_name(names[0].strip())
        version = versions[0].strip()

        if name in installed:
            errors.append(
                f"Duplicate archive dependency: {name}"
            )
            continue

        try:
            parsed_version = Version(version)

        except ValueError:
            errors.append(
                f"Invalid archive package version: "
                f"{name}=={version}"
            )
            continue

        directory = path.parts[0].removesuffix(
            ".dist-info"
        )

        try:
            directory_name, directory_version = (
                directory.rsplit("-", 1)
            )

            directory_matches = (
                canonicalize_name(directory_name) == name
                and Version(directory_version) == parsed_version
            )

        except ValueError:
            directory_matches = False

        if not directory_matches:
            errors.append(
                f"Dependency metadata directory mismatch: "
                f"{filename}"
            )
            continue

        installed[name] = parsed_version

    if not installed:
        errors.append(
            "No archive dependency metadata found"
        )

    return installed, errors


def validate_archive_dependencies(
    archive: ZipFile,
    files: set[str],
    result: ArtifactValidationResult,
    constraints_path: Path,
    staging_dir: Path,
) -> None:
    """Compare archive dependencies with locked staging."""

    locked_result = validate_dependencies(
        constraints_path=constraints_path,
        staging_dir=staging_dir,
    )

    if not locked_result.passed:
        result.errors.append(
            "Staged locked dependency validation failed"
        )

        for findings in (
            locked_result.errors,
            locked_result.missing,
            locked_result.mismatched,
            locked_result.unexpected,
        ):
            result.errors.extend(
                f"Staging dependency: {finding}"
                for finding in findings
            )

    staged, staging_errors = (
        read_installed_dependencies(staging_dir)
    )

    archived, archive_errors = (
        read_archive_dependencies(archive, files)
    )

    result.errors.extend(staging_errors)
    result.errors.extend(archive_errors)

    result.staged_dependencies = len(staged)
    result.archived_dependencies = len(archived)

    for name, version in sorted(staged.items()):
        if name not in archived:
            result.errors.append(
                f"Missing archive dependency: {name}"
            )

        elif archived[name] != version:
            result.errors.append(
                f"Archive dependency mismatch: {name}: "
                f"staged {version}, "
                f"archived {archived[name]}"
            )

        else:
            result.dependencies_matched += 1

    for name in sorted(
        archived.keys() - staged.keys()
    ):
        result.errors.append(
            f"Unexpected archive dependency: {name}"
        )



def validate_private_key_markers(
    archive: ZipFile,
    files: set[str],
    result: ArtifactValidationResult,
) -> None:
    """Inspect non-PEM files for private key header lines."""

    pattern = re.compile(
        rb"(?:^|\n)[ \t]*-----BEGIN "
        rb"[A-Z0-9 ]{0,64}PRIVATE KEY-----"
        rb"[ \t]*(?:\r?\n|$)"
    )

    for filename in sorted(files):
        if filename.casefold().endswith(".pem"):
            continue

        previous = b""

        with archive.open(filename) as stream:
            while True:
                chunk = stream.read(1024 * 1024)

                if not chunk:
                    break

                content = previous + chunk

                if pattern.search(content):
                    result.errors.append(
                        f"Private key marker detected: {filename}"
                    )
                    break

                previous = content[-256:]


def validate_pem_files(
    archive: ZipFile,
    files: set[str],
    result: ArtifactValidationResult,
) -> None:
    """Inspect PEM files for certificate and private key markers."""

    for filename in sorted(files):
        if not filename.casefold().endswith(".pem"):
            continue

        result.pem_files += 1

        content = archive.read(filename)

        if PRIVATE_KEY_PATTERN.search(content):
            result.errors.append(
                f"Private key marker detected: {filename}"
            )

        begin_count = content.count(CERTIFICATE_BEGIN)
        end_count = content.count(CERTIFICATE_END)

        result.certificate_count += begin_count

        if begin_count == 0:
            result.errors.append(
                f"PEM file has no certificate marker: "
                f"{filename}"
            )

        elif begin_count != end_count:
            result.errors.append(
                f"Unbalanced certificate markers: "
                f"{filename}"
            )


def is_native_library(filename: str) -> bool:
    """Identify supported shared-library filename patterns."""

    name = PurePosixPath(filename).name.casefold()

    return (
        name.endswith((".so", ".dylib", ".dll", ".pyd"))
        or ".so." in name
    )


def is_arm64_elf(header: bytes) -> bool:
    """Check the expected ELF64 little-endian ARM64 header."""

    if len(header) < 64:
        return False

    if header[:4] != ELF_MAGIC:
        return False

    if header[4] != ELF_CLASS_64:
        return False

    if header[5] != ELF_LITTLE_ENDIAN:
        return False

    machine = int.from_bytes(
        header[18:20],
        byteorder="little",
    )

    return machine == ELF_MACHINE_AARCH64


def validate_native_libraries(
    archive: ZipFile,
    files: set[str],
    result: ArtifactValidationResult,
    staging_dir: Path,
) -> None:
    """Validate native library architecture and SHA-256 parity."""

    staged = {
        filename: path
        for filename, path
        in directory_files(staging_dir).items()
        if is_native_library(filename)
    }

    archived = {
        filename
        for filename in files
        if is_native_library(filename)
    }

    result.staged_native_libraries = len(staged)
    result.archived_native_libraries = len(archived)

    if not staged:
        result.errors.append(
            "No staged native libraries found"
        )

    for filename in sorted(staged.keys() - archived):
        result.errors.append(
            f"Missing archive native library: {filename}"
        )

    for filename in sorted(archived - staged.keys()):
        result.errors.append(
            f"Unexpected archive native library: {filename}"
        )

    for filename in sorted(archived):
        with archive.open(filename) as stream:
            header = stream.read(64)

        if not is_arm64_elf(header):
            result.errors.append(
                f"Invalid native library architecture: "
                f"{filename}"
            )
            continue

        if filename not in staged:
            continue

        if (
            archive_checksum(archive, filename)
            != file_checksum(staged[filename])
        ):
            result.errors.append(
                f"Native library checksum mismatch: "
                f"{filename}"
            )
            continue

        result.native_libraries_matched += 1


def validate_artifact(
    artifact: Path,
    constraints_path: Path,
    staging_dir: Path = STAGING_DIR,
    project_root: Path = PROJECT_ROOT,
    runtime_dir: Path = RUNTIME_DIR,
) -> ArtifactValidationResult:
    """Execute all deployment artifact validation controls."""

    result = ArtifactValidationResult(
        artifact=str(artifact)
    )

    if not artifact.is_file():
        result.errors.append(
            f"Artifact missing: {artifact}"
        )
        return result

    if not constraints_path.is_file():
        result.errors.append(
            f"Constraints file missing: {constraints_path}"
        )
        return result

    if not staging_dir.is_dir():
        result.errors.append(
            f"Staging directory missing: {staging_dir}"
        )
        return result

    try:
        result.size_bytes = artifact.stat().st_size

        if result.size_bytes > MAX_ARCHIVE_BYTES:
            result.errors.append(
                "Compressed archive size exceeds limit"
            )
            return result

        result.sha256 = file_checksum(artifact)

        with ZipFile(artifact) as archive:
            files = validate_archive_entries(
                archive,
                result,
            )

            # Do not process ambiguous or prohibited entries.
            if result.errors:
                return result

            bad_file = archive.testzip()

            if bad_file is not None:
                result.errors.append(
                    f"Archive CRC failure: {bad_file}"
                )
                return result

            result.crc_passed = True

            validate_source_files(
                archive,
                files,
                result,
                project_root,
                runtime_dir,
            )

            validate_archive_dependencies(
                archive,
                files,
                result,
                constraints_path,
                staging_dir,
            )

            validate_pem_files(
                archive,
                files,
                result,
            )

            validate_private_key_markers(
                archive,
                files,
                result,
            )

            validate_native_libraries(
                archive,
                files,
                result,
                staging_dir,
            )

        if file_checksum(artifact) != result.sha256:
            result.errors.append(
                "Artifact changed during validation"
            )

    except (
        OSError,
        BadZipFile,
        ValueError,
        RuntimeError,
        NotImplementedError,
    ) as error:
        result.errors.append(
            f"Artifact validation error: {error}"
        )

    return result


def print_validation(
    result: ArtifactValidationResult,
) -> int:
    """Display artifact validation findings and exit status."""

    print("=" * 65)
    print("AGENTCORE DEPLOYMENT ARTIFACT VALIDATION")
    print("=" * 65)

    print("Artifact:", result.artifact)
    print("SHA-256:", result.sha256 or "Unavailable")

    print(
        "Archive size:",
        f"{result.size_bytes / 1024**2:.2f} MiB",
    )

    print("Archive entries:", result.archive_entries)

    print(
        "Uncompressed size:",
        f"{result.uncompressed_bytes / 1024**2:.2f} MiB",
    )

    print(
        "CRC validation:",
        "PASS" if result.crc_passed else "NOT PASSED",
    )

    print("\nSOURCE INTEGRITY")

    print(
        "Matching source files:",
        f"{result.source_matched}/{result.source_expected}",
    )

    print("\nDEPENDENCY INTEGRITY")

    print(
        "Staged dependencies:",
        result.staged_dependencies,
    )

    print(
        "Archived dependencies:",
        result.archived_dependencies,
    )

    print(
        "Matching dependency versions:",
        result.dependencies_matched,
    )

    print("\nCERTIFICATE INSPECTION")

    print("PEM files:", result.pem_files)

    print(
        "Certificate begin markers:",
        result.certificate_count,
    )

    print("\nNATIVE LIBRARY INTEGRITY")

    print(
        "Staged native libraries:",
        result.staged_native_libraries,
    )

    print(
        "Archived native libraries:",
        result.archived_native_libraries,
    )

    print(
        "Matching ARM64 native libraries:",
        result.native_libraries_matched,
    )

    print("\nVALIDATION FINDINGS")

    for error in result.errors:
        print(f"[FAIL] {error}")

    print("Total validation issues:", len(result.errors))

    print(
        "\nARTIFACT VALIDATION:",
        "PASS" if result.passed else "FAIL",
    )

    return 0 if result.passed else 1


def main() -> int:
    """Run the read-only artifact validation CLI."""

    parser = argparse.ArgumentParser(
        description=(
            "Validate AgentCore deployment ZIP integrity."
        )
    )

    parser.add_argument(
        "--artifact",
        type=Path,
        required=True,
        help="Path to the deployment ZIP archive.",
    )

    parser.add_argument(
        "--constraints",
        type=Path,
        required=True,
        help="Path to exported locked dependency constraints.",
    )

    parser.add_argument(
        "--staging-dir",
        type=Path,
        default=STAGING_DIR,
        help="Path to the AgentCore staging directory.",
    )

    args = parser.parse_args()

    result = validate_artifact(
        artifact=args.artifact,
        constraints_path=args.constraints,
        staging_dir=args.staging_dir,
    )

    return print_validation(result)


if __name__ == "__main__":
    raise SystemExit(main())
