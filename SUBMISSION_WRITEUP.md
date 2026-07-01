# 🏆 Capstone Submission: TravelBuddy Concierge

## 1. Problem Statement
Planning a vacation or work trip is often a fragmented process. Users have to scour weather sites, look up itineraries, construct checklists, and worry about exposing sensitive personal data (like passport information, email addresses, and personal schedules) to untrusted APIs. 

**TravelBuddy** addresses this by providing a unified, secure, intelligent travel assistant. It automates trip planning and packing preparations through specialized AI agents while protecting user privacy and ensuring final safety via an approval-gate checkpoint.

---

## 2. Solution Architecture
TravelBuddy utilizes a structured **ADK 2.0 Graph Workflow** to route requests securely, delegate tasks, and hold execution until user authorization is received.

```mermaid
graph TD
    START(START) --> SecurityCheck[🛡️ Security Checkpoint]
    
    SecurityCheck -->|Pass| Orchestrator[🤖 Orchestrator Agent]
    SecurityCheck -->|PII / Injection Block| SecurityEvent[🚫 Security Event Node]
    
    Orchestrator -->|Delegation| TravelPlanner[📋 Travel Planner Agent]
    Orchestrator -->|Delegation| PackingAdvisor[🎒 Packing Advisor Agent]
    
    TravelPlanner -->|Tools| get_weather[get_weather]
    TravelPlanner -->|Tools| get_activities[get_local_activities]
    PackingAdvisor -->|Tools| get_weather
    PackingAdvisor -->|Tools| get_packing[get_packing_guidelines]
    
    Orchestrator --> FormatPlan[⚙️ Format Plan]
    FormatPlan --> HITL[✋ Human Approval Gate]
    
    HITL -->|Approved| FinalOutput[✨ Final Approved Package]
    HITL -->|Revision Requested| Orchestrator
```

---

## 3. Concepts Used & File References

- **ADK Workflow**: Coordinates graph nodes and conditional edge flows. Defined in [app/agent.py:L230-248](file:///c:/Users/admin/Desktop/AI%20agents/Capstone%20project/travel-buddy/app/agent.py#L230-L248).
- **LlmAgent**: Powers intelligent sub-agents. Defined in [app/agent.py:L51-80](file:///c:/Users/admin/Desktop/AI%20agents/Capstone%20project/travel-buddy/app/agent.py#L51-L80) (`travel_planner` & `packing_advisor`).
- **AgentTool**: Enables sub-agent delegation. Used in the `orchestrator` in [app/agent.py:L106](file:///c:/Users/admin/Desktop/AI%20agents/Capstone%20project/travel-buddy/app/agent.py#L106).
- **MCP Server**: Provides real-time weather, activity recommendations, and packing advice. Implemented in [app/mcp_server.py](file:///c:/Users/admin/Desktop/AI%20agents/Capstone%20project/travel-buddy/app/mcp_server.py).
- **Security Checkpoint**: Intercepts requests to scrub PII and prevent jailbreaks. Implemented in [app/agent.py:L132-186](file:///c:/Users/admin/Desktop/AI%20agents/Capstone%20project/travel-buddy/app/agent.py#L132-L186).
- **Agents CLI**: Manages scaffolding, local environment lifecycle, and playground. Configured in [pyproject.toml](file:///c:/Users/admin/Desktop/AI%20agents/Capstone%20project/travel-buddy/pyproject.toml) and [Makefile](file:///c:/Users/admin/Desktop/AI%20agents/Capstone%20project/travel-buddy/Makefile).

---

## 4. Security Design
TravelBuddy enforces zero-trust security controls before letting any user input touch LLM models:
1. **PII Scrubbing**: Sanitizes sensitive credentials (emails, passport numbers) to prevent data leaks.
2. **Prompt Injection Guard**: Detects jailbreak keywords (`"ignore instructions"`) and halts execution.
3. **Restricted Destinations**: Restricts planning to dangerous areas (`"Iran"`, `"Syria"`, `"North Korea"`) for user safety.
4. **Audit Logging**: Emits structured JSON audit logs detailing security classifications, classifications, and human approval events.

---

## 5. MCP Server Design
The MCP server exposes three main tools via stdio transport:
* **`get_weather(location)`**: Fetches weather forecasts to help plan packing and sightseeing.
* **`get_local_activities(location, season)`**: Suggests weather-appropriate outdoor and indoor activities.
* **`get_packing_guidelines(location, expected_weather)`**: Computes list checklists (e.g. including umbrellas for rainy climates, heavy layers for snow).

---

## 6. Human-in-the-Loop (HITL) Flow
To guarantee reliability, the workflow halts before final delivery. The `human_approval` node yields a `RequestInput` card displaying the itinerary and packing list. The user reviews it and can either approve it (routes to `final_output` node) or provide revision comments (loops back to `orchestrator` for re-planning).

---

## 7. Demo Walkthrough
1. **Request**: User inputs `"Plan a 4-day trip to Tokyo."`
2. **Analysis**: The security gate validates the prompt.
3. **Orchestration**: Orchestrator runs sub-agents who utilize local tools to draft the plan.
4. **Approval**: User is prompted in the UI: *"Do you approve this trip plan?"*
5. **Finalization**: User types `yes` and receives a beautifully formatted travel bundle.

---

## 8. Impact / Value Statement
TravelBuddy saves travelers hours of research while protecting them from data leakage and security threats. It showcases how developers can construct robust, production-grade applications that blend deterministic safety checks with generative AI flexibility.
