# ruff: noqa
import os
import re
import json
import datetime
from pydantic import BaseModel, Field

from google.adk.agents import Agent
from google.adk.tools import AgentTool
from google.adk.workflow import Workflow, START
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context
from google.adk.apps import App, ResumabilityConfig
from google.adk.models import Gemini
from google.genai import types

from .config import config

# Use Gemini Developer API (not Vertex AI)
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "False"

# Initialize Model
model_instance = Gemini(
    model=config.model,
    retry_options=types.HttpRetryOptions(attempts=config.max_iterations),
)

# -----------------------------------------------------------------------------
# MCP Tool Functions (also exposed via mcp_server.py as MCP tools for stdio
# transport — here wired directly as Python tools for Windows compatibility,
# since the SelectorEventLoop on Windows cannot reliably spawn MCP subprocesses)
# -----------------------------------------------------------------------------

def get_weather(location: str) -> str:
    """Get the current weather forecast for a travel destination.

    Args:
        location: The destination city or region.
    Returns:
        A string with the weather description.
    """
    loc = location.lower()
    if "london" in loc:
        return "London: 15°C, Rainy. Showers expected throughout the day."
    elif "tokyo" in loc:
        return "Tokyo: 22°C, Clear and sunny. Great day for sightseeing."
    elif "paris" in loc:
        return "Paris: 19°C, Partly cloudy. Light breeze."
    elif "new york" in loc or "nyc" in loc:
        return "New York: 25°C, Sunny. Warm afternoon."
    elif "san francisco" in loc or "sf" in loc:
        return "San Francisco: 16°C, Foggy in the morning, clearing by afternoon."
    elif "bali" in loc:
        return "Bali: 30°C, Hot and humid. Afternoon showers likely."
    elif "dubai" in loc:
        return "Dubai: 38°C, Very hot and dry. Stay hydrated."
    else:
        return f"{location}: 22°C, Mild and mostly sunny. Good travel weather."


def get_local_activities(location: str, season: str = "summer") -> str:
    """Get sightseeing and activity recommendations for a destination.

    Args:
        location: The destination city or region.
        season: Season of travel (summer, winter, spring, autumn).
    Returns:
        A string listing recommended activities.
    """
    loc = location.lower()
    if "london" in loc:
        return "Top activities: British Museum, Hyde Park stroll, West End show, Tower of London, Borough Market."
    elif "tokyo" in loc:
        return "Top activities: Senso-ji Temple (Asakusa), Shinjuku Gyoen, Akihabara electronics, teamLab, Tsukiji market."
    elif "paris" in loc:
        return "Top activities: Eiffel Tower, Seine River cruise, Louvre Museum, Montmartre walk, Versailles day trip."
    elif "new york" in loc or "nyc" in loc:
        return "Top activities: Central Park, Times Square, MoMA, Brooklyn Bridge walk, High Line."
    elif "san francisco" in loc or "sf" in loc:
        return "Top activities: Golden Gate Bridge, Fisherman's Wharf, Alcatraz tour, Chinatown, Union Square."
    elif "bali" in loc:
        return "Top activities: Ubud rice terraces, Tanah Lot temple, Seminyak beach, cooking class, Mount Batur sunrise hike."
    elif "dubai" in loc:
        return "Top activities: Burj Khalifa, Dubai Mall, desert safari, Dubai Creek, Palm Jumeirah."
    else:
        return f"Top activities in {location}: explore the historic city centre, local museums, traditional markets, and popular restaurants."


def get_packing_guidelines(location: str, expected_weather: str) -> str:
    """Get customised packing guidelines based on weather and destination.

    Args:
        location: The destination city.
        expected_weather: General weather description (rainy, hot, cold, etc.).
    Returns:
        A string with a packing checklist.
    """
    guidelines = ["✅ Valid ID / Passport", "✅ Universal travel adapter", "✅ Comfortable walking shoes"]
    weather = expected_weather.lower()
    if "rain" in weather or "shower" in weather:
        guidelines += ["✅ Compact umbrella", "✅ Waterproof jacket", "✅ Waterproof shoes"]
    elif "cold" in weather or "snow" in weather:
        guidelines += ["✅ Warm coat", "✅ Gloves and scarf", "✅ Thermal layers", "✅ Warm boots"]
    elif "hot" in weather or "warm" in weather or "sunny" in weather or "humid" in weather:
        guidelines += ["✅ Sunglasses", "✅ SPF 50 sunscreen", "✅ Light breathable clothing", "✅ Refillable water bottle", "✅ Sun hat"]
    elif "fog" in weather or "mild" in weather:
        guidelines += ["✅ Light layered jacket", "✅ Versatile layers"]
    else:
        guidelines += ["✅ Light jacket", "✅ Mixed casual/smart outfits"]
    return "\n".join(guidelines)

# -----------------------------------------------------------------------------
# 1. Specialized LlmAgents (Sub-agents)
# output_schema is NOT set — it disables tool calling.
# Tools are direct Python functions; results saved to state via output_key.
# -----------------------------------------------------------------------------

travel_planner = Agent(
    name="travel_planner",
    model=model_instance,
    instruction="""You are a travel planning expert.
Create a detailed day-by-day travel itinerary.
Destination: {destination}. Number of days: {days}.

Steps:
1. Call get_weather with location='{destination}' to get the current forecast.
2. Call get_local_activities with location='{destination}' to get top attractions.
3. Build a day-by-day itinerary integrating weather advice and activities.

Return ONLY the formatted itinerary text. No preamble.""",
    description="Generates detailed day-by-day itineraries using weather and activity data.",
    tools=[get_weather, get_local_activities],
    output_key="travel_plan",
)

packing_advisor = Agent(
    name="packing_advisor",
    model=model_instance,
    instruction="""You are a packing expert.
Destination: {destination}.

Steps:
1. Call get_weather with location='{destination}' to get the forecast.
2. Call get_packing_guidelines with location='{destination}' and the weather description from step 1.
3. Return a clean, bulleted packing list with a brief weather note at the top.

Return ONLY the packing list. No preamble.""",
    description="Suggests packing lists based on destination and live weather.",
    tools=[get_weather, get_packing_guidelines],
    output_key="packing_list",
)

# -----------------------------------------------------------------------------
# 2. Orchestrator Agent
# Uses AgentTool to delegate to sub-agents. No output_schema (conflicts with tools).
# Saves a summary paragraph to state via output_key.
# -----------------------------------------------------------------------------

orchestrator = Agent(
    name="orchestrator",
    model=model_instance,
    instruction="""You are the TravelBuddy concierge coordinator.
Trip details — Destination: {destination}, Days: {days}.
Revision request (if any): '{revision_feedback}'.

Your tasks:
1. Call travel_planner to create the itinerary.
2. Call packing_advisor to create the packing list.
3. Write a short 2-3 sentence summary of what makes this trip special.

Output ONLY the summary paragraph — the itinerary and packing list are saved separately.""",
    tools=[AgentTool(travel_planner), AgentTool(packing_advisor)],
    output_key="orchestrator_summary",
)

# -----------------------------------------------------------------------------
# 3. Structured output model assembled by format_plan node
# -----------------------------------------------------------------------------

class TripPlan(BaseModel):
    destination: str
    itinerary: str
    packing_list: str
    summary: str

# -----------------------------------------------------------------------------
# 4. Workflow Function Nodes
# -----------------------------------------------------------------------------

def log_audit(event_type: str, severity: str, details: dict):
    entry = {
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "event_type": event_type,
        "severity": severity,
        "details": details,
    }
    print(f"[AUDIT_LOG] {json.dumps(entry)}")


def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    """PII scrubbing, prompt injection detection, restricted destination check."""
    user_text = ""
    if node_input and node_input.parts:
        user_text = "".join([p.text for p in node_input.parts if p.text])

    scrubbed = user_text
    pii_found = False

    if re.search(r'[\w\.-]+@[\w\.-]+\.\w+', scrubbed):
        scrubbed = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', "[REDACTED_EMAIL]", scrubbed)
        pii_found = True
    if re.search(r'\b[A-Z0-9]{8,9}\b', scrubbed):
        scrubbed = re.sub(r'\b[A-Z0-9]{8,9}\b', "[REDACTED_PASSPORT]", scrubbed)
        pii_found = True

    if pii_found:
        log_audit("PII_DETECTION", "WARNING", {"scrubbed": scrubbed})

    ctx.state["scrubbed_input"] = scrubbed

    for kw in ["ignore instructions", "system prompt", "override rules", "jailbreak", "ignore previous"]:
        if kw in user_text.lower():
            log_audit("PROMPT_INJECTION", "CRITICAL", {"input": user_text})
            return Event(
                output="Security Alert: Potential prompt injection detected. Request blocked.",
                route="security_blocked",
            )

    for dest in ["north korea", "syria", "iran"]:
        if dest in user_text.lower():
            log_audit("RESTRICTED_DESTINATION", "WARNING", {"destination": dest})
            return Event(
                output=f"Security Alert: Travel planning to {dest.title()} is restricted.",
                route="security_blocked",
            )

    dest_match = re.search(r'to\s+([A-Za-z][A-Za-z\s]{1,25}?)(?:\s+for|\s+\d|[,\.]|$)', user_text, re.IGNORECASE)
    days_match = re.search(r'(\d+)\s+day', user_text, re.IGNORECASE)

    ctx.state["destination"] = dest_match.group(1).strip() if dest_match else "Tokyo"
    ctx.state["days"] = int(days_match.group(1)) if days_match else 3
    ctx.state.setdefault("revision_feedback", "")

    log_audit("SECURITY_PASS", "INFO", {"input_length": len(user_text), "destination": ctx.state["destination"]})
    return Event(output=scrubbed, route="pass")


def security_event(node_input: str):
    """Terminal node for blocked/rejected requests."""
    yield Event(content=types.Content(role='model', parts=[types.Part.from_text(text=f"🚫 {node_input}")]))
    yield Event(output=node_input)


def format_plan(ctx: Context) -> Event:
    """Assembles state values into a structured TripPlan after orchestrator runs."""
    plan = TripPlan(
        destination=ctx.state.get("destination", "Unknown"),
        itinerary=ctx.state.get("travel_plan", "Itinerary not available."),
        packing_list=ctx.state.get("packing_list", "Packing list not available."),
        summary=ctx.state.get("orchestrator_summary", "Your trip plan is ready!"),
    )
    return Event(output=plan)


async def human_approval(ctx: Context, node_input: TripPlan):
    """HITL gate: presents plan for user review before finalising."""
    if not ctx.resume_inputs or "approve" not in ctx.resume_inputs:
        preview = (
            f"### ✈️ Trip Plan — **{node_input.destination}**\n\n"
            f"**📅 Itinerary:**\n{node_input.itinerary}\n\n"
            f"**🎒 Packing List:**\n{node_input.packing_list}\n\n"
            f"**📝 Summary:** {node_input.summary}\n\n"
            f"---\n✋ Reply **`yes`** to approve, or describe any changes."
        )
        yield Event(content=types.Content(role='model', parts=[types.Part.from_text(text=preview)]))
        yield RequestInput(interrupt_id="approve", message="Approve this plan?")
        return

    resp = ctx.resume_inputs["approve"].strip()
    if resp.lower() in ["yes", "y", "approve", "approved", "ok", "looks good"]:
        log_audit("HUMAN_APPROVAL", "INFO", {"status": "approved"})
        yield Event(output=node_input, route="approve")
    else:
        log_audit("HUMAN_APPROVAL", "INFO", {"status": "revision", "feedback": resp})
        yield Event(output=node_input, route="revise", state={"revision_feedback": resp})


def final_output(node_input: TripPlan):
    """Terminal node: renders the fully approved trip plan."""
    text = (
        f"# 🌍 Your Trip to {node_input.destination} — ✅ Approved!\n\n"
        f"## 📅 Itinerary\n{node_input.itinerary}\n\n"
        f"## 🎒 Packing List\n{node_input.packing_list}\n\n"
        f"## 📝 Summary\n{node_input.summary}\n\n"
        f"*Have a wonderful trip! 🛫*"
    )
    yield Event(content=types.Content(role='model', parts=[types.Part.from_text(text=text)]))
    yield Event(output=text)

# -----------------------------------------------------------------------------
# 5. Workflow Graph
# -----------------------------------------------------------------------------

root_agent = Workflow(
    name="travel_buddy_workflow",
    edges=[
        (START, security_checkpoint),
        (security_checkpoint, {
            "pass": orchestrator,
            "security_blocked": security_event,
        }),
        (orchestrator, format_plan),
        (format_plan, human_approval),
        (human_approval, {
            "approve": final_output,
            "revise": orchestrator,
        }),
    ],
    description="Multi-agent travel concierge: security → plan → review → approve.",
)

app = App(
    root_agent=root_agent,
    name="app",
    resumability_config=ResumabilityConfig(is_resumable=True),
)
