## Agent Architecture

The Car-Buying AI Agent is built using Python, Strands Agents,
and Amazon Bedrock.

### Core Components

- **Agent (`agent.py`)**
  Coordinates conversations, tool execution, and model interactions.

- **Vehicle Inventory (`inventory.py`)**
  Provides demonstration vehicle listings.

- **Tools (`tools.py`)**
  Implements vehicle search, comparison, and loan calculations.

- **Buyer Constraints (`buyer_constraints.py`)**
  Enforces price, vehicle type, and mileage requirements.

- **Hooks (`hooks.py`)**
  Logs tool execution, completion status, and elapsed time.

- **Skills (`skills/vehicle-evaluation/SKILL.md`)**
  Provides reusable instructions for evaluating vehicles.

- **Steering (`steering.py`)**
  Reviews proposed tool calls and provides corrective guidance.

### Current Capabilities

1. Search vehicles by price, type, and mileage.
2. Compare qualifying vehicles.
3. Calculate estimated monthly auto loan payments.
4. Enforce buyer constraints using Python filtering.
5. Apply vehicle-evaluation guidance through Agent Skills.
6. Monitor tool execution using Strands hooks.
7. Review agent tool calls using LLM-based steering.

### Testing

Run all unit tests:

    python -m unittest discover -p "test_*.py" -v

### Limitations

- Inventory contains demonstration data, not live dealership listings.
- Loan estimates exclude taxes, registration, insurance, and fees.
- LLM steering may introduce additional execution latency.
- Persistent buyer preferences are planned for a future phase.
