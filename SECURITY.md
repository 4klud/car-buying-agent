# Security

## Security Controls

- Least-privilege IAM design for AgentCore Runtime.
- GitHub Actions pinned to immutable commit SHAs.
- Read-only CI repository permissions.
- Checkout credential persistence disabled.
- Locked runtime dependencies and artifact integrity validation.
- Isolated Linux ARM64 runtime regression testing.
- Source and Git history secret scanning.

## Validation Results

The dependency remediation candidate achieved:

- 319 automated Python tests passed.
- 101/101 runtime acceptance checks passed.
- 115/115 runtime dependency versions matched.
- Five Linux ARM64 regression suites passed.
- Two byte-for-byte identical deployment artifact builds.
- No known Python dependency vulnerabilities reported
  at the time of candidate scanning.
- No unintended IAM permission expansion identified
  in the synthesized template comparison.

## Known Limitations

- AWS CDK 2.278.0 bundles minimatch 11.0.9, which has
  one known low-severity advisory (GHSA-3924-r96c-gp9w).
  Remediation depends on an upstream CDK update.
- Complete npm configuration isolation remains unverified.
- AgentCore CLI telemetry opt-out remains unverified.
- The historical baseline CloudFormation template was not
  conclusively linked to the audited main commit.
- The updated dependency candidate passed local runtime
  validation but has not been deployed to AWS.
- Live AWS inference and external telemetry delivery were
  outside the scope of candidate runtime testing.

## Reporting Security Issues

Please report security vulnerabilities privately to the
repository maintainer. Do not disclose credentials,
sensitive infrastructure details, or exploit information
in public issues.
