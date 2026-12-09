"""Execute the validated AgentCore artifact on Linux ARM64."""

import hashlib
import importlib
import importlib.metadata
import os
import platform
import sys
import zipfile
from pathlib import Path


ARTIFACT = Path("/input/artifact.zip")
EXTRACT_DIR = Path("/tmp/agentcore-runtime")
EXPECTED_SHA = os.environ["EXPECTED_SHA"]


def stage(title):
    print("\n" + "=" * 60, flush=True)
    print(title, flush=True)
    print("=" * 60, flush=True)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


stage("1. Linux runtime environment")

print("Operating system:", platform.system())
print("Architecture:", platform.machine())
print("Python:", platform.python_version())
print("C library:", platform.libc_ver())

require(
    platform.system() == "Linux",
    "Expected Linux operating system",
)

require(
    platform.machine() in ("aarch64", "arm64"),
    "Expected ARM64 architecture",
)

require(
    sys.version_info[:2] == (3, 14),
    "Expected Python 3.14",
)

print("LINUX ENVIRONMENT: PASS")


stage("2. Deployment artifact integrity")

require(ARTIFACT.is_file(), "Deployment artifact missing")

with ARTIFACT.open("rb") as handle:
    actual_sha = hashlib.file_digest(
        handle,
        "sha256",
    ).hexdigest()

print("Expected SHA-256:", EXPECTED_SHA)
print("Actual SHA-256:  ", actual_sha)

require(
    actual_sha == EXPECTED_SHA,
    "Deployment artifact checksum mismatch",
)

print("ARTIFACT CHECKSUM: PASS")


stage("3. Deployment artifact extraction")

EXTRACT_DIR.mkdir(parents=True, exist_ok=False)

with zipfile.ZipFile(ARTIFACT) as archive:
    entries = archive.infolist()

    print("Archive entries:", len(entries))

    invalid_entry = archive.testzip()

    require(
        invalid_entry is None,
        f"Archive CRC failure: {invalid_entry}",
    )

    archive.extractall(EXTRACT_DIR)

print("Extraction directory:", EXTRACT_DIR)

os.chdir(EXTRACT_DIR)

sys.path.insert(0, str(EXTRACT_DIR))

require(
    (EXTRACT_DIR / "main.py").is_file(),
    "Runtime entrypoint missing",
)

require(
    (EXTRACT_DIR / "agentcore_app.py").is_file(),
    "AgentCore application missing",
)

print("ARCHIVE EXTRACTION: PASS")


stage("4. Packaged dependency metadata")

distributions = sorted(
    importlib.metadata.distributions(
        path=[str(EXTRACT_DIR)]
    ),
    key=lambda dist: dist.metadata["Name"].lower(),
)

print("Packaged distributions:", len(distributions))

require(
    len(distributions) == 115,
    "Unexpected packaged dependency count",
)

for dist in distributions:
    print(
        f"  {dist.metadata['Name']}=={dist.version}"
    )

print("PACKAGED DEPENDENCIES: PASS")


stage("5. Dependency import execution")

dependency_modules = [
    "boto3",
    "botocore",
    "strands",
    "bedrock_agentcore",
    "pydantic",
    "pydantic_core",
    "cryptography",
    "httpx",
    "anyio",
    "uvicorn",
    "starlette",
    "opentelemetry.trace",
    "opentelemetry.sdk.trace",
]

for name in dependency_modules:
    module = importlib.import_module(name)

    origin = getattr(module, "__file__", None)

    require(
        origin is not None,
        f"Unable to identify module origin: {name}",
    )

    require(
        Path(origin).resolve().is_relative_to(EXTRACT_DIR),
        f"Module loaded outside deployment artifact: {name}",
    )

    print(f"[PASS] {name}")
    print(f"       {origin}")

print(
    f"DEPENDENCY IMPORTS: PASS "
    f"({len(dependency_modules)}/{len(dependency_modules)})"
)


stage("6. Native extension execution")

from pydantic import BaseModel
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class Vehicle(BaseModel):
    price: float
    mileage: int


vehicle = Vehicle.model_validate_json(
    '{"price": 24500, "mileage": 30340}'
)

require(vehicle.price == 24500.0, "Price validation failed")
require(vehicle.mileage == 30340, "Mileage validation failed")

print("[PASS] Pydantic native validation")

key = AESGCM.generate_key(bit_length=128)
cipher = AESGCM(key)

nonce = os.urandom(12)
plaintext = b"AgentCore Linux ARM64 smoke test"

encrypted = cipher.encrypt(nonce, plaintext, None)
decrypted = cipher.decrypt(nonce, encrypted, None)

require(
    decrypted == plaintext,
    "Cryptography round-trip failed",
)

print("[PASS] Cryptography AES-GCM execution")

native_files = sorted(EXTRACT_DIR.rglob("*.so"))

print("Native .so files:", len(native_files))

for path in native_files:
    print(" ", path.relative_to(EXTRACT_DIR))

print("NATIVE EXTENSION EXECUTION: PASS")


stage("7. Application module imports")

application_modules = [
    "agent",
    "agentcore_app",
    "buyer_constraints",
    "buyer_preferences",
    "financing",
    "hooks",
    "inventory",
    "preference_tools",
    "session",
    "steering",
    "tools",
]

for name in application_modules:
    module = importlib.import_module(name)

    origin = Path(module.__file__).resolve()

    require(
        origin.is_relative_to(EXTRACT_DIR),
        f"Application module loaded outside artifact: {name}",
    )

    print(f"[PASS] {name}")

print(
    f"APPLICATION IMPORTS: PASS "
    f"({len(application_modules)}/{len(application_modules)})"
)


stage("8. Linux artifact smoke test summary")

print("Artifact SHA-256:", actual_sha)
print("Python:", platform.python_version())
print("Architecture:", platform.machine())
print("Packaged distributions:", len(distributions))
print("Dependency imports:", len(dependency_modules))
print("Application imports:", len(application_modules))
print("Native functional checks: 2/2")
print("AWS inference calls: NOT PERFORMED")
print("AWS deployment: NOT PERFORMED")

print("\nLINUX ARM64 ARTIFACT SMOKE TEST: PASS")
