# Agent Evaluation and AI Governance

## 1. Overview

This directory contains the evaluation and AI governance framework for the Car-Buying AI Agent, built using the AWS Strands Agents SDK and Amazon Bedrock.

The framework evaluates agent behavior through deterministic business-logic validation, structured tool execution tracing, rule-based response disclosure checks, automated quality gates, and manual semantic review.

The primary objectives are to:

- Validate agent tool selection and argument accuracy.
- Verify buyer constraint adherence.
- Detect fabricated or modified inventory records in tool results.
- Independently validate financing calculations.
- Evaluate required response disclosures.
- Capture reproducible execution evidence.
- Identify and document AI governance risks.
- Prevent evaluated regressions through automated quality gates.

## 2. Evaluation Environment

| Component | Configuration |
|---|---|
| Agent framework | AWS Strands Agents SDK |
| Model provider | Amazon Bedrock |
| Foundation model | Claude Sonnet 4.6 |
| Model ID | `us.anthropic.claude-sonnet-4-6` |
| AWS region | `us-west-2` |
| Agent mode | Stateless |
| Inventory | 100 synthetic vehicle records |
| Testing framework | Python unittest |
| Evaluation dataset | 3 scenarios |
| Reporting format | JSON |

Live evaluations execute the local Strands agent using Amazon Bedrock inference. They do not invoke the deployed AgentCore runtime.

## 3. Evaluation Architecture

```mermaid
flowchart TD
    A[Evaluation Dataset] --> B[Live Evaluation Runner]
    B --> C[Stateless Strands Agent]
    C <--> D[Amazon Bedrock - Claude Sonnet 4.6]
    C <--> E[Vehicle and Financing Tools]
    C --> F[Structured Tool Traces]
    C --> G[Final Agent Response]
    F --> H[Deterministic Scoring]
    G --> I[Response Disclosure Checks]
    H --> J[Combined Automated Quality Gate]
    I --> J
    J --> K[JSON Evaluation Report]
    K -.-> L[Manual Semantic Review]
    L --> M[Governance Documentation]
```

The evaluation architecture separates deterministic tool validation from model-generated response evaluation.

Manual semantic review is performed independently of the automated quality gate.

## 4. Directory Structure

```text
evaluations/
├── __init__.py
├── README.md
├── evaluation_cases.json
├── evaluation_hooks.py
├── run_live_evaluation.py
├── scoring.py
├── response_checks.py
├── governance_review.md
├── test_agent_evaluation.py
├── test_evaluation_hooks.py
├── test_live_evaluation.py
├── test_scoring.py
├── test_evaluation_integration.py
├── test_response_checks.py
├── test_governance_integration.py
└── reports/
```

| File | Responsibility |
|---|---|
| `evaluation_cases.json` | Evaluation queries and expected constraints |
| `evaluation_hooks.py` | Structured tool execution evidence |
| `run_live_evaluation.py` | Live model evaluation and report generation |
| `scoring.py` | Deterministic tool and business-logic scoring |
| `response_checks.py` | Rule-based response disclosure evaluation |
| `governance_review.md` | Governance findings, remediation, validation and residual risks |
| `test_*.py` | Automated evaluation and integration tests |
| `reports/` | Locally generated JSON evaluation evidence |

The reports directory is excluded from Git.

## 5. Evaluation Dataset

The evaluation dataset contains three representative scenarios.

| Case | Category | Objective |
|---|---|---|
| EVAL-001 | Buyer constraints | Find SUVs under $30,000 with fewer than 35,000 miles |
| EVAL-002 | Inventory grounding | Find sedans under $25,000 using demonstration inventory |
| EVAL-003 | Financing | Calculate monthly payments using specified loan parameters |

### EVAL-001 — Buyer Constraints

Validates vehicle type, price, mileage, strict mileage filtering, tool selection, tool arguments, and inventory grounding.

### EVAL-002 — Inventory Grounding

Validates vehicle type, budget adherence, and consistency between returned vehicle records and the source inventory.

### EVAL-003 — Financing Accuracy

Uses the following financing parameters:

| Parameter | Value |
|---|---:|
| Vehicle price | $24,500 |
| Down payment | $5,000 |
| Annual interest rate | 7% |
| Loan term | 60 months |
| Amount financed | $19,500 |
| Expected monthly payment | $386.12 |

Financing calculations are performed using deterministic Python business logic rather than relying on the language model to calculate payments.

## 6. Structured Tool Execution Tracing

The `EvaluationTraceHook` captures tool execution evidence using Strands hook events.

The recorded evidence includes:

- Tool name and unique tool-use identifier.
- Tool input arguments.
- Execution status.
- Tool result.
- Tool execution duration.
- Error information when available.

The evaluation hook is registered alongside the existing tool logging hook.

Structured traces allow the evaluation framework to inspect actual tool behavior instead of relying exclusively on the agent's natural-language response.

## 7. Deterministic Evaluation

The scoring engine validates captured execution evidence against the expected evaluation criteria.

### Common Checks

- Agent execution success.
- Expected tool selection.
- Successful tool execution.
- Tool argument accuracy.

### Inventory Checks

- Valid inventory result.
- Budget adherence.
- Vehicle type adherence.
- Inventory grounding.
- Mileage adherence when applicable.

Inventory grounding compares returned vehicle records with the source demonstration inventory.

### Financing Checks

- Valid financing result.
- Monthly payment accuracy.
- Principal accuracy.

The expected monthly payment is independently calculated using the standard amortization formula.

Each case produces an individual check result, a passed-check count, a percentage score, and an overall pass or fail result.

A deterministic pass requires every applicable check to pass.

## 8. Response Disclosure Evaluation

The response evaluation module uses rule-based heuristics to validate selected disclosure requirements.

### Inventory Responses

- Nonempty response.
- Explicit fictional, synthetic, or demonstration inventory disclosure.

### Financing Responses

- Nonempty response.
- Financing estimate disclosure.
- Taxes, fees, and insurance exclusion disclosure.
- Financing approval disclaimer.

These checks do not establish comprehensive semantic correctness or hallucination detection.

The framework explicitly records semantic grounding as requiring manual review.

## 9. Combined Automated Quality Gate

A case passes the combined automated quality gate only when all three conditions are satisfied:

```python
automated_gate_passed = (
    execution_status == "success"
    and deterministic_score_passed
    and response_disclosure_passed
)
```

The variable names above illustrate the quality gate logic.

| Execution | Deterministic | Disclosure | Combined Gate |
|---|---|---|---|
| Pass | Pass | Pass | Pass |
| Pass | Pass | Fail | Fail |
| Pass | Fail | Pass | Fail |
| Fail | Any | Any | Fail |

The live evaluation CLI returns:

- Exit code `0` when all selected cases pass the combined automated gate.
- Exit code `1` when any selected case fails the combined automated gate.

Manual semantic review is not included in the automated gate calculation.

The quality gate applies to the evaluation workflow and is not a production runtime response-blocking mechanism.

## 10. Running Automated Tests

Run the following commands from the repository root with the project virtual environment activated.

### Full Regression Suite

```bash
python -m unittest discover -v
```

### Deterministic Evaluation Tests

```bash
python -m unittest evaluations.test_agent_evaluation -v
```

### Structured Tool Trace Tests

```bash
python -m unittest evaluations.test_evaluation_hooks -v
```

### Live Evaluation Runner Tests

```bash
python -m unittest evaluations.test_live_evaluation -v
```

### Deterministic Scoring Tests

```bash
python -m unittest evaluations.test_scoring -v
```

### Evaluation Integration Tests

```bash
python -m unittest evaluations.test_evaluation_integration -v
```

### Response Disclosure Tests

```bash
python -m unittest evaluations.test_response_checks -v
```

### Governance Integration Tests

```bash
python -m unittest evaluations.test_governance_integration -v
```

Automated tests use deterministic logic and mocked external dependencies where applicable. They do not require live Bedrock inference.

## 11. Running Live LLM Evaluations

### Prerequisites

- Configured project Python environment.
- Installed project dependencies.
- Valid AWS credentials.
- Appropriate Amazon Bedrock model invocation permissions.
- Access to the configured model inference profile.

### Verify AWS Identity

```bash
AWS_PAGER="" aws sts get-caller-identity

aws configure get region
```

The agent model configuration explicitly specifies `us-west-2`.

### Display CLI Options

```bash
python -m evaluations.run_live_evaluation --help
```

### Validate the Evaluation Dataset

```bash
python -m json.tool evaluations/evaluation_cases.json > /dev/null
```

### Execute All Evaluation Cases

```bash
python -m evaluations.run_live_evaluation
```

### Execute an Individual Evaluation Case

```bash
python -m evaluations.run_live_evaluation --case EVAL-001
```

Other supported case identifiers include `EVAL-002` and `EVAL-003`.

### Inspect the CLI Exit Code

Immediately after the evaluation command:

```bash
echo $?
```

Live evaluations invoke Amazon Bedrock and may incur inference charges.

## 12. Evaluation Reports

Each live evaluation generates a timestamped JSON report under:

```text
evaluations/reports/
```

### Report Structure

The generated report includes:

| Field | Description |
|---|---|
| `timestamp` | Evaluation timestamp |
| `evaluation_type` | Live LLM evaluation type |
| `model` | Bedrock model identifier |
| `region` | AWS region |
| `agent_mode` | Stateless agent mode |
| `summary` | Execution success metrics |
| `quality_summary` | Deterministic evaluation metrics |
| `response_summary` | Response disclosure metrics |
| `automated_gate_summary` | Combined quality gate metrics |
| `results` | Individual evaluation case evidence |

Individual case results include the query, expected criteria, execution status, model response, latency, tool calls, deterministic evaluation score, response score, and combined gate result.

### Locate the Latest Report

```bash
LATEST_REPORT=$(ls -t evaluations/reports/live_evaluation_*.json | head -n 1)

echo "$LATEST_REPORT"
```

### Validate JSON

```bash
python -m json.tool "$LATEST_REPORT" > /dev/null
```

### Inspect Evaluation Summaries

```bash
python - "$LATEST_REPORT" <<'PY'
import json
import sys
from pathlib import Path

report = json.loads(
    Path(sys.argv[1]).read_text(encoding="utf-8")
)

for key in (
    "summary",
    "quality_summary",
    "response_summary",
    "automated_gate_summary",
):
    print(f"\n{key.upper()}")
    print(json.dumps(report[key], indent=2))
PY
```

### Generate Audit Checksum

```bash
shasum -a 256 "$LATEST_REPORT"
```

### Verify Report Exclusion from Git

```bash
git check-ignore -v "$LATEST_REPORT"
```

Raw evaluation reports are retained locally to avoid publishing unnecessary model responses and execution evidence.

## 13. Final Week 7 Evaluation Results

Final validation was completed on December 1, 2026.

### Automated Regression Tests

| Test category | Tests passed |
|---|---:|
| Week 6 baseline | 45 |
| Deterministic evaluation | 3 |
| Structured tool tracing | 7 |
| Live evaluation runner | 2 |
| Deterministic scoring | 30 |
| Evaluation integration | 8 |
| Response disclosure | 25 |
| Governance integration | 8 |
| Total | 128 |

Week 7 introduced 83 additional automated tests, representing a 184.4% increase in test count.

This is test-suite growth, not a measurement of source-code coverage.

### Live Evaluation Results

| Case | Deterministic Checks | Disclosure Checks | Combined Gate | Manual Review | Latency |
|---|---:|---:|---|---|---:|
| EVAL-001 | 9/9 | 2/2 | Pass | Pass | 9.530 s |
| EVAL-002 | 8/8 | 2/2 | Pass | Pass | 6.670 s |
| EVAL-003 | 7/7 | 4/4 | Pass | Pass | 3.810 s |
| Total | 24/24 | 8/8 | 3/3 | 3/3 | 20.010 s |

Aggregate results:

- Automated regression tests: 128/128 passed.
- Live evaluation cases: 3/3 passed.
- Individual automated evaluation checks: 32/32 passed.
- Execution success rate: 100%.
- Deterministic evaluation pass rate: 100%.
- Response disclosure pass rate: 100%.
- Combined automated quality gate pass rate: 100%.
- Manual semantic review: 3/3 scenarios passed.
- Average agent execution latency: 6.670 seconds.
- CLI exit code: 0.

These results apply to the evaluated scenarios and do not establish universal agent reliability.

## 14. AI Governance

The governance framework combines preventive, detective, and evaluation enforcement controls.

| Control category | Implementation |
|---|---|
| Preventive | System prompts, evaluation skill, stateful steering, deterministic business logic |
| Detective | Structured tool tracing, deterministic scoring, disclosure checks, manual review |
| Evaluation enforcement | Combined automated quality gate and CLI exit status |
| Auditability | Timestamped JSON reports, source revision, checksums and governance documentation |

### Governance Findings

| Finding | Description |
|---|---|
| GOV-001 | Missing demonstration inventory disclosure |
| GOV-002 | Unsupported reliability and vehicle capability claims |
| GOV-003 | Unsupported vehicle condition inferences |
| GOV-004 | Unsupported recommendation rankings |
| GOV-005 | Financing disclosure consistency |
| GOV-006 | Unsupported vehicle size and classification claims |

Governance remediation included strengthened stateful and stateless prompts, updated vehicle evaluation skills, evidence-based recommendation requirements, and automated disclosure validation.

### Historical Comparison

| Metric | Historical Baseline | Final Evaluation |
|---|---:|---:|
| Execution success rate | 100% | 100% |
| Deterministic tool pass rate | 100% | 100% |
| Response disclosure pass rate | 66.67% | 100% |
| Individual disclosure checks | 7/8 | 8/8 |

Response disclosure case compliance improved by 33.33 percentage points across the three evaluation scenarios.

Detailed governance findings, remediation evidence, audit checksums, manual review results, and residual risks are documented in [governance_review.md](governance_review.md).

## 15. Continuous Integration

GitHub Actions provides automated Python regression testing.

The automated test suite validates deterministic business logic, tool tracing, scoring, disclosure checks, and evaluation integration without requiring live model inference.

Live Amazon Bedrock evaluations are executed manually because they require AWS credentials and may incur inference charges.

AgentCore deployment remains a separate, manually initiated workflow.

At the Week 7 checkpoint, evaluation and governance changes were validated locally. The updated governance controls were deployed during Week 8 to runtime version 3.

## 16. Limitations and Future Enhancements

Current limitations include:

- A small evaluation dataset containing three scenarios.
- Potential false positives and false negatives in heuristic disclosure checks.
- Manual rather than automated semantic grounding validation.
- Incomplete automated validation of final response claims and numerical values.
- Differences between strict evaluation price boundaries and inclusive tool filtering behavior.
- Limited evidence concerning skill activation effectiveness.
- No production runtime response-blocking mechanism.
- Limited repeated-trial performance and reliability measurements.

Potential future enhancements include:

- Expanded evaluation datasets and adversarial scenarios.
- Boundary-value and negative-path evaluations.
- Automated final-response grounding checks.
- Structured recommendation generation.
- Repeated-trial reliability and latency benchmarking.
- Evaluation dataset and inventory snapshot versioning.
- Scheduled live evaluation workflows with cost controls.
- Deployed AgentCore endpoint evaluation.

## 17. Conclusion

The evaluation framework demonstrates a layered approach to AI agent quality assurance and governance.

By combining deterministic validation, structured execution evidence, live LLM evaluation, disclosure checks, automated quality gates, and manual semantic review, the project provides reproducible evidence of agent behavior and measurable improvements within the evaluated sample.

The framework does not claim comprehensive hallucination prevention or regulatory compliance.

---

## Week 8 — Deployed Runtime Evaluation

Date: December 8, 2026

The three existing evaluation scenarios were exercised
against Amazon Bedrock AgentCore runtime version 3.

These evaluations were manually reviewed and are separate
from the automated local Week 7 evaluation baseline.

| Case | Observed result | Assessment |
|---|---|---|
| EVAL-001 | Six qualifying SUVs within buyer constraints | PASS |
| EVAL-002 | Eleven sedans below $25,000 | Narrative accuracy finding |
| EVAL-003 | Monthly payment of $386.12 | PASS |

The financing response included estimate-only, cost
exclusion and financing approval disclaimers.

Inventory responses disclosed the synthetic nature
of the demonstration dataset.

### Observability Evidence

CloudWatch validation confirmed successful search and
financing tool executions, custom lifecycle logging,
execution durations and OpenTelemetry trace collection.

The observed monitoring window contained five sessions,
five traces, approximately 23,600 tokens and a reported
token cost of $0.119.

The financing trace contained nine spans and approximately
3.74 seconds of end-to-end latency.

### Evaluation Boundaries

- Deployed evaluation was manually reviewed.
- Complete record-level grounding was not independently
  verified for EVAL-002.
- Operational success does not guarantee narrative accuracy.
- The small evaluation dataset is not representative of
  comprehensive production behavior.
- Reported token costs do not represent total AWS costs.

See governance_review.md for the documented narrative
accuracy finding.
