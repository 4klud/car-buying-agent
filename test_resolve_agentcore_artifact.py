
"""Unit tests for AgentCore deployment artifact resolution."""

import contextlib
import io
import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from resolve_agentcore_artifact import (
    ArtifactResolutionError,
    main,
    resolve_artifact,
)


class TestResolveAgentCoreArtifact(unittest.TestCase):
    """Validate artifact resolution using isolated CDK fixtures."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.root = Path(self.temp_dir.name)
        self.cdk_out = self.root / "cdk.out"
        self.cdk_out.mkdir()

        self.project = "carbuyingagent"
        self.target = "default"
        self.runtime = "carbuyingruntime"

        self.runtime_name = (
            f"{self.project}_{self.target}_{self.runtime}"
        )

        self.stack_id = "AgentCore-carbuyingagent-default"
        self.asset_manifest_id = f"{self.stack_id}.assets"

        self.template_name = f"{self.stack_id}.template.json"
        self.asset_manifest_name = f"{self.stack_id}.assets.json"

        self.bucket = "synthetic-test-assets"
        self.object_key = "runtime-test.zip"
        self.zip_name = "asset.runtime-test.zip"

        self.artifact_path = self.cdk_out / self.zip_name

        with ZipFile(self.artifact_path, "w") as archive:
            archive.writestr(
                "main.py",
                "print('synthetic runtime')",
            )

        self.assembly = {
            "version": "55.0.0",
            "artifacts": {
                self.asset_manifest_id: {
                    "type": "cdk:asset-manifest",
                    "properties": {
                        "file": self.asset_manifest_name,
                    },
                },
                self.stack_id: {
                    "type": "aws:cloudformation:stack",
                    "properties": {
                        "templateFile": self.template_name,
                        "tags": {
                            "agentcore:project-name": self.project,
                            "agentcore:target-name": self.target,
                        },
                    },
                    "dependencies": [
                        self.asset_manifest_id,
                    ],
                },
            },
        }

        self.template = {
            "Resources": {
                "RuntimeResource": {
                    "Type": "AWS::BedrockAgentCore::Runtime",
                    "Properties": {
                        "AgentRuntimeName": self.runtime_name,
                        "AgentRuntimeArtifact": {
                            "CodeConfiguration": {
                                "Code": {
                                    "S3": {
                                        "Bucket": self.bucket,
                                        "Prefix": self.object_key,
                                    },
                                },
                                "Runtime": "PYTHON_3_14",
                                "EntryPoint": [
                                    "opentelemetry-instrument",
                                    "main.py",
                                ],
                            },
                        },
                    },
                },
            },
        }

        self.asset_manifest = {
            "version": "55.0.0",
            "files": {
                "runtime-asset": {
                    "source": {
                        "path": self.zip_name,
                        "packaging": "file",
                    },
                    "destinations": {
                        "test-destination": {
                            "bucketName": self.bucket,
                            "objectKey": self.object_key,
                            "region": "us-west-2",
                        },
                    },
                },
            },
            "dockerImages": {},
        }

        self.write_fixtures()

    def write_json(self, filename, data):
        """Write a synthetic JSON document."""

        path = self.cdk_out / filename

        path.write_text(
            json.dumps(data, indent=2),
            encoding="utf-8",
        )

    def write_fixtures(self):
        """Persist the current fixture dictionaries."""

        self.write_json(
            "manifest.json",
            self.assembly,
        )

        self.write_json(
            self.template_name,
            self.template,
        )

        self.write_json(
            self.asset_manifest_name,
            self.asset_manifest,
        )

    def run_resolution(self, **overrides):
        """Resolve the synthetic deployment artifact."""

        arguments = {
            "cdk_out": self.cdk_out,
            "project": self.project,
            "target": self.target,
            "runtime": self.runtime,
        }

        arguments.update(overrides)

        return resolve_artifact(**arguments)

    def assert_resolution_failure(
        self,
        expected_message,
        **overrides,
    ):
        """Require a controlled artifact resolution failure."""

        with self.assertRaises(
            ArtifactResolutionError
        ) as context:

            self.run_resolution(**overrides)

        self.assertIn(
            expected_message,
            str(context.exception),
        )

    def runtime_properties(self):
        """Return the synthetic runtime properties."""

        return self.template["Resources"][
            "RuntimeResource"
        ]["Properties"]

    def runtime_s3(self):
        """Return the runtime S3 artifact reference."""

        return self.runtime_properties()[
            "AgentRuntimeArtifact"
        ]["CodeConfiguration"]["Code"]["S3"]

    def asset_source(self):
        """Return the synthetic asset source."""

        return self.asset_manifest["files"][
            "runtime-asset"
        ]["source"]

    def asset_destination(self):
        """Return the synthetic asset destination."""

        return self.asset_manifest["files"][
            "runtime-asset"
        ]["destinations"]["test-destination"]

    # ---------------------------------------------------------
    # Successful resolution
    # ---------------------------------------------------------

    def test_resolve_valid_artifact(self):
        result = self.run_resolution()

        self.assertEqual(
            result,
            self.artifact_path.resolve(),
        )

    def test_ignores_unreferenced_zip(self):
        other_zip = self.cdk_out / "asset.newer.zip"

        with ZipFile(other_zip, "w") as archive:
            archive.writestr("other.py", "pass")

        self.assertEqual(
            self.run_resolution(),
            self.artifact_path.resolve(),
        )

    def test_ignores_unreferenced_manifest(self):
        self.write_json(
            "old.assets.json",
            {"files": {}},
        )

        self.assertEqual(
            self.run_resolution(),
            self.artifact_path.resolve(),
        )

    def test_duplicate_dependency_reference(self):
        stack = self.assembly["artifacts"][self.stack_id]

        stack["dependencies"].append(
            self.asset_manifest_id
        )

        self.write_fixtures()

        self.assertEqual(
            self.run_resolution(),
            self.artifact_path.resolve(),
        )

    def test_multiple_destinations_same_asset(self):
        asset = self.asset_manifest["files"]["runtime-asset"]

        asset["destinations"]["second-destination"] = {
            "bucketName": self.bucket,
            "objectKey": self.object_key,
        }

        self.write_fixtures()

        self.assertEqual(
            self.run_resolution(),
            self.artifact_path.resolve(),
        )

    # ---------------------------------------------------------
    # Stack and runtime selection
    # ---------------------------------------------------------

    def test_invalid_project(self):
        self.assert_resolution_failure(
            "Expected exactly one stack",
            project="unknown-project",
        )

    def test_invalid_target(self):
        self.assert_resolution_failure(
            "Expected exactly one stack",
            target="unknown-target",
        )

    def test_ambiguous_stack(self):
        original = self.assembly["artifacts"][self.stack_id]

        self.assembly["artifacts"]["duplicate-stack"] = (
            json.loads(json.dumps(original))
        )

        self.write_fixtures()

        self.assert_resolution_failure("found 2")

    def test_invalid_runtime(self):
        self.assert_resolution_failure(
            "Expected exactly one runtime",
            runtime="unknown-runtime",
        )

    def test_ambiguous_runtime(self):
        resources = self.template["Resources"]

        resources["DuplicateRuntime"] = json.loads(
            json.dumps(resources["RuntimeResource"])
        )

        self.write_fixtures()

        self.assert_resolution_failure("found 2")

    def test_unsupported_runtime_artifact(self):
        self.runtime_properties()["AgentRuntimeArtifact"] = {
            "ContainerConfiguration": {
                "ContainerUri": "synthetic-container",
            },
        }

        self.write_fixtures()

        self.assert_resolution_failure(
            "Expected JSON object: CodeConfiguration"
        )

    # ---------------------------------------------------------
    # Manifest validation
    # ---------------------------------------------------------

    def test_missing_assembly_manifest(self):
        (self.cdk_out / "manifest.json").unlink()

        self.assert_resolution_failure(
            "Local file not found"
        )

    def test_invalid_assembly_json(self):
        (self.cdk_out / "manifest.json").write_text(
            "{invalid-json",
            encoding="utf-8",
        )

        self.assert_resolution_failure(
            "Unable to read JSON file"
        )

    def test_assembly_not_json_object(self):
        self.write_json("manifest.json", [])

        self.assert_resolution_failure(
            "Expected JSON object"
        )

    def test_missing_template(self):
        (self.cdk_out / self.template_name).unlink()

        self.assert_resolution_failure(
            "Local file not found"
        )

    def test_missing_asset_manifest(self):
        (self.cdk_out / self.asset_manifest_name).unlink()

        self.assert_resolution_failure(
            "Local file not found"
        )

    def test_missing_assembly_dependency(self):
        del self.assembly["artifacts"][
            self.asset_manifest_id
        ]

        self.write_fixtures()

        self.assert_resolution_failure(
            "Missing assembly dependency"
        )

    def test_no_asset_manifest_dependencies(self):
        self.assembly["artifacts"][
            self.stack_id
        ]["dependencies"] = []

        self.write_fixtures()

        self.assert_resolution_failure(
            "No asset manifest dependencies found"
        )

    # ---------------------------------------------------------
    # Asset matching
    # ---------------------------------------------------------

    def test_bucket_mismatch(self):
        self.asset_destination()["bucketName"] = (
            "different-bucket"
        )

        self.write_fixtures()

        self.assert_resolution_failure(
            "Expected exactly one matching file asset"
        )

    def test_object_key_mismatch(self):
        self.asset_destination()["objectKey"] = (
            "different-object.zip"
        )

        self.write_fixtures()

        self.assert_resolution_failure(
            "Expected exactly one matching file asset"
        )

    def test_ambiguous_asset(self):
        files = self.asset_manifest["files"]

        files["duplicate-asset"] = json.loads(
            json.dumps(files["runtime-asset"])
        )

        self.write_fixtures()

        self.assert_resolution_failure("found 2")

    def test_unsupported_asset_packaging(self):
        self.asset_source()["packaging"] = "zip"

        self.write_fixtures()

        self.assert_resolution_failure(
            "Unsupported asset packaging"
        )

    def test_missing_asset_source_path(self):
        del self.asset_source()["path"]

        self.write_fixtures()

        self.assert_resolution_failure(
            "Expected non-empty string"
        )

    def test_unresolved_bucket_expression(self):
        self.runtime_s3()["Bucket"] = {
            "Ref": "UnresolvedBucket",
        }

        self.write_fixtures()

        self.assert_resolution_failure(
            "Expected non-empty string: runtime S3 Bucket"
        )

    def test_unresolved_object_key_expression(self):
        self.runtime_s3()["Prefix"] = {
            "Fn::Sub": "${UnresolvedKey}",
        }

        self.write_fixtures()

        self.assert_resolution_failure(
            "Expected non-empty string: runtime S3 Prefix"
        )

    # ---------------------------------------------------------
    # Filesystem security
    # ---------------------------------------------------------

    def test_missing_local_artifact(self):
        self.artifact_path.unlink()

        self.assert_resolution_failure(
            "Local file not found"
        )

    def test_non_zip_artifact(self):
        other_file = self.cdk_out / "runtime.txt"

        other_file.write_text(
            "not a ZIP",
            encoding="utf-8",
        )

        self.asset_source()["path"] = other_file.name

        self.write_fixtures()

        self.assert_resolution_failure(
            "Resolved artifact is not a ZIP"
        )

    def test_absolute_asset_path(self):
        self.asset_source()["path"] = str(
            self.artifact_path.resolve()
        )

        self.write_fixtures()

        self.assert_resolution_failure(
            "Unsafe local file path"
        )

    def test_parent_directory_traversal(self):
        self.asset_source()["path"] = "../outside.zip"

        self.write_fixtures()

        self.assert_resolution_failure(
            "Unsafe local file path"
        )

    def test_windows_style_asset_path(self):
        self.asset_source()["path"] = (
            "C:\\outside\\runtime.zip"
        )

        self.write_fixtures()

        self.assert_resolution_failure(
            "Unsafe local file path"
        )

    def test_symlink_escape(self):
        outside = self.root / "outside.zip"

        outside.write_bytes(
            self.artifact_path.read_bytes()
        )

        link = self.cdk_out / "linked.zip"

        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic links unavailable")

        self.asset_source()["path"] = link.name

        self.write_fixtures()

        self.assert_resolution_failure(
            "File escapes CDK output directory"
        )

    # ---------------------------------------------------------
    # CLI behavior
    # ---------------------------------------------------------

    def test_cli_success(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        arguments = [
            "resolve_agentcore_artifact.py",
            "--cdk-out",
            str(self.cdk_out),
        ]

        with patch("sys.argv", arguments):
            with contextlib.redirect_stdout(stdout):
                with contextlib.redirect_stderr(stderr):
                    status = main()

        self.assertEqual(status, 0)

        self.assertEqual(
            stdout.getvalue().strip(),
            str(self.artifact_path.resolve()),
        )

        self.assertEqual(stderr.getvalue(), "")

    def test_cli_failure(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        arguments = [
            "resolve_agentcore_artifact.py",
            "--cdk-out",
            str(self.cdk_out),
            "--target",
            "unknown-target",
        ]

        with patch("sys.argv", arguments):
            with contextlib.redirect_stdout(stdout):
                with contextlib.redirect_stderr(stderr):
                    status = main()

        self.assertEqual(status, 1)
        self.assertEqual(stdout.getvalue(), "")

        self.assertIn(
            "Artifact resolution failed",
            stderr.getvalue(),
        )

    def test_cli_explicit_arguments(self):
        stdout = io.StringIO()

        arguments = [
            "resolve_agentcore_artifact.py",
            "--cdk-out",
            str(self.cdk_out),
            "--project",
            self.project,
            "--target",
            self.target,
            "--runtime",
            self.runtime,
        ]

        with patch("sys.argv", arguments):
            with contextlib.redirect_stdout(stdout):
                status = main()

        self.assertEqual(status, 0)

        self.assertEqual(
            stdout.getvalue().strip(),
            str(self.artifact_path.resolve()),
        )


if __name__ == "__main__":
    unittest.main()
