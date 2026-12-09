import hashlib
import os
import platform
import stat
import subprocess
import sys
import tempfile
import zipfile

from pathlib import Path


ARTIFACT = Path("/input/artifact.zip")

EXPECTED_SHA256 = os.environ.get("EXPECTED_SHA", "")

if (
    len(EXPECTED_SHA256) != 64
    or any(
        char not in "0123456789abcdef"
        for char in EXPECTED_SHA256
    )
):
    raise ValueError(
        "EXPECTED_SHA must be a lowercase "
        "64-character SHA-256 digest"
    )

LAUNCHER = "bin/opentelemetry-instrument"

EXPECTED_MARKER = "PACKAGED_LAUNCHER_CHILD: PASS"


print("=" * 65)
print("PACKAGED OPENTELEMETRY LAUNCHER TEST")
print("=" * 65)

assert platform.system() == "Linux"
assert platform.machine() == "aarch64"
assert sys.version_info[:2] == (3, 14)

print("[PASS] Linux ARM64 Python 3.14")

with ARTIFACT.open("rb") as handle:
    actual_sha256 = hashlib.file_digest(
        handle, "sha256"
    ).hexdigest()

print("Artifact SHA-256:", actual_sha256)

assert actual_sha256 == EXPECTED_SHA256

print("[PASS] Artifact checksum")

with tempfile.TemporaryDirectory(
    prefix="agentcore-launcher-"
) as directory:

    runtime = Path(directory)

    with zipfile.ZipFile(ARTIFACT) as archive:

        assert archive.testzip() is None

        print("[PASS] ZIP integrity")

        archive.extractall(runtime)

        info = archive.getinfo(LAUNCHER)

        mode = stat.S_IMODE(
            info.external_attr >> 16
        )

    launcher = runtime / LAUNCHER

    assert launcher.is_file()
    assert mode == 0o755

    launcher.chmod(mode)

    print("Launcher permissions:", oct(mode))

    first_line = launcher.read_text(
        encoding="utf-8"
    ).splitlines()[0]

    print("Launcher shebang:", first_line)

    assert first_line == "#!/usr/bin/env python3"
    assert os.access(launcher, os.X_OK)

    print("[PASS] Portable executable launcher")

    env = os.environ.copy()

    env["PYTHONPATH"] = str(runtime)

    env["PATH"] = (
        str(runtime / "bin")
        + os.pathsep
        + env["PATH"]
    )

    env.update({
        "AWS_EC2_METADATA_DISABLED": "true",
        "AWS_REGION": "us-west-2",
        "AWS_DEFAULT_REGION": "us-west-2",
        "OTEL_TRACES_EXPORTER": "none",
        "OTEL_METRICS_EXPORTER": "none",
        "OTEL_LOGS_EXPORTER": "none",
        "OTEL_SERVICE_NAME": "launcher-regression",
        "PYTHONDONTWRITEBYTECODE": "1",
    })

    command = [
        str(launcher),
        sys.executable,
        "-c",
        (
            "import platform; "
            "from opentelemetry import trace; "
            "assert platform.machine() == 'aarch64'; "
            "print(type(trace.get_tracer_provider()).__name__); "
            f"print({EXPECTED_MARKER!r})"
        ),
    ]

    print("\nExecuting actual packaged launcher")

    result = subprocess.run(
        command,
        cwd=runtime,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )

    print("Exit status:", result.returncode)

    print("\n===== STDOUT =====")
    print(result.stdout)

    print("===== STDERR =====")
    print(result.stderr)

    assert result.returncode == 0

    assert EXPECTED_MARKER in (
        result.stdout.splitlines()
    )

    print("[PASS] Packaged launcher execution")

print("\nPACKAGED OPENTELEMETRY LAUNCHER: PASS")
