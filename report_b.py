"""Render the real itinerary (outputs/itinerary.md) in the visual style of B's report template.

Nothing is invented: the content is the coordinator's itinerary as written by the swarm;
only the styling (ivory page, Figtree, red band, cards) comes from B's design.

Usage:
    python report_b.py      # writes outputs/report-b.html
"""

import json
import re

import markdown

from report import OUT, read_log, timeline

CSS = """
:root{--bg:#faf7f1;--ink:#18171b;--mut:#5f5a52;--card:#fff;--edge:#e5ddcf;--soft:#f2ece1;--red:#c8102e}
*{box-sizing:border-box}html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:16px/1.6 Figtree,system-ui,sans-serif}
.band{padding:clamp(24px,3.5vw,44px) max(5vw,16px)}.wrap{max-width:1100px;margin:0 auto}
.top{border-top:8px solid var(--red)}
h1{font-size:clamp(30px,4vw,46px);font-weight:800;line-height:1.1;letter-spacing:-.02em;margin:0;max-width:26ch}
.lede{margin-top:12px;color:var(--mut);font-size:17px}
.sw{margin-top:22px;background:var(--card);border:1px solid var(--edge);border-radius:14px;padding:16px 18px}
.sw h2{font-size:18px;margin:0 0 6px;font-weight:800}
.row{display:flex;align-items:center;margin:6px 0}.name{width:190px;font-weight:600;font-size:14px}
.track{flex:1;position:relative;height:22px;background:var(--soft);border-radius:6px}
.bar{position:absolute;top:0;height:22px;border-radius:6px;color:#fff;font-size:12px;line-height:22px;padding-left:8px;box-sizing:border-box}
.grid{display:grid;gap:18px}
.card{background:var(--card);border:1px solid var(--edge);border-radius:14px;padding:20px 22px}
.card h2{font-size:clamp(21px,2.4vw,27px);font-weight:800;margin:0 0 10px;letter-spacing:-.01em}
.card h3{font-size:18px;font-weight:800;margin:16px 0 6px}
.card blockquote{margin:10px 0;background:var(--soft);border-radius:8px;padding:8px 12px;color:var(--ink)}
.card table{border-collapse:collapse;width:100%;font-size:15px;margin:8px 0}
.card th{text-align:left;color:var(--mut);font-weight:600;border-bottom:1.5px solid var(--ink);padding:6px 10px 6px 0}
.card td{border-bottom:1px solid var(--edge);padding:7px 10px 7px 0;vertical-align:top}
.card strong{font-weight:800}.card li{margin:3px 0}
footer{color:var(--mut);font-size:14px}
.top{background:linear-gradient(180deg,#fff, var(--bg))}
.lede{background:var(--card);border:1px solid var(--edge);border-radius:14px;padding:14px 18px;margin-top:18px;font-size:16px;color:var(--ink)}
.lede p{margin:6px 0}
.card{border-left:6px solid var(--red);box-shadow:0 2px 10px #0000000d}
.card h2{display:flex;align-items:center;gap:10px}
.card:nth-child(3n+2){border-left-color:#1f49c7}.card:nth-child(3n+3){border-left-color:#8f5c00}
.card tr:nth-child(even) td{background:var(--soft)}
.card td:first-child{font-weight:600}
.card blockquote{border-left:4px solid var(--red)}
.card ul{padding-left:20px}
.sw{margin:0 auto;max-width:1100px}
.lbl{font:600 12px Figtree,sans-serif;background:#fff;border:0;box-shadow:0 1px 4px #0003}
.kick{font-size:13px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:var(--red);margin-bottom:10px}
"""


# Known Barcelona places: a marker is shown only if the itinerary mentions it.
POIS = [
    ("Sagrada Família", 41.4036, 2.1744, ["sagrada"]),
    ("Park Güell", 41.4145, 2.1527, ["park güell", "park guell"]),
    ("Casa Batlló", 41.3917, 2.1650, ["batll"]),
    ("La Pedrera (Casa Milà)", 41.3954, 2.1620, ["pedrera", "casa mil"]),
    ("Camp Nou", 41.3809, 2.1228, ["camp nou"]),
    ("Picasso Museum", 41.3852, 2.1810, ["picasso"]),
    ("Fundació Joan Miró", 41.3685, 2.1599, ["miró", "miro"]),
    ("La Boqueria", 41.3817, 2.1716, ["boqueria"]),
    ("Barceloneta beach", 41.3784, 2.1925, ["barceloneta"]),
    ("Aquarium", 41.3769, 2.1838, ["aquarium", "aquàrium"]),
    ("CosmoCaixa", 41.4133, 2.1316, ["cosmocaixa"]),
    ("Montjuïc cable car", 41.3717, 2.1665, ["telef", "cable car"]),
    ("Barcelona Sants station", 41.3792, 2.1400, ["sants"]),
    ("Parc de la Ciutadella", 41.3881, 2.1874, ["ciutadella"]),
    ("Barcelona Zoo", 41.3869, 2.1883, ["zoo"]),
    ("Tibidabo", 41.4225, 2.1186, ["tibidabo"]),
    ("Fira de Santa Llúcia (Christmas market)", 41.3839, 2.1765, ["santa llúcia", "santa llucia"]),
    ("Las Golondrinas boats", 41.3752, 2.1778, ["golondrinas"]),
]


def map_card(md: str) -> str:
    low = md.lower()
    pts = [[n, la, lo] for n, la, lo, keys in POIS if any(k in low for k in keys)]
    if not pts:
        return ""
    return (
        '<section class="card"><h2>Map of the trip</h2><div id="map" style="height:430px;border-radius:10px"></div>'
        f'<p style="color:var(--mut);font-size:14px">{len(pts)} places mentioned in the itinerary.</p></section>'
        '<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script><script>'
        f"const P={json.dumps(pts, ensure_ascii=False)};"
        "const m=L.map('map',{scrollWheelZoom:false});"
        "L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'&copy; OpenStreetMap'}).addTo(m);"
        "const g=P.map(p=>L.circleMarker([p[1],p[2]],{radius:9,color:'#c8102e',fillColor:'#c8102e',fillOpacity:.8}).bindTooltip(p[0],{permanent:true,direction:'right',className:'lbl'}).addTo(m));"
        "m.fitBounds(L.featureGroup(g).getBounds().pad(0.15));</script>"
    )


def main() -> None:
    md = (OUT / "itinerary.md").read_text(encoding="utf-8")
    title, _, body = md.partition("\n")
    title = title.lstrip("# ").strip()
    intro, *sections = re.split(r"(?m)^## ", body)
    cards = "".join(
        f'<section class="card">{markdown.markdown("## " + s, extensions=["tables"])}</section>' for s in sections
    )
    rows, total = timeline(read_log())
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;600;800&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>
<header class="band top"><div class="wrap">
<div class="kick">Travel Swarm itinerary</div>
<h1>{title}</h1>
<div class="lede">{markdown.markdown(intro.strip(), extensions=["tables"])}</div>
</div></header>
<main class="band" style="padding-top:8px"><div class="wrap grid">{map_card(md)}{cards}</div></main>
<section class="band" style="padding-top:0"><div class="sw"><h2>How the swarm worked: 1 orchestrator + 4 specialists, {total:.0f} s</h2>{rows}</div></section>
<footer class="band"><div class="wrap">Generated by the Travel Swarm (1 orchestrator + 4 specialists on Claude Managed Agents). Prices and opening times are estimates: check official sites before booking.</div></footer>
</body></html>"""
    (OUT / "report-b.html").write_text(page, encoding="utf-8")
    print(f"Written {OUT / 'report-b.html'} ({len(sections)} sections)")


if __name__ == "__main__":
    main()
