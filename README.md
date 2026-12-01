# Car-Buying AI Agent

[![Python CI](https://github.com/4klud/car-buying-agent/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/4klud/car-buying-agent/actions/workflows/ci.yml)

An AI-powered car-buying assistant built with Python, the AWS Strands Agents SDK, Amazon Bedrock, and Amazon Bedrock AgentCore.

The project demonstrates the end-to-end development of an AI agent, including tool orchestration, deterministic business logic, persistent local sessions, cloud deployment, IAM security hardening, observability, automated testing, agent evaluation, and AI governance.

## Project Highlights

| Achievement | Result |
|---|---|
| Foundation model | Claude Sonnet 4.6 |
| Local demonstration inventory | 100 synthetic vehicles |
| Cloud runtime | Amazon Bedrock AgentCore |
| Infrastructure as Code | AWS CDK and CloudFormation |
| Automated regression tests | 128 passing |
| Live evaluation scenarios | 3/3 passed |
| Automated evaluation checks | 32/32 passed |
| Combined automated quality gate | 100% pass rate |
| Manual semantic review | 3/3 scenarios passed |
| Response disclosure improvement | 66.67% to 100% |

Evaluation results reflect the final three-case local validation completed on December 1, 2026. They do not establish universal agent reliability.

## Technology Stack

| Category | Technology |
|---|---|
| Programming language | Python 3.13 |
| Agent framework | AWS Strands Agents SDK |
| Foundation model | Anthropic Claude Sonnet 4.6 |
| Model inference | Amazon Bedrock |
| Managed runtime | Amazon Bedrock AgentCore |
| Infrastructure | AWS CDK, TypeScript, CloudFormation |
| Security | AWS IAM |
| Observability | Amazon CloudWatch, OpenTelemetry |
| Agent extensions | Strands Hooks, Skills and LLM Steering |
| Testing | Python unittest |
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

This diagram represents the logical project architecture. The deployed AgentCore runtime reflects an earlier validated deployment; Week 7 evaluation and governance changes have been validated locally and have not yet been deployed.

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

If the project environment already exists, activate it instead of recreating it.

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
# Intentionally deploy application changes
agentcore deploy --target default
```

Deployment can modify AWS resources. Review the AWS account, region, runtime configuration and CDK changes before deploying.

The Week 7 evaluation and governance changes have not been deployed to the existing runtime.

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

### Observability

The project uses structured tool execution logging to capture:

- Tool execution start.
- Tool execution completion.
- Execution duration.
- Tool failures when available.

The deployed runtime integrates with Amazon CloudWatch and OpenTelemetry for operational monitoring.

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

Week 7 added 83 automated tests, representing a 184.4% increase in test count from the Week 6 baseline.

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

The workflow installs dependencies, validates Python syntax and executes the automated regression suite.

Live Bedrock evaluation is performed separately because it requires AWS credentials and may incur inference charges.

GitHub Actions does not automatically deploy the AgentCore runtime.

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
- Week 7 governance changes have not yet been deployed to AgentCore.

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
| Week 7 | Agent evaluation, reliability and AI governance | Implemented and locally validated |

## Future Enhancements

- Expand evaluation datasets and adversarial test scenarios.
- Automate final-response semantic grounding checks.
- Improve structured recommendation generation.
- Benchmark reliability and latency across repeated evaluation trials.
- Resolve strict and inclusive price-boundary differences.
- Evaluate production-ready session and preference storage.
- Implement stronger application authentication and authorization.
- Evaluate the deployed AgentCore endpoint using the governance framework.
- Introduce controlled deployment automation.

## Documentation

| Document | Description |
|---|---|
| [Command Reference](COMMANDS.md) | Development, testing, AWS, evaluation and Git commands |
| [Evaluation Framework](evaluations/README.md) | Evaluation architecture, implementation and usage |
| [AI Governance Review](evaluations/governance_review.md) | Governance findings, remediation and validation evidence |

## Conclusion

This project demonstrates an AI engineering lifecycle extending beyond basic language model integration.

It combines agent orchestration, deterministic business logic, cloud infrastructure, security, observability, automated regression testing, live model evaluation and documented AI governance into a single reproducible development project.