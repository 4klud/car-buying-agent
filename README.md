# Car-Buying AI Agent

[![Python CI](https://github.com/4klud/car-buying-agent/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/4klud/car-buying-agent/actions/workflows/ci.yml)

[![AgentCore Validation](https://github.com/4klud/car-buying-agent/actions/workflows/agentcore-build.yml/badge.svg?branch=main)](https://github.com/4klud/car-buying-agent/actions/workflows/agentcore-build.yml)

An AI-powered car-buying assistant built with Python, the AWS Strands Agents SDK, Amazon Bedrock, and Amazon Bedrock AgentCore.

The project demonstrates the end-to-end development of an AI agent, including tool orchestration, deterministic business logic, persistent local sessions, cloud deployment, IAM security hardening, observability, automated testing, agent evaluation, and AI governance.

## Project Highlights

| Achievement | Result |
|---|---|
| Foundation model | Claude Sonnet 4.6 |
| Local demonstration inventory | 100 synthetic vehicles |
| Cloud runtime | Amazon Bedrock AgentCore |
| Infrastructure as Code | AWS CDK and CloudFormation |
| Automated regression tests | 319 passing |
| Linux ARM64 runtime regression suites | 5/5 passed |
| Runtime acceptance checks | 101/101 passed |
| Locked runtime dependencies | 115 validated |
| Latest post-merge AgentCore CI | Passed — 2m 41s |
| Latest post-merge Python CI | Passed — 28s |
| Candidate artifact reproducibility | Two byte-identical builds |
| Last verified AWS deployment | Version 3 — READY (December 8, 2026) |
| Local live evaluation scenarios | 3/3 passed |
| Automated evaluation checks | 32/32 passed |
| Combined automated quality gate | 100% pass rate |
| Manual semantic review | 3/3 scenarios passed |
| Response disclosure improvement | 66.67% to 100% |

Evaluation results reflect the final three-case local validation completed on December 1, 2026. They do not establish universal agent reliability.

The December 9 security remediation (PR #15) passed both post-merge workflows. Its updated dependencies have not been deployed to AWS.

## Technology Stack

| Category | Technology |
|---|---|
| Programming language | Python 3.13 development, Python 3.14 runtime |
| Agent framework | AWS Strands Agents SDK 1.63.0 |
| Foundation model | Anthropic Claude Sonnet 4.6 |
| Model inference | Amazon Bedrock |
| Managed runtime | Amazon Bedrock AgentCore |
| Infrastructure | AWS CDK 2.278.0, TypeScript, CloudFormation |
| Security | AWS IAM |
| Observability | Amazon CloudWatch, OpenTelemetry |
| Agent extensions | Strands Hooks, Skills and LLM Steering |
| Testing | Python unittest, Linux ARM64 Docker regression |
| Evaluation | Deterministic scoring and rule-based disclosure checks |
| Continuous integration | GitHub Actions |
| Version control | Git and GitHub |

## Agent Architecture

```mermaid
flowchart TD
    U[Buyer Request] --> L[Local Stateful Agent]
    U --> R[AgentCore Runtime]

    L --> S[Local Sessions and Buyer Preferences]
    L --> ST[LLM Steering]

    L --> A[Strands Agent Orchestration]
    R --> A

    A <--> B[Amazon Bedrock - Claude Sonnet 4.6]
    A <--> T[Vehicle and Financing Tools]

    T --> I[Synthetic Vehicle Inventory]
    T --> F[Deterministic Financing Logic]

    A --> H[Hooks and Skills]
    R --> C[CloudWatch Observability]

    E[Local Evaluation Runner] --> V[Fresh Stateless Agent]
    V <--> B
    V <--> T
    V --> Q[Structured Evaluation Evidence]

    Q --> D[Deterministic Scoring]
    Q --> G[Response Disclosure Checks]

    D --> P[Combined Automated Quality Gate]
    G --> P

    P --> J[JSON Evaluation Reports]
    J -.-> M[Manual Semantic Review]
```

This diagram represents the logical project architecture. The Week 7 governance changes were deployed during Week 8 to AgentCore runtime version 3 and validated through deployed evaluation and CloudWatch observability.

## Core Components

| Component | Responsibility |
|---|---|
| `agent.py` | Model configuration, agent creation, tools, prompts and CLI |
| `inventory.py` | Synthetic demonstration vehicle inventory |
| `tools.py` | Vehicle search, comparison and financing tools |
| `buyer_constraints.py` | Deterministic vehicle filtering |
| `financing.py` | Shared deterministic loan calculations |
| `hooks.py` | Tool execution logging |
| `steering.py` | LLM-based tool-call review |
| `session.py` | Local conversation session management |
| `buyer_preferences.py` | Structured buyer preference persistence |
| `preference_tools.py` | Session-bound preference and financing tools |
| `skills/vehicle-evaluation/SKILL.md` | Vehicle evaluation and grounding guidance |
| `agentcore_app.py` | AgentCore application entrypoint |
| `package_agentcore.py` | Runtime application packaging |
| `agentcore/` | AgentCore configuration and infrastructure |
| `evaluations/` | Agent evaluation and AI governance framework |
| `.github/workflows/ci.yml` | Automated Python regression testing |

## Current Capabilities

### Vehicle Discovery and Comparison

- Search 100 synthetic vehicle records.
- Filter vehicles by price, type, mileage, make, model, model year and fuel type.
- Apply strict mileage constraints when requested.
- Sort and limit vehicle search results.
- Compare selected vehicles using available inventory attributes.
- Generate recommendations based on supported vehicle data.

### Financing

- Calculate estimated monthly auto loan payments.
- Validate financing inputs.
- Calculate principal and interest using deterministic Python logic.
- Support financing using explicitly supplied parameters.
- Support saved financing preferences in local stateful sessions.

### Agent Orchestration

- Natural-language request interpretation using Claude Sonnet 4.6.
- Tool selection and execution through Strands Agents.
- Vehicle evaluation guidance through Agent Skills.
- Structured tool execution logging through Hooks.
- LLM-based tool-call review in stateful mode.

### Evaluation and Governance

- Structured tool execution evidence.
- Deterministic tool and business-logic scoring.
- Inventory grounding validation.
- Financing accuracy validation.
- Rule-based response disclosure checks.
- Combined automated evaluation quality gates.
- Timestamped JSON evaluation reports.
- Manual semantic review and documented governance findings.

## Agent Execution Modes

| Capability | Local Stateful | Stateless |
|---|---|---|
| Vehicle search | Supported | Supported |
| Vehicle comparison | Supported | Supported |
| Explicit financing calculations | Supported | Supported |
| Tool logging | Supported | Supported |
| Agent Skills | Supported | Supported |
| Persistent conversation sessions | Supported | Not enabled |
| Saved buyer preferences | Supported | Not enabled |
| LLM-based steering | Supported | Not enabled |

The deployed AgentCore entrypoint creates a stateless agent.

The live evaluation framework also creates a fresh stateless agent for each evaluation scenario, preventing persistent buyer preferences from influencing independent evaluation cases.

## Session Management

The local stateful agent uses Strands `SnapshotSessionManager` with `LocalFileStorage` to persist conversation sessions.

Each session is identified by a validated session ID.

```bash
python agent.py --session buyer-a
```

A separate buyer session can be started with:

```bash
python agent.py --session buyer-b
```

Session data is stored locally under `sessions/` and excluded from Git.

Session IDs provide logical session separation but are not a substitute for user authentication and authorization.

## Buyer Preference Management

The local stateful agent can save and retrieve:

- Vehicle type.
- Maximum vehicle price.
- Maximum mileage.
- Down payment.
- Annual percentage rate.
- Loan term.

Preferences are persisted independently of conversation history.

| Tool | Purpose |
|---|---|
| `save_buyer_preferences` | Save or update buyer preferences |
| `get_buyer_preferences` | Retrieve saved preferences |
| `calculate_saved_financing` | Calculate financing using stored preferences |

Preference tools are bound to the active session ID.

## Financing Architecture

The project supports two financing tools.

### calculate_payment

Calculates financing using explicitly supplied vehicle price, down payment, annual interest rate and loan term.

### calculate_saved_financing

Calculates financing using a vehicle price and the active buyer's saved down payment, APR and loan term.

Both tools use the shared `calculate_loan_payment()` function in `financing.py`.

The language model interprets financing requests and selects tools. Deterministic Python code performs the actual financial calculations.

### Validated Financing Example

| Parameter | Value |
|---|---:|
| Vehicle price | $24,500.00 |
| Down payment | $5,000.00 |
| Amount financed | $19,500.00 |
| APR | 7% |
| Loan term | 60 months |
| Estimated monthly payment | $386.12 |
| Reported total interest | $3,667.40 |

This example was validated during the final Week 7 evaluation.

Financing results are estimates and exclude taxes, fees, insurance and other ownership costs. Financing approval is not guaranteed.

## Running the Agent

### Prerequisites

- Python 3.13.
- AWS CLI configured with valid credentials.
- Appropriate Amazon Bedrock invocation permissions.
- Access to the configured Claude Sonnet 4.6 inference profile.

### Configure the Local Environment

```bash
python -m venv .venv

source .venv/bin/activate

python -m pip install --upgrade pip

pip install -r requirements.txt
```

If the project environment already exists, activate it and rerun `python -m pip install -r requirements.txt` followed by `python -m pip check`. A fresh environment is preferable when exact dependency parity is needed.

### Verify AWS Identity

```bash
AWS_PAGER="" aws sts get-caller-identity
```

The agent uses the following model configuration:

| Property | Value |
|---|---|
| Model ID | `us.anthropic.claude-sonnet-4-6` |
| Region | `us-west-2` |
| Temperature | 0.2 |

### Start a Local Agent Session

```bash
python agent.py --session buyer-a
```

Example requests:

- Find SUVs under $30,000 with fewer than 35,000 miles.
- Find sedans under $25,000.
- Compare selected vehicles.
- Calculate the monthly payment for a $24,500 vehicle with $5,000 down, 7% APR and a 60-month loan term.

Type `exit` to end the conversation.

Live agent interactions may incur Amazon Bedrock inference charges.

## AWS AgentCore Deployment

The project has been successfully deployed to Amazon Bedrock AgentCore Runtime using AWS CDK and CloudFormation.

The validated deployment uses:

- Managed AgentCore Runtime.
- Stateless agent execution.
- CodeZip application packaging.
- IAM-based authentication.
- A dedicated runtime execution role.
- Amazon CloudWatch logging and observability.
- OpenTelemetry instrumentation.

Deployment is manually initiated using the AgentCore CLI.

```bash
# Inspect deployment status
agentcore status
```

```bash
# Build and validate the deployment artifact
bash scripts/build_agentcore.sh
```

```bash
# Intentionally deploy using validated dependency constraints
# Set CONSTRAINTS to the runtime-constraints.txt file
# produced by the successful validated build.
UV_CONSTRAINT="$CONSTRAINTS" \
  agentcore deploy --target default --region us-west-2
```

Deployment can modify AWS resources. Review the AWS account, region, runtime configuration and CDK changes before deploying.

The updated application and governance controls were
successfully deployed on December 8, 2026.

| Deployment verification | Result |
|---|---|
| CloudFormation stack | UPDATE_COMPLETE |
| AgentCore runtime version | 3 |
| Runtime status | READY |
| DEFAULT endpoint live version | 3 |
| Endpoint status | READY |
| Previous deployment artifact | Accessibility verified |

Deployment remains manually initiated and uses the validated
dependency constraints. The deployment command performs its
own build and is not a direct promotion of the CI artifact.

The December 8 deployment predates PR #15. The updated dependency candidate was validated locally and in CI, not redeployed.

## Runtime Readiness and Release Validation

Week 8 introduced an automated build and runtime validation
pipeline designed to detect deployment packaging,
dependency and runtime compatibility issues.

### Validated Build Pipeline

- Synchronize application modules and Agent Skills.
- Validate source parity using SHA-256 checksums.
- Export locked Python runtime dependencies.
- Build AgentCore deployment artifacts with dependency constraints.
- Validate 115 target-platform dependencies.
- Resolve the active CDK deployment artifact dynamically.
- Validate ZIP integrity, source contents and native ARM64 libraries.
- Preserve build evidence and artifact checksums.

### Linux ARM64 Runtime Regression

The packaged application is tested in an isolated Linux
ARM64 container using Python 3.14.

| Regression suite | Result |
|---|---|
| Packaged OpenTelemetry launcher | PASS |
| Artifact smoke testing | PASS |
| Application functional testing | PASS |
| HTTP integration testing | PASS |
| OpenTelemetry span regression | PASS |

The container tests use read-only artifact mounts, disabled
network access, restricted Linux capabilities and no AWS
credentials.

### Runtime Acceptance Results

| Metric | Result |
|---|---:|
| Regression suites | 5/5 |
| Acceptance checks | 101/101 |
| Failed checks | 0 |
| Original runtime evidence files | 8 |
| Evidence checksum manifest entries | 10 |
| GitHub Actions runtime suite duration | 29.632 seconds |

The acceptance pipeline validates runtime behavior and
evidence integrity. It does not establish comprehensive
security assurance or exact equivalence with the managed
AWS execution environment.

## Security and Observability

### Security Controls

- Dedicated AgentCore runtime execution role.
- Scoped Bedrock model invocation permissions.
- IAM trust policy conditions.
- Scoped runtime logging and application artifact permissions.
- CloudWatch metric namespace restrictions.
- Validated local session identifiers.
- Session-bound preference tools.
- Local session and evaluation report exclusion from Git.

The pre-publication review added immutable SHA pins for all six GitHub Actions references, disabled checkout credential persistence in both workflows, and retained read-only repository permissions. Python dependency scans reported no known vulnerabilities in the remediated candidate at scan time. A low-severity CDK transitive advisory remains documented in [SECURITY.md](SECURITY.md).

### Observability

The project uses structured tool execution logging to capture:

- Tool execution start.
- Tool execution completion.
- Execution duration.
- Tool failures when available.

The deployed runtime integrates with Amazon CloudWatch and OpenTelemetry for operational monitoring.

Post-deployment CloudWatch validation confirmed tool
execution logging and OpenTelemetry trace collection.

An observed three-hour monitoring window recorded:

- 5 OpenTelemetry sessions and 5 traces.
- Approximately 23,600 tokens.
- Reported token cost of $0.119.
- Observed AgentCore error rate of 0%.

A financing invocation trace contained nine spans,
approximately 3.74 seconds of latency, 4,145 tokens,
and a reported cost of $0.018.

These measurements describe a small observed sample,
not a production service-level guarantee or total AWS cost.

The local evaluation framework extends observability by recording structured tool arguments, execution status, results and durations.

AWS credentials, private session data and sensitive execution evidence should never be committed to the repository.

## Automated Testing

Run the complete regression suite:

```bash
python -m unittest discover -s . -p "test_*.py" -v
```

### Test Suite Growth

| Milestone | Passing Tests |
|---|---:|
| Week 4 — Sessions and preferences | 27 |
| Week 6 — Inventory and cloud security | 45 |
| Week 7 — Deterministic evaluation | 48 |
| Week 7 — Structured tracing | 57 |
| Week 7 — Scoring engine | 87 |
| Week 7 — Evaluation integration | 95 |
| Week 7 — Response governance | 120 |
| Week 7 — Governance integration | 128 |
| Week 8 — Runtime readiness and acceptance | 319 |

Week 7 added 83 automated tests, representing a 184.4% increase in test count from the Week 6 baseline.

Week 8 added 191 automated tests, representing a 149.2%
increase from the Week 7 baseline.

The final local regression run completed all 319 tests
successfully in 0.649 seconds.

Test count growth is not a measurement of source-code coverage.

Automated tests use deterministic logic and mocked external dependencies where applicable and do not require live Bedrock inference.

## Agent Evaluation Framework

The evaluation framework separates tool execution correctness from selected model-generated response requirements.

### Evaluation Layers

1. Agent execution validation.
2. Structured tool execution tracing.
3. Deterministic tool and business-logic scoring.
4. Rule-based response disclosure evaluation.
5. Combined automated quality gate.
6. Separate manual semantic review.

### Evaluation Scenarios

| Case | Category | Objective |
|---|---|---|
| EVAL-001 | Buyer constraints | SUV price and mileage adherence |
| EVAL-002 | Inventory grounding | Sedan budget and inventory consistency |
| EVAL-003 | Financing | Monthly payment and principal accuracy |

### Run Live Evaluations

```bash
# Run all scenarios
python -m evaluations.run_live_evaluation

# Run an individual scenario
python -m evaluations.run_live_evaluation --case EVAL-001
```

Live evaluations execute the local stateless agent using Amazon Bedrock inference. They do not invoke the deployed AgentCore endpoint.

### Final Evaluation Results

| Case | Deterministic | Disclosure | Combined Gate | Manual Review |
|---|---:|---:|---|---|
| EVAL-001 | 9/9 | 2/2 | Pass | Pass |
| EVAL-002 | 8/8 | 2/2 | Pass | Pass |
| EVAL-003 | 7/7 | 4/4 | Pass | Pass |
| Total | 24/24 | 8/8 | 3/3 | 3/3 |

Additional results:

- Execution success rate: 100%.
- Automated evaluation checks: 32/32 passed.
- Combined automated quality gate pass rate: 100%.
- Average execution latency: 6.670 seconds.
- CLI exit code: 0.

See the [Evaluation Framework Guide](evaluations/README.md) for implementation details, commands, scoring criteria and report structure.

### Deployed Runtime Validation — Week 8

The three existing evaluation scenarios were also exercised
against AgentCore runtime version 3.

| Case | Observed deployed result |
|---|---|
| EVAL-001 | Six qualifying SUVs; buyer constraints respected |
| EVAL-002 | Eleven qualifying sedans; minor narrative accuracy finding |
| EVAL-003 | Correct estimated monthly payment of $386.12 |

Inventory responses included fictional-data disclosures.
The financing response included estimate, cost exclusion
and approval disclaimers.

The EVAL-002 finding concerns model-generated narrative
accuracy. Vehicle count and price constraints passed,
but complete record-level grounding was not independently
verified during the deployed evaluation.

These deployed checks were manually reviewed and are
separate from the automated Week 7 evaluation results.

## AI Governance

The governance framework combines preventive controls, detective controls and evaluation enforcement.

| Control Type | Implementation |
|---|---|
| Preventive | System prompts, Agent Skills, stateful steering and deterministic business logic |
| Detective | Tool tracing, deterministic scoring, disclosure checks and manual review |
| Evaluation enforcement | Combined automated quality gate |
| Auditability | JSON reports, source revisions, checksums and governance documentation |

### Governance Findings Addressed

- Missing demonstration inventory disclosures.
- Unsupported reliability and capability claims.
- Unsupported vehicle condition inferences.
- Unsupported recommendation rankings.
- Financing disclosure consistency.
- Unsupported vehicle size and classification claims.

### Measured Governance Improvement

| Metric | Historical Baseline | Final Evaluation |
|---|---:|---:|
| Execution success rate | 100% | 100% |
| Deterministic tool pass rate | 100% | 100% |
| Response disclosure pass rate | 66.67% | 100% |
| Individual disclosure checks | 7/8 | 8/8 |

Response disclosure compliance improved by 33.33 percentage points across the three evaluated scenarios.

The final manual review identified no material unsupported vehicle claims in the evaluated sample.

Detailed findings, remediation evidence, audit checksums and residual risks are documented in the [AI Governance Review](evaluations/governance_review.md).

## Continuous Integration

GitHub Actions automatically executes the Python CI workflow for:

- Pushes to `main`.
- Pull requests targeting `main`.
- Manually triggered workflow runs.

The Python CI workflow installs dependencies, validates
Python syntax, executes automated regression tests and
checks AgentCore source parity.

A separate AgentCore Build and Runtime Validation workflow
automates:

- Validated deployment artifact construction.
- Locked dependency and artifact validation.
- Native Linux ARM64 runtime regression testing.
- Runtime acceptance and evidence integrity validation.
- Publication of validation summaries.
- Upload of validation evidence with 14-day retention.

The AgentCore validation job has a 30-minute timeout.

The successful Week 8 workflow completed in 2 minutes
and 39 seconds, with all five runtime suites and all
101 acceptance checks passing.

The workflow does not require live AWS credentials and
does not deploy AWS resources.

Live Bedrock evaluation is performed separately because it requires AWS credentials and may incur inference charges.

GitHub Actions does not automatically deploy the AgentCore runtime.

After PR #15 merged at `9c8ffe2`, AgentCore validation and Python CI both passed (2m 41s and 28s respectively).

## Known Limitations

- Vehicle inventory contains synthetic demonstration data rather than live dealership listings.
- Financing estimates do not represent lender offers or approval decisions.
- Local session persistence is not a production-ready multi-user storage solution.
- Session IDs alone do not provide secure user authentication.
- Natural-language requests may not consistently select saved-financing tools.
- The evaluation dataset currently contains only three scenarios.
- Rule-based disclosure checks may produce false positives and false negatives.
- Semantic grounding requires manual review.
- Automated scoring does not independently validate every final response statement.
- Evaluation quality gates do not block production runtime responses.
- Strict evaluation price boundaries differ from inclusive tool filtering behavior.
- Model-generated narrative inaccuracies remain possible.
- Two isolated candidate builds produced byte-identical artifacts; this does not guarantee reproducibility across arbitrary environments or future builds.
- The updated dependencies have not been validated through live AWS inference. See [SECURITY.md](SECURITY.md) for residual security limitations.
- Static artifact validation is not a comprehensive vulnerability scan.
- Container testing does not fully replicate the managed AWS environment.
- Deployed endpoint evaluation remains manually reviewed.
- AWS deployment is manually initiated.

The project is a development and portfolio demonstration, not a production vehicle purchasing or financing platform.

## Project Progress

| Phase | Focus | Status |
|---|---|---|
| Week 1 | Agent foundation and basic tools | Complete |
| Week 2 | Hooks, skills and steering | Complete |
| Week 3 | Buyer constraints and tool improvements | Complete |
| Week 4 | Persistent sessions and buyer preferences | Complete |
| Week 5 | AgentCore deployment and runtime validation | Complete |
| Week 6 | Inventory expansion, IAM hardening, observability and CI | Complete |
| Week 7 | Agent evaluation, reliability and AI governance | Complete |
| Week 8 | Runtime readiness, automated build validation and deployed verification | Complete |
| Pre-publication | Dependency remediation and CI hardening | Complete |

## Future Enhancements

- Expand evaluation datasets and adversarial test scenarios.
- Automate final-response semantic grounding checks.
- Improve structured recommendation generation.
- Benchmark reliability and latency across repeated evaluation trials.
- Resolve strict and inclusive price-boundary differences.
- Evaluate production-ready session and preference storage.
- Implement stronger application authentication and authorization.
- Automate deployed AgentCore endpoint evaluation and semantic scoring.
- Introduce controlled deployment automation.

## Documentation

| Document | Description |
|---|---|
| [Learning Guide](LEARNING_GUIDE.md) | Essential concepts and interview preparation |
| [Security](SECURITY.md) | Security controls, validation and residual risks |
| [Command Reference](COMMANDS.md) | Development, testing, AWS, evaluation and Git commands |
| [Evaluation Framework](evaluations/README.md) | Evaluation architecture, implementation and usage |
| [AI Governance Review](evaluations/governance_review.md) | Governance findings, remediation and validation evidence |

## Conclusion

This project demonstrates an AI engineering lifecycle extending beyond basic language model integration.

It combines agent orchestration, deterministic business logic, cloud infrastructure, security, observability, automated regression testing, live model evaluation and documented AI governance into a single development project.

The completed implementation demonstrates a production-oriented
AI engineering workflow spanning application development,
cloud infrastructure, dependency-controlled packaging,
isolated runtime testing, continuous integration, deployment
verification and AI governance.

The project remains a portfolio demonstration rather than
a production vehicle purchasing or financing service.

## License

This project is licensed under the Apache License 2.0.
See the [LICENSE](LICENSE) file for details.
