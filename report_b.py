"""Render the real itinerary (outputs/itinerary.md) as the Travel Swarm report.

Nothing is invented: every text comes from the coordinator's itinerary, the travel
request and the run log. This module only parses them into blocks and lays them out.

Usage:
    python report_b.py      # writes outputs/report-b.html (report only)
    python build_demo.py    # full demo: chat, departures board, then this report
"""

import html
import json
import re
from pathlib import Path

import markdown

from report import ANSI, OUT, read_log

REQUEST = Path("synthetic-data/demande-voyage.md")
TEMPLATE = Path("demo_template.html")
EVENT = re.compile(r"\[\s*([\d.]+)s\]\s+(\+ spawned|> running|-> brief|<- reply|swarm finished)\s*(?:to |from )?(.*)$")
IATA = {"paris": "PAR", "barcelona": "BCN", "london": "LON", "rome": "ROM", "madrid": "MAD", "lisbon": "LIS",
        "berlin": "BER", "amsterdam": "AMS", "brussels": "BRU", "milan": "MIL", "vienna": "VIE"}
ICONS = {"transport": "🚆", "lodging": "🏠", "morning": "☀️", "lunch": "🥪", "afternoon": "🎟️",
         "snack": "☕", "dinner": "🌙", "evening": "✨", "breakfast": "🥐"}
AGENT_KEYS = ["planner", "logistics", "lodging", "activities", "dining"]

# Known Barcelona places: a marker is shown only if the itinerary mentions it.
POIS = [
    ("Sagrada Família", 41.4036, 2.1744, ["sagrada"]),
    ("Park Güell", 41.4145, 2.1527, ["park güell", "park guell"]),
    ("Casa Batlló", 41.3917, 2.1650, ["batll"]),
    ("La Pedrera", 41.3954, 2.1620, ["pedrera", "casa mil"]),
    ("Spotify Camp Nou", 41.3809, 2.1228, ["camp nou", "barça immersive", "barca immersive"]),
    ("Museu Picasso", 41.3852, 2.1810, ["picasso"]),
    ("Fundació Miró", 41.3685, 2.1599, ["miró", "miro"]),
    ("La Boqueria", 41.3817, 2.1716, ["boqueria"]),
    ("Barceloneta", 41.3784, 2.1925, ["barceloneta"]),
    ("L'Aquàrium", 41.3769, 2.1838, ["aquarium", "aquàrium"]),
    ("CosmoCaixa", 41.4133, 2.1316, ["cosmocaixa"]),
    ("Montjuïc cable car", 41.3717, 2.1665, ["montjuïc cable", "montjuic cable", "telef"]),
    ("Barcelona Sants", 41.3792, 2.1400, ["sants"]),
    ("Parc de la Ciutadella", 41.3881, 2.1874, ["ciutadella"]),
    ("Tibidabo", 41.4225, 2.1186, ["tibidabo"]),
    ("Fira de Santa Llúcia", 41.3839, 2.1765, ["santa llúcia", "santa llucia"]),
    ("Glug", 41.3904, 2.1517, ["glug"]),
]


def inline(text: str) -> str:
    out = markdown.markdown(text.strip())
    return re.sub(r"^<p>(.*)</p>$", r"\1", out, flags=re.S)


def table_rows(block: str) -> list[list[str]]:
    rows = []
    for line in block.splitlines():
        line = line.strip()
        if not line.startswith("|") or re.fullmatch(r"\|[\s:|-]+\|?", line):
            continue
        rows.append([c.strip() for c in line.strip("|").split("|")])
    return rows[1:]  # drop the header row


def number(cell: str) -> float | None:
    m = re.search(r"\d[\d,]*(?:\.\d+)?", cell.replace("−", "-"))
    return float(m.group().replace(",", "")) if m else None


def agent_badges(text: str) -> str:
    low = text.lower()
    found = [k for k in AGENT_KEYS if k in low]
    return "".join(f'<span class="badge a-{k}">{k.title()}</span>' for k in found) or f'<span class="badge">{html.escape(text)}</span>'


def section_summary(body: str) -> str:
    items = [l[2:] for l in body.splitlines() if l.startswith("- ")]
    cards = "".join(f'<div class="glass sum reveal"><span class="idx">0{i}</span><p>{inline(t)}</p></div>'
                    for i, t in enumerate(items, 1))
    return f'<div class="sum-grid">{cards}</div>'


def section_decisions(body: str) -> str:
    cards = []
    for row in table_rows(body):
        if len(row) < 4:
            continue
        n, decision, reason, source = row[:4]
        cards.append(f'<div class="glass dec reveal"><div class="dec-top"><span class="num">#{html.escape(n)}</span>'
                     f'<div class="badges">{agent_badges(source)}</div></div><h4>{inline(decision)}</h4>'
                     f'<p>{inline(reason)}</p></div>')
    return f'<div class="dec-grid">{"".join(cards)}</div>'


def section_days(body: str) -> str:
    days = []
    for chunk in re.split(r"(?m)^### ", body)[1:]:
        head, _, rest = chunk.partition("\n")
        date, _, theme = head.partition(":")
        parts = date.split()
        dow, dnum, month = (parts + ["", "", ""])[:3]
        rows, budget, notes = [], "", []
        for line in rest.splitlines():
            m = re.match(r"- \*\*(.+?)\*\*\s*(.*)", line.strip())
            if not m:
                if line.strip():
                    notes.append(line.strip())
                continue
            bold, tail = m.groups()
            label, _, bold_rest = bold.partition(":")
            if label.lower().startswith("day budget"):
                budget = f'<div class="day-budget"><b>{inline(bold_rest)}</b><span>{inline(tail)}</span></div>'
                continue
            icon = ICONS.get(label.lower().split()[0], "•")
            text = (f"<strong>{inline(bold_rest)}</strong> " if bold_rest.strip() else "") + inline(tail)
            rows.append(f'<li><span class="ico">{icon}</span><div><span class="lbl">{html.escape(label)}</span>'
                        f'<p>{text}</p></div></li>')
        note = "".join(f"<p class='note'>{inline(n)}</p>" for n in notes)
        days.append(f'<article class="day reveal"><div class="stamp"><span>{html.escape(dow[:3].upper())}</span>'
                    f'<b>{html.escape(dnum)}</b><span>{html.escape(month[:3].upper())}</span></div>'
                    f'<div class="day-body glass"><h3>{html.escape(theme.strip())}</h3>{note}<ul>{"".join(rows)}</ul>{budget}</div></article>')
    return f'<div class="days">{"".join(days)}</div>'


def section_budget(body: str) -> str:
    rows, total = [], ""
    for row in table_rows(body):
        if len(row) < 3:
            continue
        cat, env, est = row[0], row[1], row[2]
        status = row[4] if len(row) > 4 else ""
        if "total" in cat.lower():
            total = f'<div class="bud-total glass"><div><span>Envelope</span><b>EUR {inline(env)}</b></div><div><span>Estimated</span><b>EUR {inline(est)}</b></div><p>{inline(status)}</p></div>'
            continue
        e, s = number(env) or 0, number(est) or 0
        pct = min(100, s / e * 100) if e else 0
        rows.append(f'<div class="bud-row reveal"><div class="bud-head"><span>{inline(cat)}</span><b>{inline(est)} <small>/ {inline(env)}</small></b></div>'
                    f'<div class="bud-bar"><i style="--w:{pct:.0f}%"></i></div>{f"<small class=mut>{inline(status)}</small>" if status else ""}</div>')
    return f'<div class="bud-wrap"><div class="glass bud-list">{"".join(rows)}</div>{total}</div>'


def section_plans(body: str) -> str:
    cards = []
    for row in table_rows(body):
        if len(row) < 3:
            continue
        risk, trigger, alt = row[:3]
        cost = row[3] if len(row) > 3 else ""
        cards.append(f'<div class="glass plan reveal"><h4>⚠️ {inline(risk)}</h4><p class="mut small">{inline(trigger)}</p>'
                     f'<p>→ {inline(alt)}</p>{f"<span class=pill>{inline(cost)}</span>" if cost else ""}</div>')
    return f'<div class="plan-grid">{"".join(cards)}</div>'


def section_pitfalls(body: str) -> str:
    items: list[list[str]] = []
    for line in body.splitlines():
        if re.match(r"^\d+\.\s", line):
            items.append([re.sub(r"^\d+\.\s", "", line)])
        elif line.strip().startswith("- ") and items:
            items[-1].append(line.strip()[2:])
    cards = []
    for i, it in enumerate(items, 1):
        extra = "".join(f'<p class="quote">{inline(x)}</p>' for x in it[1:])
        cards.append(f'<div class="glass pit reveal"><span class="idx">{i:02d}</span><p>{inline(it[0])}</p>{extra}</div>')
    return f'<div class="pit-grid">{"".join(cards)}</div>'


def section_book(body: str) -> tuple[str, str]:
    rows = []
    for row in table_rows(body):
        if len(row) < 4:
            continue
        n, what, where, deadline = row[:4]
        urgent = " urgent" if "**" in deadline else ""
        rows.append(f'<label class="chk reveal{urgent}"><input type="checkbox"><span class="box"></span>'
                    f'<div><p>{inline(what)}</p><small>{inline(where)}</small></div><em>{inline(deadline)}</em></label>')
    src = next((l for l in body.splitlines() if l.strip().startswith("*Sources")), "")
    return f'<div class="glass book">{"".join(rows)}</div>', inline(src)


RENDERERS = [("summary", section_summary), ("decision", section_decisions), ("day-by-day", section_days),
             ("budget", section_budget), ("plans b", section_plans), ("pitfall", section_pitfalls)]
EYEBROWS = {"summary": "At a glance", "decision": "How the agents decided", "day-by-day": "Day by day",
            "budget": "Money", "plans b": "If things go wrong", "pitfall": "Local expert", "book": "Before you go"}


def agent_spans(log: str) -> tuple[list[dict], float]:
    spans: dict[str, list[float]] = {}
    total = 0.0
    for line in ANSI.sub("", log).splitlines():
        m = EVENT.search(line)
        if not m:
            continue
        t, kind, name = float(m.group(1)), m.group(2), m.group(3).strip()
        total = max(total, t)
        if kind == "swarm finished" or not name:
            continue
        s = spans.setdefault(name, [t, t])
        s[0], s[1] = min(s[0], t), max(s[1], t)
    total = total or 1.0
    out = []
    for i, (name, (a, b)) in enumerate(spans.items()):
        out.append({"name": name, "start": a, "end": total if i == 0 else b,
                    "key": next((k for k in AGENT_KEYS if k in name.lower()), "planner")})
    return out, total


def trip_facts(md: str) -> dict:
    title = md.partition("\n")[0].lstrip("# ").strip()
    req = REQUEST.read_text(encoding="utf-8") if REQUEST.exists() else ""
    origin = (re.search(r"From:\s*([^\(\n,.]+)", req) or [None, "Paris"])[1].strip()
    dest = (re.search(r"To:\s*([^\(\n,.]+)", req) or [None, title.split()[0]])[1].strip()
    trav = re.search(r"Travellers:\s*(.+?)\.\s*Budget", md, re.S)
    names = re.findall(r"([A-ZÀ-Ý][a-zà-ÿ]+) \(", trav.group(1)) if trav else []
    return {
        "title": title,
        "origin": origin, "dest": dest,
        "o_code": IATA.get(origin.lower(), origin[:3].upper()), "d_code": IATA.get(dest.lower(), dest[:3].upper()),
        "dates": title.split(", ", 1)[1] if ", " in title else "",
        "names": names,
        "budget": (re.search(r"Budget:\s*EUR\s*([\d,]+)", md) or [None, "?"])[1],
        "estimate": (re.search(r"Estimated total: about EUR\s*([\d,]+)", md) or [None, "?"])[1],
        "unspent": (re.search(r"about EUR\s*([\d,]+) of the EUR", md) or [None, ""])[1],
    }


def render() -> tuple[str, dict]:
    md = (OUT / "itinerary.md").read_text(encoding="utf-8")
    f = trip_facts(md)
    spans, total = agent_spans(read_log())
    low = md.lower()
    pois = [[n, la, lo] for n, la, lo, keys in POIS if any(k in low for k in keys)]

    blocks, sources = [], ""
    for chunk in re.split(r"(?m)^## ", md)[1:]:
        head, _, body = chunk.partition("\n")
        name = re.sub(r"^\d+\.\s*", "", head).strip()
        key = next((k for k in EYEBROWS if k in name.lower()), None)
        if key == "book":
            inner, sources = section_book(body)
        else:
            fn = next((fn for k, fn in RENDERERS if k in name.lower()), None)
            inner = fn(body) if fn else f'<div class="glass prose">{markdown.markdown(body, extensions=["tables"])}</div>'
        eyebrow = EYEBROWS.get(key, "")
        blocks.append(f'<section class="block"><div class="block-head reveal"><span class="eyebrow">{eyebrow}</span>'
                      f'<h2>{html.escape(name)}</h2></div>{inner}</section>')
        if key == "summary" and pois:
            blocks.append('<section class="block"><div class="block-head reveal"><span class="eyebrow">Where you will be</span>'
                          f'<h2>The map</h2></div><div class="glass map-card reveal"><div id="map"></div>'
                          f'<p class="mut small">{len(pois)} places from the itinerary.</p></div></section>')

    names = " · ".join(f["names"]) or "—"
    log_rows = "".join(
        f'<div class="fl-row"><span class="fl-name"><i class="dot a-{s["key"]}"></i>{html.escape(s["name"])}</span>'
        f'<div class="fl-track"><i class="a-{s["key"]}" style="left:{s["start"] / total * 100:.1f}%;width:{max((s["end"] - s["start"]) / total * 100, 2):.1f}%"></i></div>'
        f'<span class="fl-t">{s["end"] - s["start"]:.0f} s</span></div>' for s in spans)
    under = f'<span class="pill green">EUR {f["unspent"]} under budget</span>' if f["unspent"] else ""
    report = f"""
<section class="r-hero">
  <span class="eyebrow">Your trip is ready</span>
  <h1 class="dest">{html.escape(f["dest"])}</h1>
  <p class="r-sub">{html.escape(f["title"])}</p>
  <div class="pass reveal">
    <div class="pass-main">
      <div class="pass-route">
        <div><span class="mut">FROM</span><b>{f["o_code"]}</b><span>{html.escape(f["origin"])}</span></div>
        <div class="pass-line"><span>✈</span></div>
        <div><span class="mut">TO</span><b>{f["d_code"]}</b><span>{html.escape(f["dest"])}</span></div>
      </div>
      <div class="pass-fields">
        <div><span class="mut">DATES</span><p>{html.escape(f["dates"])}</p></div>
        <div><span class="mut">PASSENGERS</span><p>{html.escape(names)}</p></div>
        <div><span class="mut">BUDGET</span><p>EUR {f["budget"]}</p></div>
        <div><span class="mut">ESTIMATED</span><p>EUR {f["estimate"]} {under}</p></div>
      </div>
    </div>
    <div class="pass-stub"><span class="mut">PLANNED BY</span><b>5 AGENTS</b><span>{total:.0f} s</span><div class="barcode"></div></div>
  </div>
</section>
{"".join(blocks)}
<section class="block">
  <div class="block-head reveal"><span class="eyebrow">Behind the scenes</span><h2>Flight log of the swarm</h2></div>
  <div class="glass flightlog reveal">{log_rows}
    <p class="mut small">1 orchestrator + 4 specialists on Claude Managed Agents. Real run, {total:.0f} s from request to itinerary.</p>
  </div>
  <p class="sources">{sources}</p>
</section>"""
    return report, {"pois": pois, "o_code": f["o_code"], "d_code": f["d_code"], "total": total}


def write_page(path: Path, data: dict, report: str) -> None:
    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("<!--REPORT-->", report)
    path.write_text(page, encoding="utf-8")


def main() -> None:
    report, extra = render()
    write_page(OUT / "report-b.html", {"mode": "report", **extra}, report)
    print(f"Written {OUT / 'report-b.html'}")


if __name__ == "__main__":
    main()
