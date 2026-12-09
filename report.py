"""Build outputs/report.html from the last run: agent timeline + itinerary.

Usage:
    python report.py        # then open outputs/report.html
"""

import html
import re
from pathlib import Path

import markdown

OUT = Path("outputs")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
EVENT = re.compile(r"\[\s*([\d.]+)s\]\s+(\+ spawned|> running|-> brief|<- reply)\s+(?:to |from )?(.+)$")
COLOURS = ["#0ea5e9", "#f59e0b", "#d946ef", "#22c55e", "#6366f1", "#ef4444"]


def read_log() -> str:
    raw = (OUT / "run.log").read_bytes()
    text = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8", "replace")
    return ANSI.sub("", text)


def timeline(log: str) -> tuple[str, float]:
    spans: dict[str, list[float]] = {}
    total = 0.0
    for line in log.splitlines():
        m = EVENT.search(line)
        if not m:
            continue
        t, kind, name = float(m.group(1)), m.group(2), m.group(3).strip()
        total = max(total, t)
        span = spans.setdefault(name, [t, t])
        span[0], span[1] = min(span[0], t), max(span[1], t)
    finished = re.search(r"\[\s*([\d.]+)s\]\s+swarm finished", log)
    if finished:
        total = float(finished.group(1))
    total = total or 1.0
    if spans:  # the coordinator (first agent seen) works until the swarm finishes
        first = next(iter(spans))
        spans[first][1] = total
    rows = []
    for i, (name, (start, end)) in enumerate(spans.items()):
        left, width = 100 * start / total, max(100 * (end - start) / total, 1.5)
        rows.append(
            f'<div class="row"><div class="name">{html.escape(name)}</div><div class="track">'
            f'<div class="bar" style="left:{left:.1f}%;width:{width:.1f}%;background:{COLOURS[i % len(COLOURS)]}">'
            f"{end - start:.0f}s</div></div></div>"
        )
    return "\n".join(rows), total


def itinerary() -> str:
    for name in ("itinerary.md", "coordinator-transcript.md"):
        p = OUT / name
        if p.exists() and p.read_text(encoding="utf-8").strip():
            return markdown.markdown(p.read_text(encoding="utf-8"), extensions=["tables"])
    return "<p>No itinerary found.</p>"


def main() -> None:
    rows, total = timeline(read_log())
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Travel Swarm</title>
<style>
body{{font-family:Segoe UI,system-ui,sans-serif;margin:0;background:#f8fafc;color:#0f172a}}
header{{background:linear-gradient(120deg,#0f172a,#1e3a8a);color:#fff;padding:32px 48px}}
header h1{{margin:0;font-size:32px}} header p{{margin:6px 0 0;opacity:.8}}
main{{max-width:1000px;margin:0 auto;padding:24px 48px}}
section{{background:#fff;border-radius:12px;box-shadow:0 1px 3px #0002;padding:24px;margin-bottom:24px}}
h2{{margin-top:0}} .row{{display:flex;align-items:center;margin:8px 0}}
.name{{width:200px;font-weight:600;font-size:14px}} .track{{flex:1;position:relative;height:26px;background:#f1f5f9;border-radius:6px}}
.bar{{position:absolute;top:0;height:26px;border-radius:6px;color:#fff;font-size:12px;line-height:26px;padding-left:8px;box-sizing:border-box}}
table{{border-collapse:collapse;width:100%}} td,th{{border:1px solid #e2e8f0;padding:6px 10px;text-align:left}} th{{background:#f1f5f9}}
</style></head><body>
<header><h1>Travel Swarm</h1><p>1 orchestrator + 4 specialists (logistics, lodging, activities, dining) on Claude Managed Agents · {total:.0f} s</p></header>
<main>
<section><h2>The swarm at work</h2>{rows}</section>
<section><h2>Itinerary</h2>{itinerary()}</section>
</main></body></html>"""
    (OUT / "report.html").write_text(page, encoding="utf-8")
    print(f"Written {OUT / 'report.html'}")


if __name__ == "__main__":
    main()
