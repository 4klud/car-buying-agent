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
