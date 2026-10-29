from strands import Agent
from strands.models import BedrockModel

model = BedrockModel(
    model_id="us.anthropic.claude-sonnet-4-6",
    region_name="us-west-2",
    temperature=0.2,
)

agent = Agent(
    model=model,
    system_prompt="""
    You are an AI car-buying assistant.

    Your responsibilities:
    - Understand buyer requirements.
    - Ask clarifying questions when necessary.
    - Help buyers evaluate vehicles.
    - Explain pricing and financing concepts.
    - Make objective recommendations.

    Never invent vehicle listings, prices, or
    availability. Clearly identify estimates.
    """
)

print("Car-Buying Agent")
print("Type 'exit' to quit.")

while True:
    user_input = input("\nYou: ")

    if user_input.lower() == "exit":
        break

    response = agent(user_input)
    print(f"\nAgent: {response}")