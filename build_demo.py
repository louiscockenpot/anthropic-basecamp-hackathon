"""Build outputs/demo.html: one page that replays the last real swarm run.

1. Chat: the Q&A is scripted from synthetic-data/demande-voyage.md.
2. Departures board: agent timings from outputs/run.log (a real run, replayed faster).
3. Report: the real outputs/itinerary.md, rendered by report_b.py on the same page.

Usage:
    python build_demo.py
"""

import json
import re
import sys
from pathlib import Path

import report_b
from report import ANSI, OUT, read_log

EVENT = re.compile(r"\[\s*([\d.]+)s\]\s+(\+ spawned|> running|-> brief|<- reply|swarm finished)\s*(?:to |from )?(.*)$")
REPLAY_SECONDS = 12  # how long the agent phase lasts on screen

QA = [
    {"q": "Hi! I'm your Travel Planner. I coordinate four specialists: logistics, lodging, activities and dining. Who's travelling?",
     "a": "The Martin family: Claire (41), Julien (43), Léa (9) and Hugo (6). Hugo gets tired quickly."},
    {"q": "Lovely. Where from, where to, and when?",
     "a": "Paris to Barcelona, Saturday 19 to Wednesday 23 December. We must be back in Paris on the 23rd for Christmas Eve."},
    {"q": "How would you like to travel?",
     "a": "No car, and no plane if we can avoid it. Train preferred."},
    {"q": "What's your budget?",
     "a": "€3,500 all-inclusive for the four of us, lodging under €200 a night."},
    {"q": "What does everyone enjoy?",
     "a": "Claire: Gaudí and Picasso. Julien: football and markets. Léa: animals and the sea. Hugo: Lego and anything that moves. And some Christmas atmosphere!"},
    {"q": "Anything I must be careful about?",
     "a": "Hugo is allergic to peanuts, Léa doesn't eat raw fish, and dinner by 8 pm at the latest."},
]
HANDOFF = "Perfect, I have everything ✈️ Briefing my four specialists <b>in parallel</b> now: each one researches the live web with its own skill. Watch the board below."
DONE = "Your itinerary is ready ✨ Day by day, with budget, plan B for strikes or rain, and the pitfalls to avoid."


def parse_events(log: str) -> tuple[list[dict], list[str], float]:
    events, agents, start, total = [], [], {}, 0.0
    for line in ANSI.sub("", log).splitlines():
        m = EVENT.search(line)
        if not m:
            continue
        t, kind, name = float(m.group(1)), m.group(2), m.group(3).strip()
        total = max(total, t)
        if kind == "swarm finished":
            continue
        if name and name not in agents:
            agents.append(name)
        if kind == "-> brief":
            start[name] = t
            events.append({"t": t, "kind": "brief", "agent": name, "start": t})
        elif kind == "<- reply":
            events.append({"t": t, "kind": "reply", "agent": name, "start": start.get(name, 0.0)})
    replies = [e["t"] for e in events if e["kind"] == "reply"]
    if agents and replies:
        events.append({"t": max(replies) + 0.1, "kind": "synth", "agent": agents[0], "start": 0.0})
    events.sort(key=lambda e: e["t"])
    return events, agents, total or 1.0


def main() -> None:
    events, agents, total = parse_events(read_log())
    report, extra = report_b.render()
    data = {
        "mode": "demo",
        "qa": QA,
        "handoff": HANDOFF,
        "done": DONE,
        "agents": [{"name": a} for a in agents],
        "events": events,
        "total": total,
        "replay_seconds": REPLAY_SECONDS,
        **extra,
    }
    report_b.write_page(OUT / "demo.html", data, report)
    print(f"Written {OUT / 'demo.html'} ({len(agents)} agents, real run {total:.0f} s)")

if __name__ == "__main__":
    main()
