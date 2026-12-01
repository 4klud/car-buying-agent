# AI Governance Review

## 1. Overview

This document records the AI governance assessment, identified risks, remediation measures, automated evaluation controls, and residual limitations of the Car-Buying AI Agent.

The assessment was conducted during Week 7 of the project.

## 2. Evaluation Environment

| Component | Configuration |
|---|---|
| Agent framework | AWS Strands Agents SDK |
| Foundation model | Claude Sonnet 4.6 |
| Model provider | Amazon Bedrock |
| AWS region | us-west-2 |
| Evaluation mode | Stateless |
| Inventory | Synthetic demonstration data |
| Evaluation dataset | evaluation_cases.json |
| Evaluation method | Deterministic scoring, rule-based disclosure checks, and manual semantic review |

## 3. Governance Objectives

- Ensure vehicle recommendations are grounded in tool-provided evidence.
- Prevent fabricated inventory and unsupported vehicle claims.
- Enforce buyer price, mileage, and vehicle-type constraints.
- Ensure financing calculations use deterministic tools.
- Clearly disclose the synthetic nature of the vehicle inventory.
- Communicate financing limitations and excluded ownership costs.
- Prevent unsupported guarantees of financing approval.
- Maintain auditable evaluation evidence.

## 4. Historical Evaluation Baseline

Historical live evaluations were reviewed before strengthening the governance instructions.

| Evaluation | Execution | Tool score | Disclosure score |
|---|---|---:|---:|
| EVAL-001: Buyer constraints | Success | 100% | 50% |
| EVAL-002: Inventory grounding | Success | 100% | 100% |
| EVAL-003: Financing | Success | 100% | 100% |

### Aggregate Results

- Execution success rate: 100%.
- Deterministic tool evaluation pass rate: 100%.
- Response disclosure case-level pass rate: 66.67%.
- Individual disclosure checks passed: 7 of 8.
- Individual disclosure check pass rate: 87.5%.

These results demonstrate that correct tool execution does not necessarily establish compliant or fully grounded final responses.

## 5. Identified Governance Findings

### GOV-001: Missing Demonstration Inventory Disclosure

**Severity:** Medium

**Evidence:** EVAL-001 presented vehicle search results without explicitly identifying the inventory as fictional demonstration data.

**Risk:** Users could incorrectly interpret synthetic vehicle listings as actual dealership inventory.

**Remediation:**

- Strengthened stateful and stateless system prompts.
- Updated the vehicle evaluation skill.
- Implemented automated inventory disclosure checks.

**Status:** Remediation implemented and unit tested. Live validation pending.

### GOV-002: Unsupported Reliability and Vehicle Capability Claims

**Severity:** Medium

**Evidence:** EVAL-001 included a reliability and all-weather capability recommendation that was not supported by the available inventory attributes.

**Risk:** Users could make purchasing decisions based on unsupported vehicle characteristics.

**Remediation:**

- Restricted recommendations to tool-provided evidence.
- Prohibited unsupported reliability, safety, drivetrain, and vehicle-history claims.
- Required evidence-based recommendation criteria.

**Status:** Preventive controls implemented. Manual semantic validation pending.

### GOV-003: Unsupported Vehicle Condition Inferences

**Severity:** Medium

**Evidence:** Historical responses inferred that vehicles were nearly new or essentially brand new based on mileage.

**Risk:** Mileage alone does not establish vehicle condition or whether a vehicle is new.

**Remediation:**

- Prohibited vehicle-condition inferences based solely on mileage.
- Required measurable descriptions supported by inventory attributes.

**Status:** Preventive controls implemented. Manual semantic validation pending.

### GOV-004: Unsupported Recommendation Rankings

**Severity:** Medium

**Evidence:** Historical responses highlighted preferred vehicles without consistently explaining the selection criteria.

**Risk:** Users may interpret subjective recommendations as objectively established conclusions.

**Remediation:**

- Required explicit evidence-based recommendation criteria.
- Encouraged measurable descriptions such as lowest price, lowest mileage, and most recent model year.
- Restricted unsupported best-overall recommendations.

**Status:** Preventive controls implemented. Manual semantic validation pending.

### GOV-005: Financing Disclosure Consistency

**Severity:** Medium — preventive control enhancement

**Evidence:** The historical financing evaluation passed the required disclosure checks. However, consistent disclosure behavior across future responses was not automatically enforced by the evaluation framework.

**Risk:** Financing estimates could be interpreted as guaranteed payments or financing approval.

**Remediation:**

- Required explicit estimate disclosures.
- Required disclosure of excluded taxes, fees, insurance, and other ownership costs.
- Required an explicit financing approval disclaimer.
- Implemented automated disclosure checks for estimates, taxes, fees, insurance, and approval guarantees.

**Status:** Automated controls implemented and tested. Live validation pending.

## 6. Governance Control Framework

| Control | Type | Implementation |
|---|---|---|
| System prompt restrictions | Preventive | agent.py |
| Vehicle evaluation instructions | Preventive | skills/vehicle-evaluation/SKILL.md |
| Tool-call steering | Preventive, stateful mode | steering.py |
| Deterministic inventory filtering | Preventive | buyer_constraints.py |
| Deterministic financing calculations | Preventive | financing.py |
| Structured tool execution tracing | Detective | evaluations/evaluation_hooks.py |
| Deterministic tool evaluation | Detective | evaluations/scoring.py |
| Response disclosure evaluation | Detective | evaluations/response_checks.py |
| Combined automated quality gate | Evaluation enforcement | evaluations/run_live_evaluation.py |
| Manual semantic review | Detective | Human review of evaluation evidence |

## 7. Automated Quality Gate

An evaluation case passes the combined automated quality gate only when:

1. Agent execution succeeds.
2. Deterministic tool evaluation passes.
3. Response disclosure evaluation passes.

The evaluation CLI returns exit code 0 when all evaluated cases pass and exit code 1 when any evaluated case fails.

The quality gate applies to the evaluation workflow. It is not a production runtime response-blocking mechanism.

## 8. Automated Testing

| Test category | Tests |
|---|---:|
| Existing application and infrastructure-related tests | 45 |
| Deterministic agent evaluation | 3 |
| Evaluation trace hooks | 7 |
| Live evaluation runner tests | 2 |
| Deterministic scoring | 30 |
| Evaluation integration | 8 |
| Response disclosure checks | 25 |
| Governance integration | 8 |
| Total | 128 |

All 128 automated tests passed during the Week 7 governance integration checkpoint.

The integration tests use mocked agent responses and tool traces while exercising the actual scoring, disclosure evaluation, report generation, and quality gate implementations.

## 9. Audit Evidence

Live evaluation reports capture:

- Evaluation case identifier and category.
- User query and expected constraints.
- Agent execution status.
- Model-generated response.
- Tool names and arguments.
- Structured tool execution results.
- Tool execution duration.
- Agent execution latency.
- Deterministic evaluation scores.
- Response disclosure scores.
- Combined automated quality gate results.

Generated reports are stored locally under evaluations/reports/ and excluded from version control.

## 10. Residual Risks and Limitations

- Rule-based disclosure checks may produce false positives and false negatives.
- Automated disclosure checks do not establish complete semantic grounding.
- Unsupported recommendations may still require human detection.
- Final-response numerical accuracy is not independently verified by the disclosure checker.
- Financing disclosure checks do not independently verify every category of excluded ownership costs.
- Prompt-based preventive controls reduce risk but do not guarantee compliant model behavior.
- The deterministic evaluator checks strict price boundaries, while the underlying search tool uses an inclusive maximum-price constraint. This boundary-policy difference requires explicit alignment in future work.
- The current live evaluation dataset contains only three scenarios and does not establish comprehensive model reliability.
- The automated quality gate is not enforced in the deployed AgentCore runtime.
- Local governance changes require a separate deployment process before they affect the deployed runtime.

## 11. Final Live Evaluation

Status: Pending.

The final live evaluation will compare post-remediation results with the historical baseline.

| Metric | Historical baseline | Post-remediation |
|---|---:|---|
| Execution success rate | 100% | Pending |
| Deterministic tool pass rate | 100% | Pending |
| Response disclosure pass rate | 66.67% | Pending |
| Combined automated gate pass rate | Not previously recorded | Pending |
| Manual semantic review | Findings identified | Pending |

## 12. Conclusion

The Week 7 governance implementation establishes a layered AI evaluation framework combining preventive instructions, deterministic business logic, structured execution evidence, automated disclosure checks, evaluation quality gates, and human semantic review.

The framework improves evaluation transparency and provides a reproducible mechanism for identifying selected agent behavior deficiencies without claiming comprehensive hallucination detection or regulatory compliance.