# Travel Planner – Submission Write-up

## Problem Statement
Travel planning is time-consuming, error-prone, and often requires juggling multiple data sources (flights, weather, accommodations). Users need a fast, secure assistant that can generate a personalized itinerary, validate activities against real-time conditions, and enforce policy constraints.

## Solution Architecture
The agent follows the ADK 2.0 workflow pattern:

```
security_checkpoint → orchestrator_agent
   ├─► itinerary_generator (LLM)
   ├─► travel_resolver (LLM + MCP tools)
   └─► human_approval (budget > $5k)
   → final_output
```

- **MCP Server** (`app/mcp_server.py`) exposes `get_weather`, `search_flights`, `search_hotels`, `get_local_attractions`.
- **Security Node** scrubs PII, detects prompt injection, and blocks sanctioned-country requests, emitting structured JSON audit logs.
- **Human-in-the-Loop** prompts for budget-override approval.
- **Agents CLI** scaffolds the project, manages dependencies, and runs the playground.

## Concepts Used

- **ADK Workflow** – function-node graph with typed edges (no duplicate edges).
- **LlmAgent** – orchestrator and two sub-agents.
- **AgentTool** – orchestrator delegates to sub-agents.
- **MCP Toolset** – fast, typed RPC to external tools.
- **Security Checkpoint** – regex-based PII redaction, keyword injection detection, sanctioned-country filter, JSON audit logging.
- **Agents CLI** – scaffold, install, playground, run.

## Security Design

| Control | Reason |
|---------|--------|
| PII regex redaction | Prevents accidental leakage of emails, phone numbers, credit-card numbers. |
| Prompt-injection keyword detection | Stops malicious "ignore previous instructions" attacks. |
| Sanctioned-country block list | Enforces policy compliance (e.g., North Korea, Iran). |
| Structured JSON audit logs | Provides traceability for every security decision (severity INFO/WARNING/CRITICAL). |
| Human-approval gate for budgets > $5k | Adds an explicit reviewer step for high-value trips. |

## MCP Server Design

| Tool | Purpose |
|------|---------|
| `get_weather` | Retrieves forecast for a location (used to validate outdoor activities). |
| `search_flights` | Finds cheapest flights for the travel dates. |
| `search_hotels` | Returns top-rated accommodation options. |
| `get_local_attractions` | Suggests points of interest matching user preferences. |
| `search_restaurants` *(optional)* | Could be added in future extensions. |

## HITL Flow

1. Orchestrator detects `PENDING_APPROVAL` token (budget > $5k).
2. Workflow routes to `human_approval` node, emitting a `RequestInput` interrupt.
3. User replies **"yes"** or **"no"**.
4. On approval, the draft itinerary is returned; on rejection, a rejection message is sent.

## Demo Walkthrough (refer to Phase 8)

1. Launch the playground → UI at `http://localhost:18081`.
2. Submit Test Case 1 → automatic itinerary returned.
3. Submit Test Case 2 → UI prompts for budget approval; after **"yes"**, the final plan is shown.
4. Submit Test Case 3 → security node blocks the request, and the audit log records a CRITICAL event.

## Impact / Value

- **End-users** get a single, secure interface for end-to-end travel planning.
- **Enterprises** can embed the agent in internal travel-policy tools, confident that PII is protected and compliance filters are enforced.
- **Developers** gain a reusable ADK pattern (security-first multi-agent workflow) for other concierge-style applications.