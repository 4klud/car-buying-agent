
#!/usr/bin/env bash

# Build and validate the AgentCore CodeZip deployment artifact.
# This script does not deploy AWS resources.

set -euo pipefail

umask 077

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"

cd "$PROJECT_ROOT"

PROJECT="carbuyingagent"
TARGET="default"
RUNTIME="carbuyingruntime"

RUNTIME_DIR="$PROJECT_ROOT/app/$RUNTIME"

STAGING_DIR="$PROJECT_ROOT/agentcore/.cache/$RUNTIME/staging"

CDK_OUT="$PROJECT_ROOT/agentcore/cdk/cdk.out"

LOCKFILE="$RUNTIME_DIR/uv.lock"

AUDIT_ROOT="${AGENTCORE_AUDIT_ROOT:-$HOME/.local/share/carbuying-agent/audits}"

BUILD_LOCK="$PROJECT_ROOT/agentcore/.cache/.validated-build.lock"

PYTHON_BIN="${PYTHON_BIN:-python}"

PREFLIGHT_ONLY=0
LOCK_ACQUIRED=0
AUDIT_DIR=""
CURRENT_STAGE="Initialization"


usage() {
    cat <<'EOF'
Usage: ./scripts/build_agentcore.sh [--preflight] [--help]

Options:
  --preflight   Validate the build environment without building.
  --help        Display this help message.

Environment variables:
  PYTHON_BIN            Python executable (default: python).
  AGENTCORE_AUDIT_ROOT  Directory for persistent audit evidence.

This script builds and validates a local AgentCore artifact.
It does not deploy AWS resources.
EOF
}


fail() {
    printf '\n[FAIL] %s\n' "$*" >&2
    exit 1
}


stage() {
    CURRENT_STAGE="$1"

    printf '\n============================================================\n'
    printf '%s\n' "$CURRENT_STAGE"
    printf '============================================================\n'
}


require_command() {
    command -v "$1" >/dev/null 2>&1 || \
        fail "Required command not found: $1"
}


require_file() {
    [[ -f "$1" ]] || \
        fail "Required file not found: $1"
}


checksum() {
    "$PYTHON_BIN" - "$1" <<'PY'
import hashlib
import sys
from pathlib import Path

path = Path(sys.argv[1])

with path.open("rb") as handle:
    print(hashlib.file_digest(handle, "sha256").hexdigest())
PY
}

requirements_fingerprint() {
    "$PYTHON_BIN" - "$1" <<'PY'
import hashlib
import sys
from pathlib import Path

path = Path(sys.argv[1])

requirements = sorted(
    line.strip()
    for line in path.read_text(encoding="utf-8").splitlines()
    if line.strip()
    and not line.lstrip().startswith("#")
)

if not requirements:
    raise SystemExit("No exported requirements found")

content = "\n".join(requirements) + "\n"

print(
    len(requirements),
    hashlib.sha256(content.encode("utf-8")).hexdigest(),
)
PY
}


validate_assembly_freshness() {
    "$PYTHON_BIN" - "$1" "$2" <<'PY'
import sys
from datetime import datetime, timezone
from pathlib import Path

manifest = Path(sys.argv[1])
build_started_ns = int(sys.argv[2])

if not manifest.is_file():
    raise SystemExit(
        f"[FAIL] CDK assembly manifest missing: {manifest}"
    )

modified_ns = manifest.stat().st_mtime_ns

print(f"Assembly manifest: {manifest}")
print(f"Build started ns: {build_started_ns}")
print(f"Manifest modified ns: {modified_ns}")

if modified_ns < build_started_ns:
    raise SystemExit(
        "[FAIL] CDK assembly manifest is stale"
    )

modified_utc = datetime.fromtimestamp(
    modified_ns / 1_000_000_000,
    tz=timezone.utc,
)

print(f"Manifest modified UTC: {modified_utc.isoformat()}")
print("ASSEMBLY FRESHNESS: PASS")
PY
}


cleanup() {
    local status=$?

    trap - EXIT

    if [[ "$LOCK_ACQUIRED" -eq 1 ]]; then
        rmdir "$BUILD_LOCK" || \
            printf '[WARN] Unable to remove build lock\n' >&2
    fi

    if [[ "$status" -ne 0 ]]; then
        printf '\nBUILD FAILED\n' >&2
        printf 'Stage: %s\n' "$CURRENT_STAGE" >&2
        printf 'Exit status: %s\n' "$status" >&2

        if [[ -n "$AUDIT_DIR" ]]; then
            printf 'Audit directory: %s\n' "$AUDIT_DIR" >&2
        fi
    fi

    exit "$status"
}


trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM


while [[ "$#" -gt 0 ]]; do
    case "$1" in
        --preflight)
            PREFLIGHT_ONLY=1
            ;;
        --help|-h)
            usage
            exit 0
            ;;
        *)
            fail "Unknown argument: $1"
            ;;
    esac

    shift
done


stage "1. Environment preflight"

require_command "$PYTHON_BIN"
require_command uv
require_command agentcore
require_command node
require_command npm
require_command tee
require_command mktemp

require_file "$PROJECT_ROOT/package_agentcore.py"
require_file "$PROJECT_ROOT/validate_dependencies.py"
require_file "$PROJECT_ROOT/resolve_agentcore_artifact.py"
require_file "$PROJECT_ROOT/validate_artifact.py"

require_file "$PROJECT_ROOT/agentcore/agentcore.json"
require_file "$PROJECT_ROOT/agentcore/aws-targets.json"

require_file "$RUNTIME_DIR/main.py"
require_file "$RUNTIME_DIR/pyproject.toml"
require_file "$LOCKFILE"

"$PYTHON_BIN" --version
uv --version
agentcore --version
node --version
npm --version

"$PYTHON_BIN" - <<'PY'
import sys

if sys.version_info < (3, 13):
    raise SystemExit("Python 3.13 or later is required")

import packaging

print("Python dependency preflight: PASS")
PY

(
    cd "$RUNTIME_DIR"

    unset VIRTUAL_ENV

    uv lock --check --no-python-downloads
)

printf '\nProject: %s\n' "$PROJECT"
printf 'Target: %s\n' "$TARGET"
printf 'Runtime: %s\n' "$RUNTIME"
printf 'Repository: %s\n' "$PROJECT_ROOT"

printf '\nPREFLIGHT: PASS\n'

if [[ "$PREFLIGHT_ONLY" -eq 1 ]]; then
    printf 'Preflight-only mode. No build performed.\n'
    exit 0
fi


stage "2. Initialize build lock and audit directory"

mkdir -p "$(dirname "$BUILD_LOCK")"

if ! mkdir "$BUILD_LOCK"; then
    fail "Build lock exists: $BUILD_LOCK"
fi

LOCK_ACQUIRED=1

mkdir -p "$AUDIT_ROOT"

AUDIT_ROOT="$(cd "$AUDIT_ROOT" && pwd -P)"

case "$AUDIT_ROOT/" in
    "$PROJECT_ROOT/"*)
        fail "Audit directory must be outside the repository"
        ;;
esac

AUDIT_DIR="$(mktemp -d "$AUDIT_ROOT/agentcore-build.XXXXXX")"

CONSTRAINTS="$AUDIT_DIR/runtime-constraints.txt"

LOCK_BEFORE="$(checksum "$LOCKFILE")"

printf '%s\n' "$LOCK_BEFORE" \
    > "$AUDIT_DIR/lock-before.sha256"

printf 'Audit directory: %s\n' "$AUDIT_DIR"

printf 'Runtime lock SHA-256: %s\n' "$LOCK_BEFORE"


stage "3. Synchronize runtime source"

"$PYTHON_BIN" package_agentcore.py 2>&1 | \
    tee "$AUDIT_DIR/source-packaging.log"


stage "4. Validate source parity"

"$PYTHON_BIN" package_agentcore.py --check 2>&1 | \
    tee "$AUDIT_DIR/source-parity.log"


stage "5. Export locked runtime dependencies"

(
    cd "$RUNTIME_DIR"

    unset VIRTUAL_ENV

    uv export \
        --locked \
        --no-dev \
        --no-emit-project \
        --no-hashes \
        --format requirements-txt \
        --output-file "$CONSTRAINTS"
) 2>&1 | tee "$AUDIT_DIR/constraints-export.log"

[[ -s "$CONSTRAINTS" ]] || \
    fail "Constraints file is missing or empty"

CONSTRAINTS_BEFORE="$(checksum "$CONSTRAINTS")"

printf 'Constraints SHA-256: %s\n' "$CONSTRAINTS_BEFORE"

REQUIREMENTS_METADATA="$(
    requirements_fingerprint "$CONSTRAINTS"
)"

read -r REQUIREMENTS_COUNT REQUIREMENTS_SHA \
    <<< "$REQUIREMENTS_METADATA"

printf 'Exported requirements: %s\n' "$REQUIREMENTS_COUNT"

printf 'Requirements SHA-256: %s\n' "$REQUIREMENTS_SHA"

printf '%s\n' "$REQUIREMENTS_METADATA" \
    > "$AUDIT_DIR/requirements-fingerprint.txt"

stage "6. Build constrained AgentCore artifact"

BUILD_STARTED_NS="$(
    "$PYTHON_BIN" -c 'import time; print(time.time_ns())'
)"

printf 'Build started ns: %s\n' "$BUILD_STARTED_NS"

printf '%s\n' "$BUILD_STARTED_NS" \
    > "$AUDIT_DIR/build-started-ns.txt"

UV_CONSTRAINT="$CONSTRAINTS" \
    agentcore build 2>&1 | \
    tee "$AUDIT_DIR/agentcore-build.log"


stage "7. Validate lockfile and constraints integrity"

LOCK_AFTER="$(checksum "$LOCKFILE")"

CONSTRAINTS_AFTER="$(checksum "$CONSTRAINTS")"

[[ "$LOCK_BEFORE" == "$LOCK_AFTER" ]] || \
    fail "Runtime lockfile changed during build"

[[ "$CONSTRAINTS_BEFORE" == "$CONSTRAINTS_AFTER" ]] || \
    fail "Exported constraints changed during build"

printf '%s\n' "$LOCK_AFTER" \
    > "$AUDIT_DIR/lock-after.sha256"

printf 'Lockfile integrity: PASS\n'
printf 'Constraints integrity: PASS\n'

validate_assembly_freshness \
    "$CDK_OUT/manifest.json" \
    "$BUILD_STARTED_NS" \
    2>&1 | tee "$AUDIT_DIR/assembly-freshness.log"

stage "8. Validate staged dependencies"

"$PYTHON_BIN" validate_dependencies.py \
    --constraints "$CONSTRAINTS" \
    --staging-dir "$STAGING_DIR" \
    2>&1 | tee "$AUDIT_DIR/dependency-validation.log"


stage "9. Resolve active deployment artifact"

ARTIFACT="$(
    "$PYTHON_BIN" resolve_agentcore_artifact.py \
        --cdk-out "$CDK_OUT" \
        --project "$PROJECT" \
        --target "$TARGET" \
        --runtime "$RUNTIME"
)"

require_file "$ARTIFACT"

printf '%s\n' "$ARTIFACT" | \
    tee "$AUDIT_DIR/resolved-artifact.txt"

ARTIFACT_BEFORE="$(checksum "$ARTIFACT")"


stage "10. Validate deployment artifact"

"$PYTHON_BIN" validate_artifact.py \
    --artifact "$ARTIFACT" \
    --constraints "$CONSTRAINTS" \
    --staging-dir "$STAGING_DIR" \
    2>&1 | tee "$AUDIT_DIR/artifact-validation.log"


stage "11. Preserve audit evidence"

ARTIFACT_AFTER="$(checksum "$ARTIFACT")"

[[ "$ARTIFACT_BEFORE" == "$ARTIFACT_AFTER" ]] || \
    fail "Artifact changed during validation"

PRESERVED_ARTIFACT="$AUDIT_DIR/$(basename "$ARTIFACT")"

cp -p "$ARTIFACT" "$PRESERVED_ARTIFACT"

PRESERVED_SHA="$(checksum "$PRESERVED_ARTIFACT")"

[[ "$ARTIFACT_AFTER" == "$PRESERVED_SHA" ]] || \
    fail "Preserved artifact checksum mismatch"

[[ "$(checksum "$LOCKFILE")" == "$LOCK_BEFORE" ]] || \
    fail "Runtime lockfile changed during validation"

[[ "$(checksum "$CONSTRAINTS")" == "$CONSTRAINTS_BEFORE" ]] || \
    fail "Constraints changed during validation"

{
    printf '%s  %s\n' "$ARTIFACT_AFTER" "$ARTIFACT"
    printf '%s  %s\n' "$PRESERVED_SHA" "$PRESERVED_ARTIFACT"
    printf '%s  %s\n' "$LOCK_AFTER" "$LOCKFILE"
    printf '%s  %s\n' "$CONSTRAINTS_AFTER" "$CONSTRAINTS"
} > "$AUDIT_DIR/checksums.sha256"


stage "12. Build completion"

{
    printf 'Status: PASS\n'
    printf 'Project: %s\n' "$PROJECT"
    printf 'Target: %s\n' "$TARGET"
    printf 'Runtime: %s\n' "$RUNTIME"
    printf 'Artifact: %s\n' "$ARTIFACT"
    printf 'Preserved artifact: %s\n' "$PRESERVED_ARTIFACT"
    printf 'Artifact SHA-256: %s\n' "$ARTIFACT_AFTER"
    printf 'Lockfile SHA-256: %s\n' "$LOCK_AFTER"
    printf 'Constraints SHA-256: %s\n' "$CONSTRAINTS_AFTER"
    printf 'Exported requirements: %s\n' "$REQUIREMENTS_COUNT"
    printf 'Requirements SHA-256: %s\n' "$REQUIREMENTS_SHA"
    printf 'Build started ns: %s\n' "$BUILD_STARTED_NS"
    printf 'Assembly freshness: PASS\n'
    printf 'Audit directory: %s\n' "$AUDIT_DIR"
    printf 'AWS deployment: NOT PERFORMED\n'
} | tee "$AUDIT_DIR/build-summary.txt"

printf '\nAGENTCORE VALIDATED BUILD: PASS\n'
