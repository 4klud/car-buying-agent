|Car-Buying AI Agent - Command Reference|||
|:-------|:---------------------|---|
|`git status`|Check the current branch and working tree||
|`git status --short --untracked-files=all`|Display all modified and untracked files||
|`git branch --show-current`|Display the current branch||
|`git switch main`|Switch to main branch||
|`git pull --ff-only origin main`|Update local main without creating a merge commit||
|`git switch -c <branch-name>`|Create and switch to a feature branch||
|`git log --oneline -5`|Display the five most recent commits||
|`git diff`|Review unstaged changes||
|`git diff --staged`|Review staged changes||
|`git diff --check`|Check tracked changes for whitespace errors||
|`git ls-files`|List tracked files||
|`git add <file>`|Stage a specific file||
|`git push -u origin <branch-name>`|Push a new branch and configure upstream tracking||
||||
|`python --version`|Check the active Python version||
|`source .venv/bin/activate`|Activate the root Python virtual environment||
|`deactivate`|Exit the virtual environment||
|`python agent.py`|Run the local Car-Buying AI Agent||
|`python -m unittest discover -p "test_*.py"`|Run the full unit test suite||
|`python -m unittest test_agent_modes.py`|Test stateful and stateless agent behavior||
|`python -m unittest test_agentcore_app.py`|Test the AgentCore application entrypoint||
||||
|`aws --version`|Verify the AWS CLI installation||
|`aws sts get-caller-identity`|Confirm the active AWS account and identity||
|`aws cloudformation list-stacks --region us-west-2`|List CloudFormation stacks||
|`aws cloudformation describe-stacks --stack-name CDKToolkit --region us-west-2`|Inspect the CDK bootstrap stack||
|`aws ecr describe-repositories --region us-west-2`|List ECR repositories||
||||
|`aws bedrock get-inference-profile --inference-profile-identifier us.anthropic.claude-sonnet-4-6 --region us-west-2`|Verify the Bedrock inference profile||
|`python package_agentcore.py`|Package application code and skills||
|`agentcore build`|Build the AgentCore deployment artifacts||
|`agentcore dev`|Start the local AgentCore development workflow||
|`agentcore deploy`|Deploy the application to AWS||
|`cat agentcore/agentcore.json`|Inspect AgentCore configuration||
|`cat app/carbuyingruntime/pyproject.toml`|Inspect runtime dependencies||
||||
|`uv sync --python 3.14 --locked`|Synchronize the Python 3.14 runtime environment||
|`uv add <package> --python 3.14`|Add a runtime dependency and update the lockfile||
|`uv pip list --python .venv/bin/python`|List installed runtime packages||
|`uv pip show aws-opentelemetry-distro --python .venv/bin/python`|Inspect the OpenTelemetry installation||
||||
|`npm install`|Install CDK project dependencies||
|`npm run build`|Compile the TypeScript CDK project||
|`./node_modules/.bin/cdk --version`|Display the CDK CLI version||


# Week 6 — AgentCore Security, Observability & CI/CD Commands

## 1. AWS Account and Identity Verification

```bash
# Confirm active AWS identity
aws sts get-caller-identity

# Show configured AWS region
aws configure get region

# List configured AWS CLI profiles
aws configure list-profiles
```

## 2. AgentCore Runtime Verification

```bash
# Check AgentCore deployment status
agentcore status

# List AgentCore runtimes
aws bedrock-agentcore-control list-agent-runtimes \
  --region us-west-2

# Display AgentCore CLI help
agentcore --help
```

**Important:** `agentcore deploy --target default` modifies the deployment. Do not use it as a status-checking command.

## 3. IAM Security Validation

```bash
# List IAM roles
aws iam list-roles \
  --query 'Roles[].RoleName' \
  --output table

# Inspect a specific IAM role
aws iam get-role \
  --role-name <ROLE_NAME>

# List attached managed policies
aws iam list-attached-role-policies \
  --role-name <ROLE_NAME>

# List inline role policies
aws iam list-role-policies \
  --role-name <ROLE_NAME>

# Inspect an inline IAM policy
aws iam get-role-policy \
  --role-name <ROLE_NAME> \
  --policy-name <POLICY_NAME>
```

Replace the placeholders with the deployed IAM role and policy names.

## 4. CloudWatch Observability

```bash
# Discover CloudWatch log groups
aws logs describe-log-groups \
  --log-group-name-prefix /aws/bedrock-agentcore \
  --region us-west-2

# Follow runtime logs
aws logs tail "<LOG_GROUP_NAME>" \
  --follow \
  --region us-west-2

# Retrieve recent log events
aws logs tail "<LOG_GROUP_NAME>" \
  --since 1h \
  --region us-west-2

# List CloudWatch alarms
aws cloudwatch describe-alarms \
  --region us-west-2
```

The log group name must be obtained from the deployed environment.

## 5. CDK Infrastructure Validation

```bash
# Navigate to CDK project
cd agentcore/cdk

# Validate TypeScript compilation
npx tsc --noEmit

# Synthesize CloudFormation templates
./node_modules/.bin/cdk synth

# Compare local infrastructure with deployed stack
./node_modules/.bin/cdk diff

# Return to repository root
cd ../..
```

`cdk diff` is useful for reviewing IAM policy changes before deployment.

## 6. Unit Testing

```bash
# Execute the full unit test suite
python -m unittest discover -s . -p "test_*.py" -v

# Run a specific test module
python -m unittest evaluations.test_scoring -v

# Check for whitespace errors
git diff --check
```

Week 6 baseline: **45 passing unit tests**.

Adjust the specific test module name to match the repository.

## 7. GitHub Actions

```bash
# List recent workflow runs
gh run list

# View details of a workflow run
gh run view <RUN_ID>

# View failed workflow logs
gh run view <RUN_ID> --log-failed

# Check pull request status
gh pr status

# List pull requests
gh pr list
```

## 8. Git Branch Management

```bash
# Synchronize main
git switch main
git pull --ff-only origin main

# Check working tree
git status --short

# Review changes
git diff

# Check commit history
git log --oneline -10

# Create Week 7 branch
git switch -c feature/week-7-agent-evaluation
```

## 9. Deployment Commands — Use With Caution

The following commands can change AWS resources.

```bash
# Build AgentCore deployment artifacts
agentcore build

# Deploy AgentCore runtime
agentcore deploy --target default
```

Before deploying, confirm the AWS account, region, current Git branch, and CDK changes. Deploy only when intentionally updating the environment.

## 10. Week 6 Completion Reference

- AgentCore Runtime: READY
- IAM security hardening: Completed
- CloudWatch observability: Verified
- Unit tests: 45 passing
- GitHub Actions: Configured
- Week 6 PR: #11 merged into main

# Week 7 — Agent Evaluation, Reliability and AI Governance Commands

## 1. Development Environment Verification

Run commands from the repository root.

```bash
# Activate the project environment
source .venv/bin/activate

# Confirm the Python version
python --version

# Confirm the active Python interpreter
which python

# Confirm the current branch
git branch --show-current

# Inspect repository status
git status --short
```

## 2. Evaluation Dataset Validation

```bash
# Validate evaluation dataset JSON syntax
python -m json.tool evaluations/evaluation_cases.json > /dev/null

# Display evaluation scenarios
cat evaluations/evaluation_cases.json

# Inspect evaluation directory
ls -lh evaluations/
```

The evaluation dataset contains three scenarios:

- EVAL-001: Buyer constraints.
- EVAL-002: Inventory grounding.
- EVAL-003: Financing accuracy.

## 3. Python Syntax Validation

```bash
# Compile the evaluation package
python -m compileall -q evaluations/

# Compile individual evaluation modules
python -m py_compile evaluations/run_live_evaluation.py
python -m py_compile evaluations/evaluation_hooks.py
python -m py_compile evaluations/scoring.py
python -m py_compile evaluations/response_checks.py

# Validate the agent configuration
python -m py_compile agent.py
```

## 4. Automated Regression Testing

```bash
# Execute the complete regression suite
python -m unittest discover -s . -p "test_*.py" -v

# Execute all evaluation package tests
python -m unittest discover -s evaluations -v

# Validate stateful and stateless agent modes
python -m unittest test_agent_modes -v

# Validate AgentCore application entrypoint
python -m unittest test_agentcore_app -v
```

### Individual Evaluation Test Modules

```bash
# Deterministic evaluation scenarios
python -m unittest evaluations.test_agent_evaluation -v

# Structured tool execution tracing
python -m unittest evaluations.test_evaluation_hooks -v

# Live evaluation runner
python -m unittest evaluations.test_live_evaluation -v

# Deterministic scoring engine
python -m unittest evaluations.test_scoring -v

# Evaluation integration
python -m unittest evaluations.test_evaluation_integration -v

# Response disclosure checks
python -m unittest evaluations.test_response_checks -v

# Governance integration
python -m unittest evaluations.test_governance_integration -v
```

These automated tests use deterministic logic and mocked external dependencies where applicable. They do not require live Bedrock inference.

## 5. AWS Authentication and Model Verification

```bash
# Confirm AWS identity
AWS_PAGER="" aws sts get-caller-identity

# Inspect configured AWS region
aws configure get region

# Verify the configured Bedrock inference profile
aws bedrock get-inference-profile \
  --inference-profile-identifier us.anthropic.claude-sonnet-4-6 \
  --region us-west-2
```

The agent explicitly configures the model in `us-west-2`.

## 6. Live LLM Evaluation

**Important:** These commands invoke Amazon Bedrock and may incur inference charges.

```bash
# Display evaluation CLI options
python -m evaluations.run_live_evaluation --help

# Execute all evaluation cases
python -m evaluations.run_live_evaluation
```

### Execute Individual Evaluation Cases

```bash
# Buyer constraints
python -m evaluations.run_live_evaluation --case EVAL-001

# Inventory grounding
python -m evaluations.run_live_evaluation --case EVAL-002

# Financing accuracy
python -m evaluations.run_live_evaluation --case EVAL-003
```

### Inspect Evaluation Exit Status

Immediately after executing a live evaluation:

```bash
echo $?
```

Exit code meanings:

| Exit code | Meaning |
|---|---|
| 0 | All selected cases passed the combined automated quality gate |
| 1 | At least one selected case failed the combined automated quality gate |

Other exit codes may indicate command-line usage errors or unexpected execution failures.

Manual semantic review is performed separately from the automated quality gate.

## 7. Evaluation Report Inspection

```bash
# List locally retained evaluation reports
ls -lh evaluations/reports/

# Locate the latest report
LATEST_REPORT=$(ls -t evaluations/reports/live_evaluation_*.json | head -n 1)

# Display the selected report path
echo "$LATEST_REPORT"

# Validate report JSON syntax
python -m json.tool "$LATEST_REPORT" > /dev/null

# Display formatted report contents
python -m json.tool "$LATEST_REPORT"
```

### Display Aggregate Evaluation Metrics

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

This command requires a report generated by the completed evaluation framework.

### Display Individual Case Results

```bash
python - "$LATEST_REPORT" <<'PY'
import json
import sys
from pathlib import Path

report = json.loads(
    Path(sys.argv[1]).read_text(encoding="utf-8")
)

for result in report["results"]:
    print("\nCASE:", result["id"])
    print("Execution:", result["execution_status"])
    print("Deterministic:", result["evaluation_score"])
    print("Disclosure:", result["response_score"])
    print("Combined gate:", result["automated_gate_passed"])
    print("Latency:", result["latency_seconds"])
PY
```

## 8. Offline Evaluation of Historical Evidence

Existing evaluation reports can be rescored without invoking Amazon Bedrock.

Select a report containing structured tool traces:

```bash
REPORT="evaluations/reports/live_evaluation_20261201T221558001295Z.json"
```

```bash
python - "$REPORT" <<'PY'
import json
import sys
from pathlib import Path

from evaluations.scoring import (
    score_case,
    summarize_scores,
)

from evaluations.response_checks import (
    check_response,
    summarize_response_checks,
)

report = json.loads(
    Path(sys.argv[1]).read_text(encoding="utf-8")
)

tool_scores = [
    score_case(result)
    for result in report["results"]
]

response_scores = [
    check_response(result)
    for result in report["results"]
]

print("DETERMINISTIC SUMMARY")
print(json.dumps(summarize_scores(tool_scores), indent=2))

print("\nRESPONSE DISCLOSURE SUMMARY")
print(json.dumps(
    summarize_response_checks(response_scores),
    indent=2,
))
PY
```

Offline rescoring uses the currently checked-out scoring logic and inventory. Historical results may differ if the scoring implementation or inventory has changed.

## 9. Governance and Audit Evidence

```bash
# Inspect governance findings
grep -n '^#' evaluations/governance_review.md

# Inspect final governance validation
sed -n '/^## 13\./,$p' evaluations/governance_review.md

# Inspect final audit evidence
sed -n '/^### 13.8/,/^### 13.9/p' \
  evaluations/governance_review.md

# Generate a report checksum
shasum -a 256 "$LATEST_REPORT"

# Confirm report exclusion from Git
git check-ignore -v "$LATEST_REPORT"

# Display current source revision
git rev-parse HEAD
```

The current Git revision should not be confused with the historical revision used to generate an existing report.

### Verify Final Audit Evidence

```bash
python - <<'PY'
import hashlib
from pathlib import Path

report = Path(
    "evaluations/reports/"
    "live_evaluation_20261201T221558001295Z.json"
)

document = Path(
    "evaluations/governance_review.md"
).read_text(encoding="utf-8")

checksum = hashlib.sha256(
    report.read_bytes()
).hexdigest()

assert checksum in document, (
    "Report checksum missing from documentation."
)

print("SHA-256:", checksum)
print("Audit evidence verification: PASS")
PY
```

This verification requires the original locally retained report.

## 10. Git Review and Commit Commands

```bash
# Review modified and untracked files
git status --short

# Review unstaged changes
git diff

# Check unstaged whitespace errors
git diff --check

# Display change summary
git diff --stat

# Review recent commits
git log --oneline -10

# Review changes introduced by Week 7
git diff --stat main...HEAD

# List files changed by Week 7
git diff --name-status main...HEAD
```

### Stage and Review Changes

```bash
# Stage selected documentation
git add README.md COMMANDS.md

# Validate staged changes
git diff --cached --check

# Review staged change summary
git diff --cached --stat
```

## 11. GitHub Pull Request and CI Validation

Execute these commands when the feature branch is ready for publication.

```bash
# Push the Week 7 feature branch
git push -u origin feature/week-7-agent-evaluation

# Create a pull request
gh pr create \
  --base main \
  --head feature/week-7-agent-evaluation

# Inspect pull request status
gh pr status

# Monitor pull request checks
gh pr checks --watch

# Inspect recent workflow runs
gh run list --limit 10
```

The GitHub CLI must be installed and authenticated.

If a workflow fails:

```bash
gh run view <RUN_ID> --log-failed
```

Replace the placeholder with the actual workflow run identifier.

Review all changes and successful CI checks before merging.

## 12. Week 7 Completion Reference

Final local evaluation completed on December 1, 2026.

| Metric | Result |
|---|---:|
| Automated regression tests | 128/128 |
| New Week 7 tests | 83 |
| Live evaluation scenarios | 3/3 |
| Deterministic evaluation checks | 24/24 |
| Response disclosure checks | 8/8 |
| Total automated evaluation checks | 32/32 |
| Combined automated gate pass rate | 100% |
| Manual semantic review | 3/3 |
| Average execution latency | 6.670 seconds |
| CLI exit code | 0 |

Evaluated source revision:

`b7f36059720f3325fbe973cfa427a411bc99ffa4`

Final evaluation report:

`evaluations/reports/live_evaluation_20261201T221558001295Z.json`

The results apply to the evaluated sample.

Detailed documentation:

- [Evaluation Framework](evaluations/README.md)
- [AI Governance Review](evaluations/governance_review.md)

## 13. Operational Boundaries

- Automated regression testing does not require live model inference.
- Live evaluations require AWS credentials and may incur Bedrock charges.
- Raw evaluation reports remain local and are excluded from Git.
- Manual semantic review is separate from automated quality gates.
- GitHub Actions provides CI testing, not automatic AWS deployment.
- Week 7 governance changes have not been deployed to the existing AgentCore runtime.
- AgentCore deployment requires a separate, intentional deployment operation.

---

## Technical Maintenance — GitHub Actions and CDK Modernization

### Objectives

- Migrate GitHub Actions to Node.js 24 compatible versions.
- Replace deprecated TypeScript module resolution.
- Preserve existing CDK infrastructure definitions.
- Validate application compatibility through regression testing.
- Avoid unnecessary dependency upgrades and AWS deployments.

### Create Maintenance Branch

```bash
git switch main
git pull --ff-only origin main
git switch -c maintenance/modernize-ci-and-cdk
```

### Inspect Environment and Dependencies

```bash
node --version
npm --version

cat .github/workflows/ci.yml
cat agentcore/cdk/package.json
cat agentcore/cdk/tsconfig.json

(
  cd agentcore/cdk &&
  npm ls --depth=0
)
```

### GitHub Actions Modernization

Updated `.github/workflows/ci.yml`:

| Action | Previous | Updated |
|---|---|---|
| Checkout | actions/checkout@v4 | actions/checkout@v5 |
| Python setup | actions/setup-python@v5 | actions/setup-python@v6 |

Both updated actions support Node.js 24.

Python 3.13 and the existing CI test configuration were retained.

```bash
grep -n 'uses:' .github/workflows/ci.yml
git diff -- .github/workflows/ci.yml
git diff --check
```

Commit: `65009c5`

### TypeScript Configuration Modernization

Updated `agentcore/cdk/tsconfig.json`:

Previous configuration:

```json
"module": "CommonJS",
"moduleResolution": "Node"
```

Updated configuration:

```json
"module": "Node16",
"moduleResolution": "Node16"
```

Node16 specifies TypeScript module resolution behavior.
It does not downgrade the installed Node.js runtime.

### Validate TypeScript Configuration

```bash
python -m json.tool \
  agentcore/cdk/tsconfig.json > /dev/null

./agentcore/cdk/node_modules/.bin/tsc \
  --project agentcore/cdk/tsconfig.json \
  --noEmit

echo $?
```

Expected compiler exit code: 0.

### Build CDK Application

```bash
(
  cd agentcore/cdk &&
  npm run build
)
```

### Capture Baseline CDK Synthesis

Run before modifying the TypeScript configuration.

```bash
MAINT_DIR=$(mktemp -d /tmp/carbuying-cdk-maintenance.XXXXXX)

(
  cd agentcore/cdk &&
  ./node_modules/.bin/cdk synth \
    AgentCore-carbuyingagent-default \
    --output "$MAINT_DIR/baseline" \
    --quiet
)
```

### Capture Updated CDK Synthesis

Run after modifying and rebuilding the TypeScript configuration.

```bash
(
  cd agentcore/cdk &&
  npm run build &&
  ./node_modules/.bin/cdk synth \
    AgentCore-carbuyingagent-default \
    --output "$MAINT_DIR/updated" \
    --quiet
)
```

### Compare CloudFormation Templates

```bash
shasum -a 256 \
  "$MAINT_DIR/baseline/AgentCore-carbuyingagent-default.template.json" \
  "$MAINT_DIR/updated/AgentCore-carbuyingagent-default.template.json"

diff -u \
  "$MAINT_DIR/baseline/AgentCore-carbuyingagent-default.template.json" \
  "$MAINT_DIR/updated/AgentCore-carbuyingagent-default.template.json"

echo $?
```

Expected comparison exit code: 0.

### Infrastructure Validation Results

| Metric | Result |
|---|---|
| Baseline resources | 4 |
| Updated resources | 4 |
| Added resources | 0 |
| Removed resources | 0 |
| Modified resources | 0 |
| Direct template comparison | PASS |
| Structured JSON comparison | PASS |
| SHA-256 comparison | Identical |

Both templates produced the following SHA-256 checksum:

`848a3ea57b9fe2548b2230784bbc1c5417c541dfb0914dd378c06812b3e9e436`

Validated resources:

- AWS::BedrockAgentCore::Runtime
- AWS::IAM::Role
- AWS::IAM::Policy
- AWS::CDK::Metadata

No synthesized infrastructure changes were detected.

This comparison does not validate deployed-stack drift.

TypeScript modernization commit: `b4d8e03`

### Python Regression Validation

```bash
python -m compileall -q \
  agent.py agentcore_app.py \
  tools.py package_agentcore.py \
  evaluations/

python -m unittest discover -s . -p "test_*.py" -v
```

Results:

- Python syntax validation: PASS
- Automated regression tests: 128/128
- Test execution duration: 0.117 seconds
- TypeScript compilation: PASS
- CDK build: PASS
- CDK synthesis: PASS

### Repository Validation

```bash
git status --short
git diff --check
git --no-pager log -3 --oneline
git rev-list --left-right --count origin/main...HEAD
```

### Maintenance Scope

No npm dependency upgrades were performed.

No AWS deployment was performed.

The existing AgentCore runtime was not modified.

Remote GitHub Actions validation is performed through
the maintenance pull request.

