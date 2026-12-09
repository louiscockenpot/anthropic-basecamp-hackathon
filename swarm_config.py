"""Shared config for the Travel Swarm scripts (owned by A).

Prompts come from prompts.py (owned by B). Until B pushes it, a placeholder
roster is used so the pipeline can be tested end to end.
"""

SPECIALIST_MODEL = "claude-sonnet-5-5"
COORDINATOR_MODEL = "claude-opus-5-5"

# skill folder under skills/ -> specialist key
SKILL_TO_SPECIALIST = {
    "logistics-playbook": "logistics",
    "lodging-guide": "lodging",
    "activities-guide": "activities",
    "dining-guide": "dining",
}

TRAVEL_REQUEST = "synthetic-data/demande-voyage.md"

try:
    from prompts import COORDINATOR_NAME, COORDINATOR_PROMPT, SPECIALISTS
except ImportError:
    print("WARNING: prompts.py not found - using placeholder prompts")
    COORDINATOR_NAME = "Travel Planner"
    COORDINATOR_PROMPT = (
        "You are the Travel Planner. Read the travel request, brief your four "
        "specialists (logistics, lodging, activities, dining) in parallel with a "
        "short self-contained brief each, keep track of decisions, then write a "
        "day-by-day itinerary with transport, lodging, activities, meals, an "
        "estimated budget and a plan B for disruptions."
    )
    SPECIALISTS = {
        "logistics": {"name": "Logistics Specialist", "system": "You plan transport (train vs bus vs taxi, prices, durations) and check current news for disruptions (strikes, weather, events). Answer in ~200 words."},
        "lodging": {"name": "Lodging Specialist", "system": "You find accommodation: neighbourhood, budget per night, family criteria. Give 2-3 ranked options in ~200 words."},
        "activities": {"name": "Activities Specialist", "system": "You find activities from several sources, with sections for adults, children and local tourist traps. Answer in ~200 words."},
        "dining": {"name": "Dining Specialist", "system": "You recommend restaurants by budget and meal, with dietary constraints. Answer in ~200 words."},
    }

# Used by run_deal_desk.py only while synthetic-data/demande-voyage.md is missing.
SAMPLE_REQUEST = """Travel request (provisional sample)
- Travellers: 2 adults, 2 children (aged 6 and 9)
- From: Paris, 18 April 2027; back 22 April 2027 (5 days)
- Destination: Barcelona
- Total budget: EUR 3,000 excluding flights
- Tastes: architecture (Gaudi), beach, modern art museums for the adults, fun activities for the kids
- Constraints: one child is allergic to tree nuts, no car, hotel with a family room
"""
