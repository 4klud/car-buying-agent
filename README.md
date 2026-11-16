
# Car-Buying AI Agent

[![Python CI](https://github.com/4klud/car-buying-agent/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/4klud/car-buying-agent/actions/workflows/ci.yml)

An AI-powered car-buying assistant built with Python, Strands Agents,
and Amazon Bedrock.

The project demonstrates AI agent architecture, tool integration,
persistent session management, buyer preference storage, and
deterministic financing calculations.

## Technology Stack

- Python 3.13
- Strands Agents SDK
- Amazon Bedrock (Claude Sonnet 4.6)
- AWS IAM and boto3
- Strands Agent Skills
- Strands Hooks
- LLM-based Steering
- Python unittest
- Git and GitHub

## Agent Architecture

The agent coordinates conversations, vehicle searches,
comparisons, financing calculations, and buyer preferences.

### Core Components

| Component | Description |
|-----------|-------------|
| `agent.py` | Agent configuration, model, tools, and CLI |
| `inventory.py` | Demonstration vehicle inventory |
| `tools.py` | Vehicle search, comparison, and financing tools |
| `buyer_constraints.py` | Deterministic price, type, and mileage filtering |
| `hooks.py` | Tool execution logging |
| `steering.py` | LLM-based tool-call review |
| `session.py` | Persistent conversation session management |
| `buyer_preferences.py` | Structured buyer preference storage and validation |
| `preference_tools.py` | Session-bound preference and financing tools |
| `financing.py` | Shared deterministic loan calculations |
| `skills/vehicle-evaluation/SKILL.md` | Vehicle evaluation guidance |

## Current Capabilities

1. Search vehicles by price, type, and mileage.
2. Compare qualifying vehicles.
3. Calculate estimated monthly auto loan payments.
4. Enforce buyer constraints using Python filtering.
5. Apply vehicle-evaluation guidance through Agent Skills.
6. Monitor tool execution using Strands Hooks.
7. Review proposed tool calls using LLM-based Steering.
8. Restore conversation history across agent restarts.
9. Save and retrieve structured buyer preferences.
10. Maintain separate buyer sessions.
11. Update individual preferences without overwriting others.
12. Calculate financing using persisted buyer preferences.

## Session Management

The agent uses Strands `SnapshotSessionManager` with
`LocalFileStorage` to persist conversation sessions.

Each session is identified by a validated session ID.

Example:

```bash
python agent.py --session buyer-a
```

A separate buyer session can be started with:

```bash
python agent.py --session buyer-b
```

Session data is stored locally in the `sessions/` directory.

## Buyer Preference Management

The agent can save and retrieve:

- Vehicle type
- Maximum vehicle price
- Maximum mileage
- Down payment
- Annual percentage rate (APR)
- Loan term in months

Preferences are persisted independently of conversation history.

### Preference Tools

| Tool | Purpose |
|------|---------|
| `save_buyer_preferences` | Save or update buyer preferences |
| `get_buyer_preferences` | Retrieve saved preferences |
| `calculate_saved_financing` | Calculate financing using stored preferences |

Preference tools are bound to the active session ID.

## Financing Architecture

The project supports two financing tools:

**calculate_payment**

Calculates financing using explicitly supplied parameters:

- Vehicle price
- Down payment
- APR
- Loan term

**calculate_saved_financing**

Calculates financing using a vehicle price and the active
buyer's saved down payment, APR, and loan term.

Both tools use the shared `calculate_loan_payment()` function
in `financing.py`.

This separates deterministic financial calculations from
the Strands SDK and LLM reasoning.

### Example Calculation

| Parameter | Value |
|-----------|-------|
| Vehicle price | $24,500 |
| Down payment | $7,000 |
| APR | 7% |
| Loan term | 60 months |
| Amount financed | $17,500 |
| Monthly payment | $346.52 |
| Total interest | $3,291.26 |

Financing results are estimates and exclude taxes, fees,
insurance, and other ownership costs.

## Running the Agent

Activate your Python virtual environment:

```bash
source .venv/bin/activate
```

Start the agent:

```bash
python agent.py --session buyer-a
```

Type `exit` to end the conversation.

AWS credentials and appropriate Amazon Bedrock permissions
must be configured before running the agent.

## Testing

Run the complete test suite:

```bash
python -m unittest discover -p "test_*.py" -v
```

### Week 4 Test Results

27 automated tests passed, covering:

- Vehicle search constraints
- Vehicle comparison and financing tools
- Buyer preference persistence
- Partial preference updates
- Session ID validation
- Buyer preference isolation
- Financing calculations
- Preference-tool registration
- Saved-financing execution
- Missing financing preferences

Live integration testing also confirmed successful execution
of `calculate_saved_financing` through the Strands agent.

## Security Considerations

- Session IDs are validated before use.
- Preference tools are bound to the active buyer session.
- Local session data is excluded from Git using `.gitignore`.
- AWS credentials should never be committed to the repository.

This project is a development demonstration.

Production deployment requires authentication,
authorization, encrypted storage, stronger session access
controls, and appropriate monitoring.

## Known Limitations

- Vehicle inventory contains demonstration data rather than
  live dealership listings.
- Financing estimates exclude taxes, registration, insurance,
  and other ownership costs.
- LLM-based steering can introduce additional latency.
- Natural-language requests do not yet consistently select
  `calculate_saved_financing` automatically.
- Session and preference persistence currently use local storage.
- Session IDs alone do not provide secure user authentication.

## Project Progress

| Phase | Focus | Status |
|-------|-------|--------|
| Week 1 | Agent foundation and basic tools | Complete |
| Week 2 | Hooks, skills, and steering | Complete |
| Week 3 | Buyer constraints and tool improvements | Complete |
| Week 4 | Persistent sessions and buyer preferences | Tested |
| Week 5 | AgentCore deployment preparation | Planned |

## Next Steps

- Improve automatic financing-tool selection.
- Prepare the agent for deployment to Amazon Bedrock AgentCore Runtime.
- Evaluate production-ready session storage.
- Implement authentication and authorization.
- Add deployment configuration, monitoring, and observability.

## Developer Command Reference

For Git workflows, local testing, AWS CLI commands, dependency management, and AgentCore deployment instructions, see the [Command Reference](COMMANDS.md).