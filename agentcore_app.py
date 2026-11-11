
from bedrock_agentcore.runtime import BedrockAgentCoreApp

from agent import create_agent

app = BedrockAgentCoreApp()


@app.entrypoint
def invoke(payload):
    """Handle an AgentCore Runtime request."""

    if not isinstance(payload, dict):
        return {"error": "Payload must be a JSON object."}

    prompt = payload.get("prompt")

    if not isinstance(prompt, str) or not prompt.strip():
        return {"error": "A non-empty prompt is required."}

    # Initial runtime smoke test only.
    # Do not use a caller-supplied session ID as a
    # trusted identity in a production deployment.
    agent = create_agent(stateless=True)

    response = agent(prompt)

    return {"result": str(response)}


if __name__ == "__main__":
    app.run()
"""  """