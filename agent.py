from strands import Agent
from strands.models import BedrockModel
import logging
from pathlib import Path

from strands import AgentSkills
from hooks import ToolLoggingHook

from tools import (
    search_vehicles,
    calculate_payment,
    compare_vehicles
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# Agent configuration
def create_agent():
    """Create the car-buying agent with tools, hooks, and plugins."""

    model = BedrockModel(
        model_id="us.anthropic.claude-sonnet-4-6",
        region_name="us-west-2",
        temperature=0.2
    )

    skills_path = Path(__file__).resolve().parent / "skills"
    skills_plugin = AgentSkills(
        skills=[str(skills_path)],
        strict=True
    )

    agent = Agent(
        model=model,

        tools=[
            search_vehicles,
            calculate_payment,
            compare_vehicles
        ],

        hooks=[ToolLoggingHook()],
        plugins=[skills_plugin],
        callback_handler=None,
        system_prompt="""
        You are an AI car-buying assistant.

        Use tools for inventory searches, financing calculations,
        and vehicle comparisons.

        Activate the vehicle-evaluation skill when a buyer
        requests a vehicle recommendation or comparison.

        Never invent vehicle inventory, prices, or availability.
        Clearly identify demonstration data and estimates.
        """
      )

    return agent

# Main execution function
def main():

    agent = create_agent()

    print("\nCar-Buying AI Agent — Week 3")
    print("Type 'exit' to quit.\n")

    while True:

        question = input("You: ").strip()

        if question.lower() in {"exit", "quit"}:
            break

        if not question:
            continue

        try:
            response = agent(question)
            print(f"\nAgent: {response}\n")

        except Exception as error:
            print(f"\nAgent error: {error}\n")


if __name__ == "__main__":
    main()
