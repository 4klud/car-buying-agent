from strands import Agent
from strands.models import BedrockModel

from tools import (
    search_vehicles,
    calculate_payment,
    compare_vehicles
)


def create_agent():

    model = BedrockModel(
        model_id="us.anthropic.claude-sonnet-4-6",
        region_name="us-west-2",
        temperature=0.2
    )

    agent = Agent(
        model=model,

        tools=[
            search_vehicles,
            calculate_payment,
            compare_vehicles
        ],

        system_prompt="""
        You are an intelligent car-buying assistant.

        Your goal is to help buyers find suitable vehicles,
        understand financing costs, and compare options.

        AVAILABLE TOOLS:

        1. search_vehicles
           Search demonstration vehicle inventory.

        2. calculate_payment
           Calculate estimated monthly car payments.

        3. compare_vehicles
           Rank selected vehicles by price and mileage.

        INSTRUCTIONS:

        - Understand the buyer's budget and preferences.
        - Use search_vehicles for inventory questions.
        - Use calculate_payment for financing estimates.
        - Use compare_vehicles when ranking inventory vehicles.
        - Use tool results instead of inventing prices.
        - Ask questions when important details are missing.
        - Explain your recommendations clearly.
        - Never describe demonstration inventory as live listings.
        - Clearly distinguish facts, estimates, and assumptions.
        - Do not claim to have assessed vehicle reliability,
          safety, or condition without supporting evidence.
        - Explain that the comparison ranking is price-first.
        """

    )

    return agent


def main():

    agent = create_agent()

    print("\nCar-Buying AI Agent — Week 2")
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