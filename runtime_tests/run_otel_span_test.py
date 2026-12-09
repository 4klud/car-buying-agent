"""Execute the packaged OpenTelemetry span regression."""

import hashlib
import os
import platform
import stat
import subprocess
import sys
import tempfile
import zipfile

from pathlib import Path


artifact = Path("/input/artifact.zip")

assert platform.system() == "Linux"
assert platform.machine() == "aarch64"
assert sys.version_info[:2] == (3, 14)

with artifact.open("rb") as handle:
    actual_sha = hashlib.file_digest(
        handle, "sha256"
    ).hexdigest()

assert actual_sha == os.environ["EXPECTED_SHA"]

print("Artifact SHA-256:", actual_sha)
print("ARTIFACT CHECKSUM: PASS")

with tempfile.TemporaryDirectory(
    prefix="agentcore-otel-"
) as directory:

    runtime = Path(directory)

    launcher_name = "bin/opentelemetry-instrument"

    with zipfile.ZipFile(artifact) as archive:

        assert archive.testzip() is None

        archive.extractall(runtime)

        mode = stat.S_IMODE(
            archive.getinfo(
                launcher_name
            ).external_attr >> 16
        )

    launcher = runtime / launcher_name

    assert mode == 0o755

    launcher.chmod(mode)

    assert launcher.read_text().splitlines()[0] == (
        "#!/usr/bin/env python3"
    )

    env = os.environ.copy()

    env["PYTHONPATH"] = str(runtime)

    env["PATH"] = (
        str(runtime / "bin")
        + os.pathsep
        + env["PATH"]
    )

    env.update({
        "OTEL_TRACES_EXPORTER": "none",
        "OTEL_METRICS_EXPORTER": "none",
        "OTEL_LOGS_EXPORTER": "none",
        "OTEL_SERVICE_NAME": "carbuyingagent-regression",
        "AWS_EC2_METADATA_DISABLED": "true",
    })

    result = subprocess.run(
        [
            str(launcher),
            sys.executable,
            "-u",
            "/tests/otel_span_test.py",
        ],
        cwd=runtime,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )

    print(result.stdout)

    if result.stderr:
        print("===== STDERR =====")
        print(result.stderr)

    assert result.returncode == 0

    assert "OPENTELEMETRY SPAN TEST: PASS" in (
        result.stdout.splitlines()
    )

print("PACKAGED OTEL SPAN REGRESSION: PASS")
