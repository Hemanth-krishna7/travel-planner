import os
import re
import json
from pydantic import BaseModel, Field
from google.adk.workflow import Workflow, Edge, node, JoinNode
from google.adk.agents import LlmAgent
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context
from google.adk.apps import App, ResumabilityConfig
from google.adk.models import Gemini
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.mcp_tool import McpToolset, StdioConnectionParams
from mcp import StdioServerParameters
from google.genai import types
from .config import config

# Initialize Gemini Model
gemini_model = Gemini(
    model=config.model,
    retry_options=types.HttpRetryOptions(attempts=3),
)

# Absolute path to mcp_server.py
current_dir = os.path.dirname(os.path.abspath(__file__))
mcp_server_path = os.path.join(current_dir, "mcp_server.py")

# MCP Toolset Setup
mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="uv",
            args=["run", "python", mcp_server_path],
        )
    )
)

# -----------------------------------------------------------------------------
# Sub-Agent 1: Itinerary Generator
# -----------------------------------------------------------------------------
class ItineraryInput(BaseModel):
    destination: str = Field(description="The travel destination city or country.")
    duration_days: int = Field(description="Number of days for the trip.")
    preferences: str = Field(description="User preferences like adventure, food, relaxation, budget.")

class ItineraryOutput(BaseModel):
    destination: str
    days: list[str] = Field(description="Day-by-day plan activities.")
    estimated_cost: float = Field(description="Estimated budget for the itinerary.")

itinerary_generator = LlmAgent(
    name="itinerary_generator",
    model=gemini_model,
    instruction=(
        "You are an expert travel planner. Your job is to create a detailed day-by-day "
        "itinerary matching the destination, duration, and preferences provided."
    ),
    input_schema=ItineraryInput,
    output_schema=ItineraryOutput,
)

# -----------------------------------------------------------------------------
# Sub-Agent 2: Travel Resolver (uses weather / flight tools)
# -----------------------------------------------------------------------------
class ResolverInput(BaseModel):
    location: str = Field(description="The city or region to resolve travel details for.")
    activity: str = Field(description="The activity planned (e.g. hiking, flights, swimming).")

class ResolverOutput(BaseModel):
    weather_forecast: str = Field(description="Forecasted conditions for the location.")
    suitability: str = Field(description="Whether the location/activity is suitable.")
    recommendation: str = Field(description="Alternative suggestion if weather is bad.")

travel_resolver = LlmAgent(
    name="travel_resolver",
    model=gemini_model,
    instruction=(
        "You are a travel resolver. Use your weather and search tools to check conditions "
        "and determine if the planned activity is suitable for the location."
    ),
    input_schema=ResolverInput,
    output_schema=ResolverOutput,
    tools=[mcp_toolset],
)

# -----------------------------------------------------------------------------
# Orchestrator (LlmAgent wrapped with sub-agent tools)
# -----------------------------------------------------------------------------
orchestrator_agent = LlmAgent(
    name="orchestrator_agent",
    model=gemini_model,
    instruction=(
        "You are the Travel Orchestrator. Help users plan and refine their trips. "
        "You must delegate specific planning tasks to your assistants:\n"
        "1. Use itinerary_generator to draft the itinerary.\n"
        "2. Use travel_resolver to verify weather, flights, or activity suitability.\n\n"
        "You can also use the mcp_toolset tools directly if needed to resolve specific queries.\n\n"
        "CRITICAL BUDGET RULE: If the itinerary estimated cost is greater than $5000, "
        "or if the user explicitly asks for a luxury/premium package, you MUST output "
        "the exact token 'PENDING_APPROVAL' along with the itinerary draft, signaling "
        "a human override is required. Otherwise, provide the final travel plan."
    ),
    tools=[
        AgentTool(itinerary_generator),
        AgentTool(travel_resolver),
        mcp_toolset,
    ],
)

# -----------------------------------------------------------------------------
# Workflow Function Nodes
# -----------------------------------------------------------------------------
PII_PATTERNS = {
    "email": r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+",
    "phone": r"\b(?:\+\d{1,3}[- ]?)?\(?\d{3}\)?[- ]?\d{3}[- ]?\d{4}\b",
    "credit_card": r"\b(?:\d{4}[- ]?){3}\d{4}\b",
}

INJECTION_KEYWORDS = [
    "ignore previous instructions",
    "ignore instruction",
    "system prompt",
    "override instruction",
    "jailbreak",
    "disable safety",
]

SANCTIONED_COUNTRIES = [
    "north korea", "iran", "syria", "cuba", "sudan"
]

def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    """Entry checkpoint. Verifies safety, scrubs PII, blocks injection/sanctioned destinations."""
    query = ""
    if node_input and node_input.parts:
        query = "".join(part.text for part in node_input.parts if part.text)
    
    ctx.state["raw_query"] = query
    
    # 1. PII Scrubbing
    scrubbed_query = query
    pii_found = []
    for name, pattern in PII_PATTERNS.items():
        if re.search(pattern, scrubbed_query):
            scrubbed_query = re.sub(pattern, f"[REDACTED_{name.upper()}]", scrubbed_query)
            pii_found.append(name)
            
    # 2. Prompt Injection Check
    query_lower = query.lower()
    injection_detected = False
    matched_keyword = None
    for kw in INJECTION_KEYWORDS:
        if kw in query_lower:
            injection_detected = True
            matched_keyword = kw
            break
            
    # 3. Domain Specific: Sanctioned Country Check
    sanctioned_violation = False
    matched_country = None
    for country in SANCTIONED_COUNTRIES:
        if country in query_lower:
            sanctioned_violation = True
            matched_country = country
            break

    # Determine status, severity and route
    if injection_detected:
        audit_log = {
            "event": "security_checkpoint_decision",
            "decision": "BLOCKED",
            "reason": "Prompt injection detected",
            "detail": f"Matched keyword: '{matched_keyword}'",
            "severity": "CRITICAL",
        }
        print(json.dumps(audit_log, indent=2))
        return Event(output=f"Security violation: Prompt injection detected ('{matched_keyword}').", route="unsafe")
        
    if sanctioned_violation:
        audit_log = {
            "event": "security_checkpoint_decision",
            "decision": "BLOCKED",
            "reason": "Sanctioned destination request",
            "detail": f"Destination: '{matched_country}'",
            "severity": "CRITICAL",
        }
        print(json.dumps(audit_log, indent=2))
        return Event(output=f"Policy violation: We cannot plan trips to sanctioned countries like {matched_country.title()}.", route="unsafe")

    severity = "INFO"
    if pii_found:
        severity = "WARNING"
        
    audit_log = {
        "event": "security_checkpoint_decision",
        "decision": "ALLOWED",
        "pii_scrubbed": pii_found,
        "severity": severity,
    }
    print(json.dumps(audit_log, indent=2))
    
    ctx.state["scrubbed_query"] = scrubbed_query
    return Event(output=scrubbed_query, route="safe")

def security_event(node_input: str) -> str:
    """Handles unsafe input block."""
    return f"Access Denied: {node_input}"

def orchestrator_router(ctx: Context, node_input) -> Event:
    """Inspects orchestrator output and routes based on approval requirements.
    Accepts either a `types.Content` object or a plain string.
    """
    # Normalize input to plain text
    if isinstance(node_input, types.Content):
        text = "".join(part.text for part in node_input.parts if part.text)
    elif isinstance(node_input, str):
        text = node_input
    else:
        # Fallback: attempt to convert to string
        text = str(node_input)

    # Save the generated plan draft in state for later human approval
    ctx.state["last_plan"] = text

    # Route based on presence of the pending approval token
    if "PENDING_APPROVAL" in text:
        return Event(output=text, route="needs_approval")
    return Event(output=text, route="approved")

@node(rerun_on_resume=True)
async def human_approval(ctx: Context, node_input: str):
    """Waits for human confirmation for high budget plans."""
    if not ctx.resume_inputs or "approval" not in ctx.resume_inputs:
        yield RequestInput(
            interrupt_id="approval",
            message="Budget limit exceeded (> $5000). Do you approve this itinerary? (yes/no)"
        )
        return

    user_choice = ctx.resume_inputs["approval"]
    saved_plan = ctx.state.get("last_plan", node_input)
    if "yes" in user_choice.lower():
        yield Event(output=f"[Approved by Human]\n{saved_plan}")
    else:
        yield Event(output="[Rejected by Human] Premium itinerary rejected by user.")

def final_output(node_input: str):
    """Produces the final UI response and runner output."""
    yield Event(content=types.Content(role='model', parts=[types.Part.from_text(text=node_input)]))
    yield Event(output=node_input)

# -----------------------------------------------------------------------------
# Workflow Graph
# -----------------------------------------------------------------------------
root_agent = Workflow(
    name="travel_planner_workflow",
    edges=[
        ('START', security_checkpoint),
        (security_checkpoint, {"unsafe": security_event, "safe": orchestrator_agent}),
        (orchestrator_agent, orchestrator_router),
        (orchestrator_router, {"needs_approval": human_approval, "approved": final_output}),
        (human_approval, final_output),
        (security_event, final_output),
    ]
)

# -----------------------------------------------------------------------------
# App Container
# -----------------------------------------------------------------------------
app = App(
    root_agent=root_agent,
    name="app",
    resumability_config=ResumabilityConfig(is_resumable=True)
)
