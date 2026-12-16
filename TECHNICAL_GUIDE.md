# Car-Buying AI Agent — Technical Guide

This guide summarizes what to understand and be able to explain after completing the eight-week project. Use [COMMANDS.md](COMMANDS.md) for exact operational commands and [README.md](README.md) for architecture and measured results.

## 1. Eight-week learning roadmap

| Week | Focus | Knowledge to retain |
|---|---|---|
| 1 | Agent foundation | Model configuration, agent loop, tool selection and execution |
| 2 | Hooks, skills and steering | Lifecycle events, reusable instructions, tool-call review |
| 3 | Buyer constraints and tools | Input validation, inventory grounding, deterministic calculations |
| 4 | Sessions and preferences | Stateful versus stateless execution, session separation |
| 5 | AgentCore deployment | Managed runtime, application entrypoint, packaging, CDK |
| 6 | Security and operations | IAM trust and permissions, CloudWatch, tracing, CI |
| 7 | Evaluation and governance | Structured traces, scoring, disclosure checks, manual review |
| 8 | Runtime readiness | Locked dependencies, artifact integrity, ARM64 regression, deployment verification |
| Closeout | Security remediation | Vulnerability scanning, transitive dependencies, immutable CI references, residual risk |

## 2. Essential concepts

### Agent orchestration

The model interprets a buyer request and chooses tools. Strands orchestrates tool execution and returns results to the model. The model produces a response using those results. Tools perform inventory filtering and loan calculations; the model is not the source of financial arithmetic or inventory facts.

Hooks observe tool lifecycle events. Skills provide task-specific guidance. LLM steering reviews proposed tool calls in local stateful mode; it is not a deterministic security boundary.

### State and deployment

Local sessions use SnapshotSessionManager and LocalFileStorage. Buyer preferences are bound to session IDs. The deployed AgentCore entrypoint and independent evaluation cases use stateless agents. Session IDs are not authentication.

AgentCore hosts the packaged application, while Bedrock supplies model inference. CDK defines infrastructure and synthesizes CloudFormation. IAM controls runtime access; CloudWatch and OpenTelemetry provide operational evidence.

### Evaluation and governance

Unit tests verify deterministic behavior. Live evaluation checks actual model-assisted behavior on selected cases. Tool scoring, disclosure checks and a combined quality gate provide measurable evidence; manual semantic review remains necessary. Three successful scenarios do not establish universal reliability. Evaluation gates do not block production responses in this implementation.

### CI/CD and security

CI runs tests and builds validated artifacts without deploying AWS resources. Deployment is manual. Lockfiles constrain dependency resolution; SHA-256 identifies artifact bytes but does not establish safety. A pinned action SHA prevents a mutable tag from silently changing the executed revision. Least privilege limits access, and trust conditions restrict who can assume a role.

## 3. Commands to practice

```bash
git status --short --branch
git diff
git log --oneline -5
source .venv/bin/activate
python -m pip check
python -m unittest discover -s . -p "test_*.py" -v
python package_agentcore.py --check
python agent.py --session buyer-a
```

The last command invokes live Bedrock when requests are submitted and may incur charges. Consult COMMANDS.md for deployment, evaluation and runtime validation procedures.

## 4. Advanced procedures — understand, do not memorize

| Procedure | Why it exists |
|---|---|
| Dependency vulnerability scanning | Identify known advisories, including transitive packages |
| Artifact checksums | Detect unexpected byte changes |
| Reproducible build comparison | Test whether selected build conditions yield identical bytes |
| Linux ARM64 container tests | Detect target-platform compatibility issues before deployment |
| CloudFormation comparison | Identify unintended infrastructure and permission changes |
| Evidence manifests | Associate validation results with source and artifacts |
| Isolated audit environments | Reduce interference from local configuration and credentials |

## 5. Technical Q&A

**How did you reduce hallucinations?** Ground recommendations in synthetic inventory tools, perform deterministic calculations, add skills and disclosure guidance, and evaluate selected outputs. Narrative inaccuracies remain possible.

**Why separate local and deployed execution?** Local stateful sessions demonstrate preference persistence; stateless deployment and evaluation avoid dependence on local files and isolate evaluation cases.

**How did you secure the runtime?** Use a dedicated IAM role, trust conditions, scoped model and logging permissions, dependency validation and CI hardening. The static comparison is not proof of live least privilege.

**How did you measure reliability?** Use unit tests, structured tool traces, deterministic scoring, response disclosure checks and manual review. Report the scope and sample size of each metric.

**How did you validate deployment readiness?** Build from locked dependencies, inspect artifact contents and native libraries, run isolated ARM64 tests and verify evidence. CI does not deploy or test live AWS inference.

**How did you handle vulnerable dependencies?** Scan the development and runtime inventories, resolve compatible upgrades, test candidates, compare synthesized infrastructure and merge through CI. Document residual advisories rather than claiming zero risk.

## 6. Evidence worth presenting

- 319 passing automated Python tests.
- 101/101 runtime acceptance checks across five Linux ARM64 suites.
- 115/115 target-platform dependency versions matched.
- Two byte-identical candidate artifact builds.
- Three local live evaluation scenarios, 32/32 automated checks and separate manual review.
- Response disclosure pass rate improved from 66.67% to 100% across the three evaluated cases.
- Prior AWS deployment version 3 was verified READY; the security-remediated candidate has not been redeployed.
- PR #15 merged successfully with both post-merge CI workflows passing.

These metrics describe different validation stages, not a single live production test. See SECURITY.md for remaining limitations.
