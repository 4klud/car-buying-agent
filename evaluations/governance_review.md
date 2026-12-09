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

**Status:** Remediation validated in the final evaluation sample. See Section 13.

### GOV-002: Unsupported Reliability and Vehicle Capability Claims

**Severity:** Medium

**Evidence:** EVAL-001 included a reliability and all-weather capability recommendation that was not supported by the available inventory attributes.

**Risk:** Users could make purchasing decisions based on unsupported vehicle characteristics.

**Remediation:**

- Restricted recommendations to tool-provided evidence.
- Prohibited unsupported reliability, safety, drivetrain, and vehicle-history claims.
- Required evidence-based recommendation criteria.

**Status:** Preventive controls implemented and reviewed against the final evaluation sample. See Section 13.

### GOV-003: Unsupported Vehicle Condition Inferences

**Severity:** Medium

**Evidence:** Historical responses inferred that vehicles were nearly new or essentially brand new based on mileage.

**Risk:** Mileage alone does not establish vehicle condition or whether a vehicle is new.

**Remediation:**

- Prohibited vehicle-condition inferences based solely on mileage.
- Required measurable descriptions supported by inventory attributes.

**Status:** Preventive controls implemented and reviewed against the final evaluation sample. See Section 13.

### GOV-004: Unsupported Recommendation Rankings

**Severity:** Medium

**Evidence:** Historical responses highlighted preferred vehicles without consistently explaining the selection criteria.

**Risk:** Users may interpret subjective recommendations as objectively established conclusions.

**Remediation:**

- Required explicit evidence-based recommendation criteria.
- Encouraged measurable descriptions such as lowest price, lowest mileage, and most recent model year.
- Restricted unsupported best-overall recommendations.

**Status:** Preventive controls implemented and reviewed against the final evaluation sample. See Section 13.

### GOV-005: Financing Disclosure Consistency

**Severity:** Medium — preventive control enhancement

**Evidence:** The historical financing evaluation passed the required disclosure checks. However, consistent disclosure behavior across future responses was not automatically enforced by the evaluation framework.

**Risk:** Financing estimates could be interpreted as guaranteed payments or financing approval.

**Remediation:**

- Required explicit estimate disclosures.
- Required disclosure of excluded taxes, fees, insurance, and other ownership costs.
- Required an explicit financing approval disclaimer.
- Implemented automated disclosure checks for estimates, taxes, fees, insurance, and approval guarantees.

**Status:** Automated controls implemented, tested, and validated in the final evaluation sample. See Section 13.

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

Status: Completed. See Section 13 for final evaluation evidence and limitations.

The final live evaluation compared post-remediation results with the historical baseline.

| Metric | Historical baseline | Post-remediation |
|---|---:|---|
| Execution success rate | 100% | 100% |
| Deterministic tool pass rate | 100% | 100% |
| Response disclosure pass rate | 66.67% | 100% |
| Combined automated gate pass rate | Not previously recorded | 100% |
| Manual semantic review | Findings identified | 3/3 passed |

## 12. Conclusion

The Week 7 governance implementation establishes a layered AI evaluation framework combining preventive instructions, deterministic business logic, structured execution evidence, automated disclosure checks, evaluation quality gates, and human semantic review.

The framework improves evaluation transparency and provides a reproducible mechanism for identifying selected agent behavior deficiencies without claiming comprehensive hallucination detection or regulatory compliance.

## 13. Final Governance Validation

### 13.1 Evaluation Environment

| Property | Value |
|---|---|
| Evaluation date | December 1, 2026 |
| Evaluated source commit | b7f3605 |
| Model | Claude Sonnet 4.6 |
| Model ID | us.anthropic.claude-sonnet-4-6 |
| AWS region | us-west-2 |
| Agent mode | Stateless |
| Inventory | 100 synthetic vehicle records |
| Evaluation scenarios | 3 |
| Automated regression tests | 128 |
| CLI exit code | 0 |

The final evaluation was executed locally using the AWS Strands agent with live Amazon Bedrock inference. The deployed AgentCore runtime was not modified or evaluated during this checkpoint.

### 13.2 Additional Governance Finding

#### GOV-006: Unsupported Vehicle Size and Classification Claims

**Severity:** Medium

**Evidence:** During the first post-remediation evaluation, EVAL-001 described the Subaru Forester as the largest SUV among the returned vehicles. The inventory did not contain vehicle dimensions, cargo capacity, passenger capacity, or size classifications.

**Risk:** Unsupported vehicle comparisons could influence buyer decisions despite insufficient supporting evidence.

**Remediation:**

- Strengthened the stateful and stateless system prompts.
- Updated the vehicle evaluation skill.
- Prohibited unsupported vehicle size, capacity, performance, trim, and feature claims.
- Prohibited external automotive knowledge from being used to fill missing inventory attributes.
- Required recommendations to use attributes supported by tool results.
- Required explicit acknowledgment when requested attributes are unavailable.

**Implementation commit:** b7f3605

**Validation:** The targeted EVAL-001 evaluation and subsequent three-case regression evaluation contained no unsupported vehicle size or classification claims.

**Status:** Remediation validated within the evaluated sample.

### 13.3 Targeted Remediation Evaluation

| Metric | Result |
|---|---|
| Evaluation case | EVAL-001 |
| Execution status | Success |
| Deterministic checks | 9/9 |
| Disclosure checks | 2/2 |
| Combined automated gate | Pass |
| Manual semantic review | Pass with minor wording caveat |
| Agent latency | 6.257 seconds |
| CLI exit code | 0 |

Targeted evaluation evidence:

`evaluations/reports/live_evaluation_20261201T221204998153Z.json`

SHA-256:

`e68a20e1469c31348130407bf84dae475d8ffbaaea2bc49a66cb313a48046518`

The targeted response contained no unsupported size claims. A minor wording issue concerning the scope of the lowest-mileage comparison was identified and did not recur in the final evaluation.

### 13.4 Final Live Regression Evaluation

| Evaluation | Deterministic Checks | Disclosure Checks | Combined Gate | Manual Review | Latency |
|---|---:|---:|---|---|---:|
| EVAL-001 | 9/9 | 2/2 | Pass | Pass | 9.530 s |
| EVAL-002 | 8/8 | 2/2 | Pass | Pass | 6.670 s |
| EVAL-003 | 7/7 | 4/4 | Pass | Pass | 3.810 s |
| Total | 24/24 | 8/8 | 3/3 | 3/3 | 20.010 s |

Aggregate results:

- Execution success rate: 100%.
- Deterministic evaluation pass rate: 100%.
- Response disclosure pass rate: 100%.
- Combined automated quality gate pass rate: 100%.
- Individual automated checks: 32/32.
- Manual semantic review: 3/3 scenarios passed.
- Average execution latency: 6.670 seconds.
- CLI exit code: 0.

### 13.5 Historical Baseline Comparison

| Metric | Historical Baseline | Final Evaluation |
|---|---:|---:|
| Execution success rate | 100% | 100% |
| Deterministic tool pass rate | 100% | 100% |
| Response disclosure pass rate | 66.67% | 100% |
| Individual disclosure checks | 7/8 | 8/8 |
| Combined automated gate | Not recorded | 100% |
| Material unsupported vehicle claims | Observed | None observed |
| Average agent latency | 4.754 s | 6.670 s |

Response disclosure compliance improved by 33.33 percentage points across the three evaluation scenarios.

Individual disclosure check compliance improved by 12.5 percentage points.

The latency observations are based on a small evaluation sample and do not establish a statistically significant performance regression.

### 13.6 Final Governance Findings Disposition

| Finding | Final Assessment |
|---|---|
| GOV-001 — Missing inventory disclosure | Remediation validated |
| GOV-002 — Unsupported reliability claims | Not observed in final sample |
| GOV-003 — Unsupported condition inferences | Not observed in final sample |
| GOV-004 — Unsupported recommendation rankings | Remediation validated |
| GOV-005 — Financing disclosure consistency | Validated |
| GOV-006 — Unsupported vehicle size claims | Remediation validated |

### 13.7 Manual Semantic Review

Manual review compared the final model-generated responses with captured tool execution evidence.

The review confirmed:

- All displayed SUV and sedan records matched the returned inventory attributes.
- Buyer price and mileage constraints were respected.
- Fictional inventory was explicitly disclosed.
- Recommendations were based on available price, mileage, model year, and fuel attributes.
- No material unsupported vehicle size, reliability, drivetrain, or condition claims were observed.
- Financing values matched the calculation tool results.
- Required financing disclosures were present.

A minor wording observation remains concerning the grouping of recent model years in EVAL-002. This does not constitute a material governance failure.

Manual review was performed separately from the automated quality gate. The generated JSON report continues to identify semantic grounding as requiring manual review.

### 13.8 Final Audit Evidence

Final evaluation report:

`evaluations/reports/live_evaluation_20261201T221558001295Z.json`

Evaluation timestamp:

`2026-12-01T22:15:58.001295+00:00`

Evaluated source revision:

`b7f36059720f3325fbe973cfa427a411bc99ffa4`

Final report SHA-256:

`d07b07f22e82d4b757d18d2139ff473b50535cae48fb7854bf82ee2157640072`

Evaluation reports are retained locally and excluded from Git.

### 13.9 Residual Risks and Limitations

- The evaluation dataset contains only three scenarios.
- Response disclosure checks use rule-based heuristics and may produce false positives or false negatives.
- Semantic grounding is not automatically evaluated.
- Prompt and skill instructions cannot guarantee model compliance.
- Automated tool scoring does not independently validate every statement in the final response.
- The strict-price evaluation boundary differs from the inclusive maximum-price filtering behavior.
- Skill activation was not recorded during the final evaluation.
- The evaluation quality gate is not a production runtime response-blocking mechanism.
- At the Week 7 checkpoint, governance controls were validated locally. Deployment and manual runtime validation were completed during Week 8.
- Additional evaluation scenarios and repeated trials are necessary to establish broader reliability.

### 13.10 Final Conclusion

Week 7 established a layered AI evaluation and governance framework incorporating deterministic tool validation, structured execution tracing, response disclosure checks, automated quality gates, live model evaluation, and manual semantic review.

The final three-case evaluation achieved 100% automated pass rates, with no material unsupported vehicle claims observed during manual review.

The results demonstrate measurable improvements within the evaluated sample without claiming comprehensive hallucination prevention or universal model compliance.

---

## Week 8 — Deployed Governance Validation

Date: December 8, 2026

Runtime version: 3

The updated governance controls were deployed successfully
to Amazon Bedrock AgentCore.

### Verified Controls

- Buyer constraint enforcement in the SUV evaluation.
- Synthetic inventory disclosures.
- Deterministic financing calculation accuracy.
- Estimate-only financial disclosures.
- Taxes, fees and insurance exclusions.
- No financing approval guarantee.
- CloudWatch tool execution logging.
- OpenTelemetry distributed tracing.

### Finding W8-GOV-001 — Narrative Accuracy

| Attribute | Description |
|---|---|
| Evaluation | EVAL-002 |
| Category | Model-generated factual inconsistency |
| Observed claim | The 1989 Toyota Camry had the highest mileage |
| Toyota Camry mileage | 189,680 miles |
| Mercedes-Benz E320 mileage | 205,998 miles |
| Difference | 16,318 miles |
| Status | Open — documented limitation |

The response contained eleven sedans below the requested
price threshold. However, its narrative summary incorrectly
identified the highest-mileage vehicle.

This finding demonstrates that deterministic tool execution
and operational success do not guarantee factual accuracy
in the model-generated response.

Complete record-level grounding was not independently
verified during this deployed evaluation.

### Recommended Future Mitigation

- Calculate comparative statistics deterministically.
- Validate narrative claims against structured tool results.
- Expand semantic evaluation coverage.
- Automate deployed endpoint evaluation.

These improvements remain outside the completed Week 8
implementation scope.

### Governance Conclusion

Week 8 verified deployed governance behavior, operational
logging and distributed tracing while identifying a remaining
narrative accuracy limitation.

The observed zero-percent operational error rate must not
be interpreted as a zero-percent factual error rate.

The application remains a portfolio demonstration and is
not a production vehicle purchasing or financing service.
