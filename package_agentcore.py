
"""Package and validate the car-buying agent for AgentCore Runtime."""

import argparse
import hashlib
import shutil
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
RUNTIME_DIR = PROJECT_ROOT / "app" / "carbuyingruntime"

SOURCE_FILES = [
    "agent.py",
    "agentcore_app.py",
    "buyer_constraints.py",
    "buyer_preferences.py",
    "financing.py",
    "hooks.py",
    "inventory.py",
    "preference_tools.py",
    "session.py",
    "steering.py",
    "tools.py",
]


def file_checksum(path: Path) -> str:
    """Return the SHA-256 checksum of a file."""

    return hashlib.sha256(path.read_bytes()).hexdigest()


def directory_files(directory: Path) -> dict[str, Path]:
    """Return files indexed by their relative paths."""

    return {
        path.relative_to(directory).as_posix(): path
        for path in directory.rglob("*")
        if path.is_file()
    }


def validate_source(project_root: Path) -> list[str]:
    """Identify missing required application source files."""

    errors = []

    for filename in SOURCE_FILES:
        source = project_root / filename

        if not source.is_file():
            errors.append(
                f"Required source file missing: {filename}"
            )

    source_skills = project_root / "skills"

    if not source_skills.is_dir():
        errors.append("Required skills directory missing")
    elif not (
        source_skills / "vehicle-evaluation" / "SKILL.md"
    ).is_file():
        errors.append(
            "Required vehicle-evaluation skill missing"
        )

    return errors


def validate_runtime(
    project_root: Path = PROJECT_ROOT,
    runtime_dir: Path = RUNTIME_DIR,
) -> list[str]:
    """Compare runtime files with authoritative application source."""

    errors = validate_source(project_root)

    if errors:
        return errors

    for filename in SOURCE_FILES:
        source = project_root / filename
        destination = runtime_dir / filename

        if not destination.is_file():
            errors.append(
                f"Missing runtime file: {filename}"
            )
        elif file_checksum(source) != file_checksum(destination):
            errors.append(
                f"Source mismatch: {filename}"
            )

    source_skills = project_root / "skills"
    destination_skills = runtime_dir / "skills"

    if not destination_skills.is_dir():
        errors.append("Runtime skills directory missing")
        return errors

    source_files = directory_files(source_skills)
    runtime_files = directory_files(destination_skills)

    source_paths = set(source_files)
    runtime_paths = set(runtime_files)

    for filename in sorted(source_paths - runtime_paths):
        errors.append(
            f"Missing runtime skill file: {filename}"
        )

    for filename in sorted(runtime_paths - source_paths):
        errors.append(
            f"Unexpected runtime skill file: {filename}"
        )

    for filename in sorted(source_paths & runtime_paths):
        if (
            file_checksum(source_files[filename])
            != file_checksum(runtime_files[filename])
        ):
            errors.append(
                f"Skill source mismatch: {filename}"
            )

    return errors


def package_runtime(
    project_root: Path = PROJECT_ROOT,
    runtime_dir: Path = RUNTIME_DIR,
) -> None:
    """Synchronize application files with the runtime directory."""

    errors = validate_source(project_root)

    if errors:
        raise FileNotFoundError("\n".join(errors))

    runtime_dir.mkdir(parents=True, exist_ok=True)

    for filename in SOURCE_FILES:
        source = project_root / filename
        destination = runtime_dir / filename

        shutil.copy2(source, destination)

        print(f"Copied: {filename}")

    source_skills = project_root / "skills"
    destination_skills = runtime_dir / "skills"

    if destination_skills.exists():
        shutil.rmtree(destination_skills)

    shutil.copytree(source_skills, destination_skills)

    print("Copied: skills/")

    print("\nAgentCore runtime package prepared.")


def print_validation(errors: list[str]) -> int:
    """Display source parity results and return an exit code."""

    print("\n" + "=" * 60)
    print("AGENTCORE SOURCE PARITY VALIDATION")
    print("=" * 60)

    if errors:
        for error in errors:
            print(f"[FAIL] {error}")

        print("\nTotal validation issues:", len(errors))
        print("SOURCE PARITY: FAIL")

        return 1

    print(f"[PASS] All {len(SOURCE_FILES)} Python modules match")
    print("[PASS] Skills directory contents match")
    print("Total validation issues: 0")
    print("\nSOURCE PARITY: PASS")

    return 0


def main() -> int:
    """Run packaging or read-only source validation."""

    parser = argparse.ArgumentParser(
        description=(
            "Package and validate the AgentCore runtime source."
        )
    )

    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate source parity without modifying files.",
    )

    args = parser.parse_args()

    try:
        if args.check:
            print("Mode: Read-only validation")
        else:
            print("Mode: Application packaging")
            package_runtime()

        errors = validate_runtime()

        return print_validation(errors)

    except OSError as error:
        print(f"\nPackaging error: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
