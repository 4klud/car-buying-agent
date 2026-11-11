
"""Package the existing car-buying agent for AgentCore Runtime."""

from pathlib import Path
import shutil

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


def package_runtime():
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

    for filename in SOURCE_FILES:
        source = PROJECT_ROOT / filename
        destination = RUNTIME_DIR / filename

        if not source.is_file():
            raise FileNotFoundError(
                f"Required source file missing: {source}"
            )

        shutil.copy2(source, destination)
        print(f"Copied: {filename}")

    source_skills = PROJECT_ROOT / "skills"
    destination_skills = RUNTIME_DIR / "skills"

    if not source_skills.is_dir():
        raise FileNotFoundError(
            f"Required skills directory missing: {source_skills}"
        )

    if destination_skills.exists():
        shutil.rmtree(destination_skills)

    shutil.copytree(source_skills, destination_skills)
    print("Copied: skills/")

    print("\nAgentCore runtime package prepared.")


if __name__ == "__main__":
    package_runtime()
