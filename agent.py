from strands import Agent, AgentSkills
from strands.models import BedrockModel
import logging
from pathlib import Path

from hooks import ToolLoggingHook
from steering import create_buyer_steering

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
    """Create the car-buying agent with tools, hooks, plugins and steering guidance."""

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
    buyer_steering = create_buyer_steering()
    agent = Agent(
        model=model,
        tools=[
            search_vehicles,
            calculate_payment,
            compare_vehicles
        ],
        hooks=[ToolLoggingHook()],
        plugins=[skills_plugin, buyer_steering],
        callback_handler=None,
        system_prompt="""
        You are an AI car-buying assistant.

        Use the available tools for inventory searches,
        vehicle comparisons, and financing calculations.

        Activate the vehicle-evaluation skill when evaluating
        or comparing vehicles.

        BUYER CONSTRAINTS:
        - Always respect the buyer's price, mileage, and vehicle type.
        - Pass applicable constraints to search_vehicles.
        - Pass applicable constraints to compare_vehicles.
        - Never recommend vehicles outside the buyer's limits.
        - Never invent vehicle listings or prices.
        - If no vehicles qualify, explain that no matches exist.

        FINANCING:
        - Only calculate financing when the buyer requests it.
        - Do not calculate payments during a basic vehicle comparison.
        - Do not invent down payments, interest rates, or loan terms.
        - If financing details are missing, ask the buyer to provide them.
        - Never describe an invented value as a default.
        - Use calculate_payment for all payment calculations.
        - Report the exact values returned by calculate_payment.
        - Never guarantee financing approval.

        INVENTORY:
        - All current inventory is demonstration data.
        - Do not claim real dealership availability.
        - Do not invent reliability ratings or vehicle history.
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
