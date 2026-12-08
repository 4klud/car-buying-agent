#!/usr/bin/env bash

set -euo pipefail
umask 077

# ------------------------------------------------------------
# Project configuration
# ------------------------------------------------------------

SCRIPT_DIR="$(
    cd "$(dirname "${BASH_SOURCE[0]}")" && pwd
)"

PROJECT_ROOT="$(
    cd "$SCRIPT_DIR/.." && pwd
)"

TEST_DIR="$PROJECT_ROOT/runtime_tests"

PYTHON_BIN="${PYTHON_BIN:-python}"

RUNTIME_PLATFORM="linux/arm64"

RUNTIME_IMAGE="python@sha256:f57c4c23b985d95deea5bc5249e2f9c8a512b4cc9d5d3fd31900cbd2f5f0a604"

MEMORY_LIMIT="1g"
CPU_LIMIT="2"

AUDIT_ROOT="${AGENTCORE_AUDIT_ROOT:-$HOME/.local/share/carbuying-agent/audits}"

# ------------------------------------------------------------
# Command-line defaults
# ------------------------------------------------------------

ARTIFACT=""
EXPECTED_SHA=""
TIMEOUT_SECONDS="180"
PREFLIGHT_ONLY=0

# ------------------------------------------------------------
# Utility functions
# ------------------------------------------------------------

usage() {
    cat <<'EOF'
Usage:
  test_agentcore_runtime.sh \
    --artifact PATH \
    --expected-sha SHA256 \
    [--timeout SECONDS] \
    [--preflight]

Required arguments:
  --artifact PATH
      Path to a validated AgentCore deployment ZIP.

  --expected-sha SHA256
      Expected lowercase SHA-256 checksum.

Optional arguments:
  --timeout SECONDS
      Maximum execution time per regression suite.
      Accepted range: 1-1800 seconds.
      Default: 180 seconds.

  --preflight
      Validate runtime readiness without executing
      the regression suites.

  --help
      Display this help message.

Environment variables:
  PYTHON_BIN
      Python executable. Default: python.

  AGENTCORE_AUDIT_ROOT
      Persistent runtime audit directory.

This script does not deploy AWS infrastructure.
EOF
}

fail() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

require_command() {
    command -v "$1" >/dev/null 2>&1 ||
        fail "Required command not found: $1"
}

require_argument_value() {
    local option="$1"
    local value="${2:-}"

    if [[ -z "$value" || "$value" == --* ]]; then
        fail "Missing value for $option"
    fi
}

# ------------------------------------------------------------
# Argument parsing
# ------------------------------------------------------------

parse_arguments() {
    local artifact_seen=0
    local sha_seen=0
    local timeout_seen=0

    while [[ $# -gt 0 ]]; do
        case "$1" in
            --artifact)
                require_argument_value "$1" "${2:-}"

                [[ "$artifact_seen" -eq 0 ]] ||
                    fail "Duplicate --artifact argument"

                ARTIFACT="$2"
                artifact_seen=1
                shift 2
                ;;

            --expected-sha)
                require_argument_value "$1" "${2:-}"

                [[ "$sha_seen" -eq 0 ]] ||
                    fail "Duplicate --expected-sha argument"

                EXPECTED_SHA="$2"
                sha_seen=1
                shift 2
                ;;

            --timeout)
                require_argument_value "$1" "${2:-}"

                [[ "$timeout_seen" -eq 0 ]] ||
                    fail "Duplicate --timeout argument"

                TIMEOUT_SECONDS="$2"
                timeout_seen=1
                shift 2
                ;;

            --preflight)
                [[ "$PREFLIGHT_ONLY" -eq 0 ]] ||
                    fail "Duplicate --preflight argument"

                PREFLIGHT_ONLY=1
                shift
                ;;

            --help|-h)
                usage
                exit 0
                ;;

            *)
                fail "Unknown argument: $1"
                ;;
        esac
    done
}

# ------------------------------------------------------------
# Configuration validation
# ------------------------------------------------------------

validate_arguments() {
    [[ -n "$ARTIFACT" ]] ||
        fail "--artifact is required"

    [[ -n "$EXPECTED_SHA" ]] ||
        fail "--expected-sha is required"

    [[ "$EXPECTED_SHA" =~ ^[0-9a-f]{64}$ ]] ||
        fail "Expected SHA-256 must contain 64 lowercase hexadecimal characters"

    [[ "$TIMEOUT_SECONDS" =~ ^[1-9][0-9]{0,3}$ ]] ||
        fail "Timeout must be a positive integer between 1 and 1800"

    [[ "$TIMEOUT_SECONDS" -le 1800 ]] ||
        fail "Timeout must not exceed 1800 seconds"

    [[ -f "$ARTIFACT" ]] ||
        fail "Artifact does not exist or is not a regular file: $ARTIFACT"

    [[ -r "$ARTIFACT" ]] ||
        fail "Artifact is not readable: $ARTIFACT"

    [[ "$ARTIFACT" == *.zip ]] ||
        fail "Artifact must be a ZIP file"

    require_command "$PYTHON_BIN"
}

# ------------------------------------------------------------
# Portable artifact utilities
# ------------------------------------------------------------

resolve_artifact_path() {
    ARTIFACT="$(
        "$PYTHON_BIN" - "$ARTIFACT" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1]).resolve(strict=True)

if not path.is_file():
    raise SystemExit("Artifact is not a regular file")

print(path)
PY
    )"
}

calculate_sha256() {
    "$PYTHON_BIN" - "$1" <<'PY'
import hashlib
import sys

with open(sys.argv[1], "rb") as handle:
    digest = hashlib.file_digest(handle, "sha256")

print(digest.hexdigest())
PY
}

validate_artifact_checksum() {
    local actual_sha

    actual_sha="$(calculate_sha256 "$ARTIFACT")" ||
        fail "Unable to calculate artifact SHA-256"

    if [[ "$actual_sha" != "$EXPECTED_SHA" ]]; then
        printf 'Expected SHA-256: %s\n' "$EXPECTED_SHA" >&2
        printf 'Actual SHA-256:   %s\n' "$actual_sha" >&2

        fail "Artifact checksum mismatch"
    fi

    echo "ARTIFACT CHECKSUM: PASS"
}

# ------------------------------------------------------------
# Configuration reporting
# ------------------------------------------------------------

print_configuration() {
    echo "============================================================"
    echo "AGENTCORE RUNTIME REGRESSION CONFIGURATION"
    echo "============================================================"

    printf 'Project root: %s\n' "$PROJECT_ROOT"
    printf 'Test directory: %s\n' "$TEST_DIR"
    printf 'Artifact: %s\n' "$ARTIFACT"
    printf 'Expected SHA-256: %s\n' "$EXPECTED_SHA"
    printf 'Runtime image: %s\n' "$RUNTIME_IMAGE"
    printf 'Runtime platform: %s\n' "$RUNTIME_PLATFORM"
    printf 'Python executable: %s\n' "$PYTHON_BIN"
    printf 'Memory limit: %s\n' "$MEMORY_LIMIT"
    printf 'CPU limit: %s\n' "$CPU_LIMIT"
    printf 'Timeout: %s seconds\n' "$TIMEOUT_SECONDS"
    printf 'Audit root: %s\n' "$AUDIT_ROOT"
    printf 'Preflight only: %s\n' "$PREFLIGHT_ONLY"

    echo "AWS deployment: NOT PERFORMED"
}

# ------------------------------------------------------------
# Host and runtime preflight
# ------------------------------------------------------------

validate_host_environment() {
    require_command "$PYTHON_BIN"
    require_command docker

    "$PYTHON_BIN" - <<'PYTHON'
import sys

if sys.version_info < (3, 13):
    raise SystemExit("Host Python 3.13 or later is required")

print("Host Python:", sys.version.split()[0])
PYTHON

    docker info --format \
        'Docker engine: {{.OSType}}/{{.Architecture}}' ||
        fail "Docker daemon is unavailable"

    echo "HOST ENVIRONMENT: PASS"
}

validate_test_scripts() {
    local name
    local count=0

    [[ -d "$TEST_DIR" ]] ||
        fail "Runtime test directory does not exist"

    for name in \
        application_functional_test.py \
        artifact_smoke_test.py \
        http_integration_test.py \
        otel_span_test.py \
        packaged_launcher_test.py \
        run_otel_span_test.py
    do
        [[ -f "$TEST_DIR/$name" ]] ||
            fail "Required runtime test missing: $name"

        [[ -r "$TEST_DIR/$name" ]] ||
            fail "Runtime test is not readable: $name"

        [[ ! -L "$TEST_DIR/$name" ]] ||
            fail "Runtime test must not be a symbolic link: $name"

        [[ -s "$TEST_DIR/$name" ]] ||
            fail "Runtime test is empty: $name"

        printf '[PASS] %s\n' "$name"

        count=$((count + 1))
    done

    printf 'Required runtime scripts: %s/6\n' "$count"

    echo "RUNTIME TEST SCRIPTS: PASS"
}

validate_runtime_image() {
    local image_platform
    local image_id

    image_platform="$(
        docker image inspect "$RUNTIME_IMAGE" \
            --format '{{.Os}}/{{.Architecture}}'
    )" || fail "Pinned runtime image is unavailable"

    [[ "$image_platform" == "$RUNTIME_PLATFORM" ]] ||
        fail "Unexpected runtime image platform: $image_platform"

    image_id="$(
        docker image inspect "$RUNTIME_IMAGE" \
            --format '{{.Id}}'
    )"

    printf 'Runtime image ID: %s\n' "$image_id"
    printf 'Runtime image platform: %s\n' "$image_platform"

    echo "RUNTIME IMAGE: PASS"
}

run_isolated_container() {
    "$PYTHON_BIN" - \
        "$ARTIFACT" \
        "$TEST_DIR" \
        "$EXPECTED_SHA" \
        "$RUNTIME_IMAGE" \
        "$RUNTIME_PLATFORM" \
        "$MEMORY_LIMIT" \
        "$CPU_LIMIT" \
        "$TIMEOUT_SECONDS" \
        "$@" <<'PYTHON'
import subprocess
import sys
import uuid

(
    artifact,
    test_dir,
    expected_sha,
    image,
    platform,
    memory,
    cpus,
    timeout,
    *container_command,
) = sys.argv[1:]

name = f"agentcore-regression-{uuid.uuid4().hex}"

command = [
    "docker", "run",
    "--rm",
    "--name", name,
    "--pull=never",
    "--platform", platform,
    "--network", "none",
    "--cap-drop", "ALL",
    "--security-opt", "no-new-privileges:true",
    "--memory", memory,
    "--cpus", cpus,
    "--pids-limit", "256",
    "--mount",
    f"type=bind,source={artifact},target=/input/artifact.zip,readonly",
    "--mount",
    f"type=bind,source={test_dir},target=/tests,readonly",
    "-e", f"EXPECTED_SHA={expected_sha}",
    "-e", "AWS_EC2_METADATA_DISABLED=true",
    "-e", "AWS_REGION=us-west-2",
    "-e", "AWS_DEFAULT_REGION=us-west-2",
    "-e", "PYTHONOPTIMIZE=0",
    "-e", "PYTHONDONTWRITEBYTECODE=1",
    "-e", "PYTHONUNBUFFERED=1",
    "-e", "OTEL_TRACES_EXPORTER=none",
    "-e", "OTEL_METRICS_EXPORTER=none",
    "-e", "OTEL_LOGS_EXPORTER=none",
    image,
    *container_command,
]

status = 1

try:
    result = subprocess.run(
        command,
        timeout=int(timeout),
        stdin=subprocess.DEVNULL,
    )

    status = result.returncode

except subprocess.TimeoutExpired:
    print(
        f"ERROR: Container exceeded {timeout} seconds",
        file=sys.stderr,
    )
    status = 124

except KeyboardInterrupt:
    print("ERROR: Container execution interrupted", file=sys.stderr)
    status = 130

finally:
    cleanup_confirmed = False

    # Docker may have already removed the container
    # through --rm. A nonzero removal status alone
    # therefore does not establish cleanup failure.

    try:
        subprocess.run(
            ["docker", "rm", "-f", name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=15,
        )

    except (subprocess.TimeoutExpired, OSError) as exc:
        print(
            f"WARNING: Container removal attempt failed: {exc}",
            file=sys.stderr,
        )

    # Independently verify that the named container
    # is no longer present in the Docker daemon.

    try:
        verification = subprocess.run(
            [
                "docker", "ps", "-a",
                "--filter", f"name=^/{name}$",
                "--format", "{{.Names}}",
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )

        cleanup_confirmed = (
            verification.returncode == 0
            and not verification.stdout.strip()
        )

    except (subprocess.TimeoutExpired, OSError) as exc:
        print(
            f"WARNING: Cleanup verification failed: {exc}",
            file=sys.stderr,
        )

    if cleanup_confirmed:
        print(f"Container cleanup confirmed: {name}")

    else:
        print(
            f"ERROR: Container cleanup could not be confirmed: {name}",
            file=sys.stderr,
        )

        if status == 0:
            status = 1

raise SystemExit(status)
PYTHON
}

run_runtime_preflight() {
    run_isolated_container python -c '
import hashlib
import os
import platform
import sys

from pathlib import Path

assert platform.system() == "Linux"
assert platform.machine() == "aarch64"
assert sys.version_info[:2] == (3, 14)
assert sys.flags.optimize == 0

print("Operating system:", platform.system())
print("Architecture:", platform.machine())
print("Python version:", platform.python_version())
print("Python optimization:", sys.flags.optimize)

artifact = Path("/input/artifact.zip")
tests = Path("/tests")

assert artifact.is_file()
assert tests.is_dir()

with artifact.open("rb") as handle:
    actual_sha = hashlib.file_digest(
        handle, "sha256"
    ).hexdigest()

assert actual_sha == os.environ["EXPECTED_SHA"]

print("Container artifact checksum: PASS")

required = {
    "application_functional_test.py",
    "artifact_smoke_test.py",
    "http_integration_test.py",
    "otel_span_test.py",
    "packaged_launcher_test.py",
    "run_otel_span_test.py",
}

available = {
    path.name for path in tests.glob("*.py")
}

assert required.issubset(available)

print("Container runtime scripts: PASS (6/6)")

for path in (artifact, tests):
    readonly = bool(
        os.statvfs(path).f_flag & os.ST_RDONLY
    )

    assert readonly, f"Writable mount: {path}"

    print("Read-only mount:", path, readonly)

credential_variables = (
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_SECURITY_TOKEN",
    "AWS_PROFILE",
    "AWS_DEFAULT_PROFILE",
    "AWS_WEB_IDENTITY_TOKEN_FILE",
    "AWS_ROLE_ARN",
    "AWS_CONTAINER_CREDENTIALS_RELATIVE_URI",
    "AWS_CONTAINER_CREDENTIALS_FULL_URI",
)

for name in credential_variables:
    assert name not in os.environ, name

assert not (Path.home() / ".aws").exists()

assert os.environ.get(
    "AWS_EC2_METADATA_DISABLED"
) == "true"

print("AWS credential isolation: PASS")

for name in (
    "OTEL_TRACES_EXPORTER",
    "OTEL_METRICS_EXPORTER",
    "OTEL_LOGS_EXPORTER",
):
    assert os.environ.get(name) == "none"

print("Telemetry exporter isolation: PASS")

import errno
import socket

# Kernel-created tunnel interfaces may exist even when
# Docker networking is disabled. Validate their actual
# administrative state instead of their presence.

interfaces = {}

for interface in Path("/sys/class/net").iterdir():
    flags_path = interface / "flags"

    if not flags_path.is_file():
        continue

    flags = int(flags_path.read_text().strip(), 16)

    interfaces[interface.name] = flags

assert "lo" in interfaces, "Loopback interface missing"

assert interfaces["lo"] & 0x1, "Loopback interface is down"

active_external_interfaces = sorted(
    name
    for name, flags in interfaces.items()
    if name != "lo" and flags & 0x1
)

assert not active_external_interfaces, (
    "Active non-loopback interfaces: "
    + str(active_external_interfaces)
)

print("Network interface state: PASS")

# Reject IPv4 default routes through external interfaces.

ipv4_routes = Path("/proc/net/route").read_text().splitlines()

for line in ipv4_routes[1:]:
    fields = line.split()

    assert len(fields) >= 8, "Malformed IPv4 route"

    interface = fields[0]
    destination = fields[1]
    flags = int(fields[3], 16)
    mask = fields[7]

    is_default = (
        destination == "00000000"
        and mask == "00000000"
    )

    is_active = bool(flags & 0x1)

    assert not (
        interface != "lo"
        and is_default
        and is_active
    ), f"External IPv4 default route: {line}"

print("IPv4 routing isolation: PASS")

# Reject IPv6 default routes through external interfaces.

ipv6_route_file = Path("/proc/net/ipv6_route")

if ipv6_route_file.exists():
    for line in ipv6_route_file.read_text().splitlines():
        fields = line.split()

        assert len(fields) == 10, "Malformed IPv6 route"

        destination = fields[0]
        prefix_length = fields[1]
        interface = fields[-1]

        is_default = (
            destination == "0" * 32
            and prefix_length == "00"
        )

        assert not (
            interface != "lo"
            and is_default
        ), f"External IPv6 default route: {line}"

print("IPv6 routing isolation: PASS")

# UDP connect checks route availability without sending
# application payloads. Documentation addresses are used.

targets = (
    (socket.AF_INET, ("192.0.2.1", 443)),
    (socket.AF_INET6, ("2001:db8::1", 443, 0, 0)),
)

allowed_errors = {
    errno.ENETUNREACH,
    errno.EHOSTUNREACH,
    errno.EAFNOSUPPORT,
    errno.EPROTONOSUPPORT,
    errno.EADDRNOTAVAIL,
}

for family, address in targets:
    try:
        with socket.socket(family, socket.SOCK_DGRAM) as sock:
            sock.settimeout(2)
            sock.connect(address)

    except OSError as exc:
        assert exc.errno in allowed_errors, (
            f"Unexpected routing error: {exc}"
        )

        print("Outbound route unavailable:", address)

    else:
        raise AssertionError(
            f"Unexpected outbound route: {address}"
        )

print("Outbound routing isolation: PASS")
print("Network isolation: PASS")

status = {}

for line in Path("/proc/self/status").read_text().splitlines():
    if ":" in line:
        key, value = line.split(":", 1)
        status[key] = value.strip()

assert int(status["CapEff"], 16) == 0
assert status["NoNewPrivs"] == "1"

print("Linux capability isolation: PASS")
print("Privilege escalation protection: PASS")

print("RUNTIME CONTAINER PREFLIGHT: PASS")
'
}

# ------------------------------------------------------------
# Main entry point
# ------------------------------------------------------------


# ------------------------------------------------------------
# Runtime execution audit management
# ------------------------------------------------------------

create_runtime_audit_directory() {
    local resolved_root

    resolved_root="$(
        "$PYTHON_BIN" - "$AUDIT_ROOT" "$PROJECT_ROOT" <<'PYTHON'
import sys
from pathlib import Path

audit_root = Path(sys.argv[1]).expanduser().resolve()
project_root = Path(sys.argv[2]).resolve()

if (
    audit_root == project_root
    or project_root in audit_root.parents
):
    raise SystemExit(
        "ERROR: Runtime audit root must be outside the repository"
    )

print(audit_root)
PYTHON
    )" || fail "Runtime audit root validation failed"

    mkdir -p "$resolved_root" ||
        fail "Unable to create runtime audit root"

    RUNTIME_AUDIT_DIR="$(
        mktemp -d "$resolved_root/agentcore-runtime.XXXXXX"
    )" || fail "Unable to create runtime audit directory"

    chmod 700 "$RUNTIME_AUDIT_DIR" ||
        fail "Unable to secure runtime audit directory"

    printf 'Runtime audit directory: %s\n' \
        "$RUNTIME_AUDIT_DIR"
}

write_runtime_execution_baseline() {
    local baseline_file
    local git_commit
    local started_at

    baseline_file="$RUNTIME_AUDIT_DIR/execution-baseline.txt"

    git_commit="$(
        git -C "$PROJECT_ROOT" rev-parse HEAD 2>/dev/null
    )" || git_commit="unavailable"

    started_at="$(
        "$PYTHON_BIN" -c \
          'from datetime import datetime, timezone; print(datetime.now(timezone.utc).isoformat())'
    )" || fail "Unable to determine execution timestamp"

    {
        echo "AgentCore runtime regression baseline"
        printf 'Started UTC: %s\n' "$started_at"
        printf 'Git commit: %s\n' "$git_commit"
        printf 'Artifact: %s\n' "$ARTIFACT"
        printf 'Artifact SHA-256: %s\n' "$EXPECTED_SHA"
        printf 'Runtime image: %s\n' "$RUNTIME_IMAGE"
        printf 'Runtime platform: %s\n' "$RUNTIME_PLATFORM"
        printf 'Timeout seconds: %s\n' "$TIMEOUT_SECONDS"
        printf 'Memory limit: %s\n' "$MEMORY_LIMIT"
        printf 'CPU limit: %s\n' "$CPU_LIMIT"
        echo "AWS deployment: NOT PERFORMED"
    } > "$baseline_file" ||
        fail "Unable to write runtime execution baseline"

    chmod 600 "$baseline_file" ||
        fail "Unable to secure runtime execution baseline"

    test -s "$baseline_file" ||
        fail "Runtime execution baseline is empty"

    echo "RUNTIME EXECUTION BASELINE: PASS"
}

initialize_runtime_execution_status() {
    local status_file

    status_file="$RUNTIME_AUDIT_DIR/execution-status.tsv"

    printf 'suite\tstatus\texit_code\tduration_seconds\n' \
        > "$status_file" ||
        fail "Unable to initialize execution status"

    chmod 600 "$status_file" ||
        fail "Unable to secure execution status"

    echo "RUNTIME EXECUTION STATUS: INITIALIZED"
}



# ------------------------------------------------------------
# Reusable runtime regression execution
# ------------------------------------------------------------

runtime_monotonic_ns() {
    "$PYTHON_BIN" -c \
      'import time; print(time.monotonic_ns())'
}

record_runtime_suite_status() {
    local suite="$1"
    local status="$2"
    local exit_code="$3"
    local duration="$4"

    printf '%s\t%s\t%s\t%s\n' \
        "$suite" \
        "$status" \
        "$exit_code" \
        "$duration" \
        >> "$RUNTIME_AUDIT_DIR/execution-status.tsv" ||
        fail "Unable to record suite status: $suite"
}

run_regression_suite() {
    local suite="$1"
    local script="$2"
    local marker="$3"

    local log_file
    local started_ns
    local finished_ns
    local duration
    local exit_code=0
    local result="PASS"
    local pipeline_status

    if [[ ! "$suite" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
        fail "Invalid regression suite identifier: $suite"
    fi

    if [[ ! "$script" =~ ^[a-zA-Z0-9_]+\.py$ ]]; then
        fail "Invalid regression script name: $script"
    fi

    if [[ ! -f "$TEST_DIR/$script" ]]; then
        fail "Regression script not found: $script"
    fi

    if [[ -z "$marker" ]]; then
        fail "Regression acceptance marker is empty"
    fi

    log_file="$RUNTIME_AUDIT_DIR/$suite-test.log"

    if [[ -e "$log_file" ]]; then
        fail "Regression log already exists: $log_file"
    fi

    touch "$log_file" ||
        fail "Unable to create regression log"

    chmod 600 "$log_file" ||
        fail "Unable to secure regression log"

    started_ns="$(runtime_monotonic_ns)" ||
        fail "Unable to start regression timer"

    echo
    echo "============================================================"
    printf 'REGRESSION SUITE: %s\n' "$suite"
    echo "============================================================"

    if run_isolated_container \
        python -u "/tests/$script" 2>&1 |
        tee "$log_file"
    then
        pipeline_status=("${PIPESTATUS[@]}")
    else
        pipeline_status=("${PIPESTATUS[@]}")
    fi

    exit_code="${pipeline_status[0]}"

    if [[ "${pipeline_status[1]}" -ne 0 ]]; then
        echo "ERROR: Regression log capture failed" >&2

        if [[ "$exit_code" -eq 0 ]]; then
            exit_code=1
        fi
    fi

    finished_ns="$(runtime_monotonic_ns)" ||
        fail "Unable to stop regression timer"

    duration="$(
        "$PYTHON_BIN" - "$started_ns" "$finished_ns" <<'PYTHON'
import sys

started = int(sys.argv[1])
finished = int(sys.argv[2])

if finished < started:
    raise SystemExit("Invalid monotonic clock interval")

print(f"{(finished - started) / 1_000_000_000:.3f}")
PYTHON
    )" || fail "Unable to calculate regression duration"

    if [[ "$exit_code" -ne 0 ]]; then
        result="FAIL"

        printf 'ERROR: Suite exited with status %s\n' \
            "$exit_code" >&2

    elif [[ ! -s "$log_file" ]]; then
        result="FAIL"
        exit_code=1

        echo "ERROR: Regression log is empty" >&2

    elif ! grep -Fxq -- "$marker" "$log_file"; then
        result="FAIL"
        exit_code=1

        echo "ERROR: Required acceptance marker missing" >&2

    elif grep -q '^\[FAIL\]' "$log_file"; then
        result="FAIL"
        exit_code=1

        echo "ERROR: Unexpected failure marker in regression log" >&2

    elif ! grep -q '^Container cleanup confirmed:' "$log_file"; then
        result="FAIL"
        exit_code=1

        echo "ERROR: Container cleanup evidence missing" >&2
    fi

    record_runtime_suite_status \
        "$suite" \
        "$result" \
        "$exit_code" \
        "$duration"

    printf 'Suite status: %s\n' "$result"
    printf 'Suite exit code: %s\n' "$exit_code"
    printf 'Suite duration: %s seconds\n' "$duration"
    printf 'Suite log: %s\n' "$log_file"

    return "$exit_code"
}



# ------------------------------------------------------------
# Runtime regression orchestration
# ------------------------------------------------------------

run_all_regression_suites() {
    echo
    echo "===== LINUX ARM64 RUNTIME REGRESSION ====="

    run_regression_suite \
        "packaged-launcher" \
        "packaged_launcher_test.py" \
        "PACKAGED OPENTELEMETRY LAUNCHER: PASS" ||
        return "$?"

    run_regression_suite \
        "artifact-smoke" \
        "artifact_smoke_test.py" \
        "LINUX ARM64 ARTIFACT SMOKE TEST: PASS" ||
        return "$?"

    run_regression_suite \
        "application-functional" \
        "application_functional_test.py" \
        "LINUX APPLICATION FUNCTIONAL TESTS: PASS" ||
        return "$?"

    run_regression_suite \
        "http-integration" \
        "http_integration_test.py" \
        "HTTP INTEGRATION TESTS: PASS" ||
        return "$?"

    run_regression_suite \
        "otel-span" \
        "run_otel_span_test.py" \
        "PACKAGED OTEL SPAN REGRESSION: PASS" ||
        return "$?"

    echo
    echo "Runtime regression suites completed: 5/5"
    echo "REGRESSION SUITE EXECUTION: PASS"
}


main() {
    parse_arguments "$@"

    validate_arguments

    resolve_artifact_path

    print_configuration

    validate_artifact_checksum

    echo
    echo "RUNTIME WRAPPER CONFIGURATION: PASS"

    echo
    echo "===== HOST ENVIRONMENT ====="

    validate_host_environment

    echo
    echo "===== RUNTIME TEST SCRIPTS ====="

    validate_test_scripts

    echo
    echo "===== RUNTIME IMAGE ====="

    validate_runtime_image

    echo
    echo "===== CONTAINER PREFLIGHT ====="

    if [[ "$PREFLIGHT_ONLY" -eq 1 ]]; then

        run_runtime_preflight ||
            fail "Runtime container preflight failed"

    else

        create_runtime_audit_directory

        write_runtime_execution_baseline

        initialize_runtime_execution_status

        if ! (
            set -o pipefail

            run_runtime_preflight 2>&1 |
                tee "$RUNTIME_AUDIT_DIR/preflight.log"
        ); then
            fail "Runtime container preflight failed"
        fi

        test -s "$RUNTIME_AUDIT_DIR/preflight.log" ||
            fail "Runtime preflight log is empty"

        grep -Fxq             "RUNTIME CONTAINER PREFLIGHT: PASS"             "$RUNTIME_AUDIT_DIR/preflight.log" ||
            fail "Runtime preflight acceptance marker missing"

    fi

    validate_artifact_checksum

    echo
    echo "AGENTCORE RUNTIME PREFLIGHT: PASS"

    if [[ "$PREFLIGHT_ONLY" -eq 1 ]]; then
        echo "Runtime regression: NOT EXECUTED"
        echo "AWS deployment: NOT PERFORMED"
        return 0
    fi

    local regression_status=0

    run_all_regression_suites ||
        regression_status="$?"

    echo
    echo "===== POST-EXECUTION ARTIFACT INTEGRITY ====="

    validate_artifact_checksum

    printf 'Runtime audit directory: %s\n'         "$RUNTIME_AUDIT_DIR"

    echo "AWS deployment: NOT PERFORMED"

    if [[ "$regression_status" -ne 0 ]]; then

        echo "Runtime regression: FAILED" >&2

        return "$regression_status"

    fi

    echo "Runtime regression: EXECUTED"

    echo
    echo "===== FINAL RUNTIME ACCEPTANCE ====="

    "$PYTHON_BIN" "$PROJECT_ROOT/finalize_runtime_evidence.py" \
        --audit-dir "$RUNTIME_AUDIT_DIR" \
        --expected-sha "$EXPECTED_SHA" ||
        fail "Runtime evidence finalization failed"

    validate_artifact_checksum

    echo "Final runtime acceptance: PASS"
    echo "AGENTCORE RUNTIME REGRESSION: PASS"

    return 0
}

main "$@"
