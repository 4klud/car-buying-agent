|Car-Buying AI Agent - Command Reference|||
|:-------|:---------------------|---|
|`git status`|Check the current branch and working tree||
|`git status --short --untracked-files=all`|Display all modified and untracked files||
|`git branch --show-current`|Display the current||
|`git switch main`|Switch to main branch||
|`git pull --ff-only origin main`|Update local main without creating a merge commit||
|`git switch -c <branch-name>`|Create and switch to a feature branch||
|`git log --oneline -5`|Display the five most recent commits||
|`git diff`|Review unstaged changes||
|`git diff --staged`|Review staged changes||
|`git diff --check`|Check tracked changes for whitespaces errors||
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
|`aws cloudformation describe-stacks --stack-name CDKToolkit --region us-west-2`|Save and publish your work||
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
npx cdk synth

# Compare local infrastructure with deployed stack
npx cdk diff

# Return to repository root
cd ../..
```

`cdk diff` is useful for reviewing IAM policy changes before deployment.

## 6. Unit Testing

```bash
# Execute the full unit test suite
python -m unittest discover -s tests -v

# Run a specific test module
python -m unittest tests.test_tools -v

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

