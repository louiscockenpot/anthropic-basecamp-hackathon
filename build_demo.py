"""Build outputs/demo.html: a chatbot-style replay of the last real swarm run.

The Q&A is scripted from synthetic-data/demande-voyage.md, the agent timings come
from outputs/run.log (a real run, replayed faster), and the final report is shown
in an iframe.

Usage:
    python build_demo.py                     # report = outputs/report.html
    python build_demo.py my_report.html      # any report page inside outputs/
"""

import json
import re
import sys
from pathlib import Path

import report as rep
from report import ANSI, COLOURS, read_log

EVENT = re.compile(r"\[\s*([\d.]+)s\]\s+(\+ spawned|> running|-> brief|<- reply|swarm finished)\s*(?:to |from )?(.*)$")
REPLAY_SECONDS = 14  # how long the agent phase lasts on screen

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
# Matches the sample request of swarm_config.py (backup demo from docs/demo-run1)
QA_SAMPLE = [
    {"q": "Hi! I'm your Travel Planner. I coordinate four specialists: logistics, lodging, activities and dining. Who's travelling?",
     "a": "Two adults and our two kids, aged 6 and 9."},
    {"q": "Lovely. Where from, where to, and when?",
     "a": "Paris to Barcelona, 18 to 22 April 2027."},
    {"q": "What's your budget?",
     "a": "€3,000 for the four of us, not counting the trip there."},
    {"q": "What do you enjoy?",
     "a": "Gaudí architecture, the beach, modern art for us, and fun activities for the kids."},
    {"q": "Anything I must be careful about?",
     "a": "One child is allergic to tree nuts. No car, and we need a family room."},
]
# Matches B's London report template (docs/demo-run1/london-3-days.html)
QA_LONDON = [
    {"q": "Hi! I'm your Travel Planner. I coordinate four specialists: logistics, lodging, activities and dining. Who's travelling?",
     "a": "The three of us: our son is 14 and mad about Harry Potter, and we parents love modern art and the royal family."},
    {"q": "Lovely. Where to, and when?",
     "a": "London, Thursday 18 to Saturday 20 February 2027."},
    {"q": "Any must-dos?",
     "a": "The Harry Potter studios for him, the Crown Jewels and Tate Modern for us."},
    {"q": "What's your budget?",
     "a": "Around £2,000 for the three of us, hotel included."},
    {"q": "Anything I must be careful about?",
     "a": "We hate queues, and no crossing town again in the evening: dinner near the last stop."},
]
HANDOFF = "Perfect, I have everything. I'm briefing my four specialists <b>in parallel</b> now: each one researches the web with its own skill."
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
    report_src = sys.argv[1] if len(sys.argv) > 1 else "report.html"
    sample = len(sys.argv) > 2
    if sample:  # python build_demo.py report.html docs/demo-run1
        rep.OUT = Path(sys.argv[2])
    events, agents, total = parse_events(read_log())
    data = {
        "qa": QA_LONDON if "london" in report_src else (QA_SAMPLE if sample else QA),
        "handoff": HANDOFF,
        "done": DONE,
        "agents": [{"name": a, "colour": COLOURS[i % len(COLOURS)]} for i, a in enumerate(agents)],
        "events": events,
        "total": total,
        "replay_seconds": REPLAY_SECONDS,
        "report_src": report_src,
    }
    template = Path("demo_template.html").read_text(encoding="utf-8")
    page = template.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    name = "demo-london.html" if "london" in report_src else "demo.html"
    (rep.OUT / name).write_text(page, encoding="utf-8")
    print(f"Written {rep.OUT / name} ({len(agents)} agents, real run {total:.0f} s, report: {report_src})")


if __name__ == "__main__":
    main()
