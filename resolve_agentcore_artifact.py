
"""Resolve the active AgentCore CodeZip deployment artifact."""

import argparse
import json
import sys

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent

CDK_OUT = PROJECT_ROOT / "agentcore" / "cdk" / "cdk.out"

DEFAULT_PROJECT = "carbuyingagent"
DEFAULT_TARGET = "default"
DEFAULT_RUNTIME = "carbuyingruntime"


class ArtifactResolutionError(ValueError):
    """Raised when a deployment artifact cannot be resolved."""


def require_mapping(value, description: str) -> dict:
    """Require a JSON object."""

    if not isinstance(value, dict):
        raise ArtifactResolutionError(
            f"Expected JSON object: {description}"
        )

    return value


def require_string(value, description: str) -> str:
    """Require a non-empty string."""

    if not isinstance(value, str) or not value.strip():
        raise ArtifactResolutionError(
            f"Expected non-empty string: {description}"
        )

    return value


def read_json(path: Path) -> dict:
    """Read a JSON object from disk."""

    try:
        data = json.loads(
            path.read_text(encoding="utf-8")
        )

    except (OSError, ValueError) as exc:
        raise ArtifactResolutionError(
            f"Unable to read JSON file: {path}: {exc}"
        ) from exc

    return require_mapping(data, str(path))


def resolve_local_file(
    directory: Path,
    relative_path: str,
) -> Path:
    """Resolve an existing file inside the CDK output directory."""

    relative_path = require_string(
        relative_path,
        "local file path",
    )

    candidate = Path(relative_path)

    if (
        candidate.is_absolute()
        or ".." in candidate.parts
        or "\\" in relative_path
        or ":" in relative_path
    ):
        raise ArtifactResolutionError(
            f"Unsafe local file path: {relative_path}"
        )

    root = directory.resolve()
    resolved = (root / candidate).resolve()

    if not resolved.is_relative_to(root):
        raise ArtifactResolutionError(
            f"File escapes CDK output directory: {relative_path}"
        )

    if not resolved.is_file():
        raise ArtifactResolutionError(
            f"Local file not found: {resolved}"
        )

    return resolved


def select_stack(
    artifacts: dict,
    project: str,
    target: str,
) -> tuple[str, dict]:
    """Select exactly one stack using AgentCore tags."""

    matches = []

    for artifact_id, artifact in artifacts.items():

        artifact = require_mapping(
            artifact,
            artifact_id,
        )

        if artifact.get("type") != "aws:cloudformation:stack":
            continue

        properties = require_mapping(
            artifact.get("properties"),
            f"{artifact_id} properties",
        )

        tags = require_mapping(
            properties.get("tags", {}),
            f"{artifact_id} tags",
        )

        if (
            tags.get("agentcore:project-name") == project
            and tags.get("agentcore:target-name") == target
        ):
            matches.append((artifact_id, artifact))

    if len(matches) != 1:
        raise ArtifactResolutionError(
            f"Expected exactly one stack for "
            f"project={project}, target={target}; "
            f"found {len(matches)}"
        )

    return matches[0]


def get_runtime_reference(
    template: dict,
    runtime_name: str,
) -> tuple[str, str]:
    """Return the selected runtime's S3 bucket and object key."""

    resources = require_mapping(
        template.get("Resources"),
        "CloudFormation Resources",
    )

    matches = []

    for logical_id, resource in resources.items():

        resource = require_mapping(
            resource,
            logical_id,
        )

        if resource.get("Type") != "AWS::BedrockAgentCore::Runtime":
            continue

        properties = require_mapping(
            resource.get("Properties"),
            f"{logical_id} Properties",
        )

        if properties.get("AgentRuntimeName") == runtime_name:
            matches.append(properties)

    if len(matches) != 1:
        raise ArtifactResolutionError(
            f"Expected exactly one runtime named "
            f"{runtime_name}; found {len(matches)}"
        )

    properties = matches[0]

    artifact = require_mapping(
        properties.get("AgentRuntimeArtifact"),
        "AgentRuntimeArtifact",
    )

    configuration = require_mapping(
        artifact.get("CodeConfiguration"),
        "CodeConfiguration",
    )

    code = require_mapping(
        configuration.get("Code"),
        "Code",
    )

    s3 = require_mapping(
        code.get("S3"),
        "S3",
    )

    bucket = require_string(
        s3.get("Bucket"),
        "runtime S3 Bucket",
    )

    object_key = require_string(
        s3.get("Prefix"),
        "runtime S3 Prefix",
    )

    return bucket, object_key


def find_matching_assets(
    asset_manifest: dict,
    bucket: str,
    object_key: str,
) -> list[str]:
    """Find file assets matching the runtime S3 reference."""

    files = require_mapping(
        asset_manifest.get("files", {}),
        "asset manifest files",
    )

    matches = []

    for asset_id, asset in files.items():

        asset = require_mapping(
            asset,
            asset_id,
        )

        destinations = require_mapping(
            asset.get("destinations", {}),
            f"{asset_id} destinations",
        )

        matched = False

        for destination in destinations.values():

            destination = require_mapping(
                destination,
                f"{asset_id} destination",
            )

            if (
                destination.get("bucketName") == bucket
                and destination.get("objectKey") == object_key
            ):
                matched = True

        if not matched:
            continue

        source = require_mapping(
            asset.get("source"),
            f"{asset_id} source",
        )

        if source.get("packaging") != "file":
            raise ArtifactResolutionError(
                f"Unsupported asset packaging: {asset_id}"
            )

        source_path = require_string(
            source.get("path"),
            f"{asset_id} source path",
        )

        matches.append(source_path)

    return matches


def resolve_artifact(
    cdk_out: Path = CDK_OUT,
    project: str = DEFAULT_PROJECT,
    target: str = DEFAULT_TARGET,
    runtime: str = DEFAULT_RUNTIME,
) -> Path:
    """Resolve the ZIP referenced by the active runtime stack."""

    cdk_out = Path(cdk_out).resolve()

    manifest_path = resolve_local_file(
        cdk_out,
        "manifest.json",
    )

    assembly = read_json(manifest_path)

    artifacts = require_mapping(
        assembly.get("artifacts"),
        "CDK assembly artifacts",
    )

    stack_id, stack = select_stack(
        artifacts,
        project,
        target,
    )

    properties = require_mapping(
        stack.get("properties"),
        f"{stack_id} properties",
    )

    template_path = resolve_local_file(
        cdk_out,
        properties.get("templateFile"),
    )

    template = read_json(template_path)

    runtime_name = f"{project}_{target}_{runtime}"

    bucket, object_key = get_runtime_reference(
        template,
        runtime_name,
    )

    dependencies = stack.get("dependencies", [])

    if not isinstance(dependencies, list):
        raise ArtifactResolutionError(
            f"Invalid stack dependencies: {stack_id}"
        )

    if not all(
        isinstance(item, str)
        for item in dependencies
    ):
        raise ArtifactResolutionError(
            f"Invalid stack dependency identifier: {stack_id}"
        )

    matches = []
    manifest_count = 0

    for dependency_id in dict.fromkeys(dependencies):

        if dependency_id not in artifacts:
            raise ArtifactResolutionError(
                f"Missing assembly dependency: {dependency_id}"
            )

        dependency = require_mapping(
            artifacts[dependency_id],
            dependency_id,
        )

        if dependency.get("type") != "cdk:asset-manifest":
            continue

        manifest_count += 1

        dependency_properties = require_mapping(
            dependency.get("properties"),
            f"{dependency_id} properties",
        )

        asset_manifest_path = resolve_local_file(
            cdk_out,
            dependency_properties.get("file"),
        )

        asset_manifest = read_json(
            asset_manifest_path
        )

        matches.extend(
            find_matching_assets(
                asset_manifest,
                bucket,
                object_key,
            )
        )

    if manifest_count == 0:
        raise ArtifactResolutionError(
            "No asset manifest dependencies found"
        )

    if len(matches) != 1:
        raise ArtifactResolutionError(
            f"Expected exactly one matching file asset; "
            f"found {len(matches)}"
        )

    artifact_path = resolve_local_file(
        cdk_out,
        matches[0],
    )

    if artifact_path.suffix.lower() != ".zip":
        raise ArtifactResolutionError(
            f"Resolved artifact is not a ZIP: {artifact_path}"
        )

    return artifact_path


def main() -> int:
    """Command-line entry point."""

    parser = argparse.ArgumentParser(
        description="Resolve the active AgentCore CodeZip artifact"
    )

    parser.add_argument(
        "--cdk-out",
        type=Path,
        default=CDK_OUT,
    )

    parser.add_argument(
        "--project",
        default=DEFAULT_PROJECT,
    )

    parser.add_argument(
        "--target",
        default=DEFAULT_TARGET,
    )

    parser.add_argument(
        "--runtime",
        default=DEFAULT_RUNTIME,
    )

    args = parser.parse_args()

    try:
        artifact = resolve_artifact(
            cdk_out=args.cdk_out,
            project=args.project,
            target=args.target,
            runtime=args.runtime,
        )

    except (ArtifactResolutionError, OSError, RuntimeError) as exc:

        print(
            f"Artifact resolution failed: {exc}",
            file=sys.stderr,
        )

        return 1

    print(artifact)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
