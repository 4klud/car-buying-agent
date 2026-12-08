"""Test packaged AgentCore HTTP startup on Linux ARM64."""

import hashlib
import json
import os
import platform
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile

from pathlib import Path

ARTIFACT = Path("/input/artifact.zip")
RUNTIME = Path("/tmp/agentcore-runtime")
EXPECTED_SHA = os.environ["EXPECTED_SHA"]

BASE_URL = "http://127.0.0.1:8080"

STARTUP_TIMEOUT = 60
SHUTDOWN_TIMEOUT = 15

RESULTS = []


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def stage(title):
    print("\n" + "=" * 60, flush=True)
    print(title, flush=True)
    print("=" * 60, flush=True)


def passed(mode, test_id, description):
    RESULTS.append((mode, test_id))
    print(
        f"[PASS] {mode} {test_id}: {description}",
        flush=True,
    )


def request(path, payload=None):
    headers = {}
    data = None

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(
        BASE_URL + path,
        data=data,
        headers=headers,
        method="POST" if data is not None else "GET",
    )

    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({})
    )

    try:
        with opener.open(req, timeout=3) as response:
            return response.status, json.loads(response.read())

    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


def wait_until_ready(process):
    deadline = time.monotonic() + STARTUP_TIMEOUT
    started = time.monotonic()

    while time.monotonic() < deadline:
        require(
            process.poll() is None,
            f"Server exited early: {process.returncode}",
        )

        try:
            status, body = request("/ping")

            if status == 200:
                return time.monotonic() - started

        except (
            urllib.error.URLError,
            TimeoutError,
            ConnectionError,
            json.JSONDecodeError,
        ):
            pass

        time.sleep(0.25)

    raise RuntimeError("Server startup timed out")


def stop_server(process):
    if process.poll() is not None:
        return process.returncode, False

    process.send_signal(signal.SIGTERM)

    try:
        return process.wait(timeout=SHUTDOWN_TIMEOUT), True

    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)

        return process.returncode, False


stage("1. Runtime and artifact verification")

require(platform.system() == "Linux", "Expected Linux")

require(
    platform.machine() in ("aarch64", "arm64"),
    "Expected ARM64",
)

require(
    sys.version_info[:2] == (3, 14),
    "Expected Python 3.14",
)

with ARTIFACT.open("rb") as handle:
    actual_sha = hashlib.file_digest(
        handle, "sha256"
    ).hexdigest()

require(
    actual_sha == EXPECTED_SHA,
    "Artifact SHA-256 mismatch",
)

print("Artifact SHA-256:", actual_sha)
print("Python:", platform.python_version())
print("Architecture:", platform.machine())

RUNTIME.mkdir(parents=True, exist_ok=False)

with zipfile.ZipFile(ARTIFACT) as archive:
    require(
        archive.testzip() is None,
        "ZIP CRC failure",
    )
    archive.extractall(RUNTIME)

instrument = RUNTIME / "bin/opentelemetry-instrument"

require(
    instrument.is_file(),
    "OpenTelemetry executable missing",
)

instrument.chmod(0o700)

require(
    (RUNTIME / "main.py").is_file(),
    "Application entrypoint missing",
)

print("ARTIFACT VERIFICATION: PASS")


stage("2. Configure isolated server environment")

env = os.environ.copy()

env.update({
    "PYTHONPATH": str(RUNTIME),
    "PATH": (
        str(RUNTIME / "bin")
        + os.pathsep
        + env.get("PATH", "")
    ),
    "PYTHONUNBUFFERED": "1",
    "PYTHONDONTWRITEBYTECODE": "1",
    "AWS_EC2_METADATA_DISABLED": "true",
    "AWS_DEFAULT_REGION": "us-west-2",
    "AWS_REGION": "us-west-2",
    "OTEL_SERVICE_NAME": "carbuyingagent-linux-test",
    "OTEL_TRACES_EXPORTER": "none",
    "OTEL_METRICS_EXPORTER": "none",
    "OTEL_LOGS_EXPORTER": "none",
    "OTEL_SDK_DISABLED": "false",
    "OTEL_PYTHON_LOG_LEVEL": "debug",
})

print("External telemetry exporters: disabled")
print("External network: disabled by Docker")
print("AWS inference: not requested")


def run_http_tests(mode, command):

    stage(f"3. HTTP integration tests: {mode}")

    print("Startup command:", command)

    log_path = Path("/tmp") / f"{mode}-server.log"

    process = None
    returncode = None
    graceful = False

    with log_path.open("w") as log:

        try:
            process = subprocess.Popen(
                command,
                cwd=RUNTIME,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
            )

            startup_time = wait_until_ready(process)

            passed(
                mode,
                "HTTP-001",
                f"Server ready in {startup_time:.3f}s",
            )

            status, body = request("/ping")

            print("Health response:", status, body)

            require(
                status == 200,
                f"Unexpected health HTTP status: {status}",
            )

            require(
                isinstance(body, dict)
                and body.get("status") == "Healthy",
                f"Unexpected health response: {body}",
            )

            passed(
                mode,
                "HTTP-002",
                "Health endpoint returned Healthy",
            )

            invalid_cases = [
                ("HTTP-003", {}),
                ("HTTP-004", {"session_id": "test"}),
                ("HTTP-005", {"prompt": None}),
                ("HTTP-006", {"prompt": 123}),
                ("HTTP-007", {"prompt": ""}),
                ("HTTP-008", {"prompt": "   "}),
            ]

            expected = {
                "error": "A non-empty prompt is required."
            }

            for test_id, payload in invalid_cases:

                status, body = request(
                    "/invocations",
                    payload,
                )

                print(
                    "Invocation response:",
                    test_id,
                    status,
                    body,
                )

                require(
                    status == 200,
                    f"{test_id}: Unexpected HTTP status {status}",
                )

                require(
                    body == expected,
                    f"{test_id}: Unexpected response {body}",
                )

                passed(
                    mode,
                    test_id,
                    "Invalid prompt rejected",
                )

        finally:
            if process is not None:
                returncode, graceful = stop_server(process)

    print("\nServer process exit code:", returncode)
    print("Server log:")
    print(log_path.read_text(errors="replace"))

    require(
        graceful,
        "Server did not stop within shutdown timeout",
    )

    require(
        returncode in (0, -signal.SIGTERM),
        f"Unexpected server exit code: {returncode}",
    )

    passed(
        mode,
        "HTTP-009",
        "Server terminated without forced kill",
    )


try:
    run_http_tests(
        "normal",
        [sys.executable, "main.py"],
    )

    run_http_tests(
        "instrumented",
        [
            str(instrument),
            sys.executable,
            "main.py",
        ],
    )

except Exception:
    print("\nHTTP INTEGRATION TESTS: FAIL")

    for mode in ("normal", "instrumented"):
        path = Path("/tmp") / f"{mode}-server.log"

        if path.exists():
            print(f"\nDiagnostic log: {mode}")
            print(path.read_text(errors="replace"))

    raise


stage("4. HTTP integration test summary")

print("Startup modes completed: 2/2")
print("Acceptance checks passed:", len(RESULTS))
print("Normal startup checks:", sum(
    mode == "normal" for mode, _ in RESULTS
))
print("Instrumented startup checks:", sum(
    mode == "instrumented" for mode, _ in RESULTS
))

expected_results = {
    (mode, f"HTTP-{number:03d}")
    for mode in ("normal", "instrumented")
    for number in range(1, 10)
}

require(
    len(RESULTS) == 18
    and set(RESULTS) == expected_results,
    "Unexpected acceptance check results",
)

print("AWS inference: NOT PERFORMED")
print("AWS deployment: NOT PERFORMED")

print("\nHTTP INTEGRATION TESTS: PASS")
