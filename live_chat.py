"""Live chat with the Travel Swarm: a local web page that talks to the real agents.

Serves live_chat.html and relays each message to a Claude Managed Agents session
on the Travel Planner coordinator, streaming the swarm's events back to the page.
The session is kept between messages, so follow-up questions work.
Creates no agents: it reuses the ones from the pipeline.

Usage:
    python live_chat.py          # real swarm (needs .env, .coordinator_id, .environment_id)
    python live_chat.py --mock   # fake events, no API call (to test the page)
Then open http://localhost:8765
"""

import html
import json
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

try:
    import markdown as _md

    def render(text: str) -> str:
        # Python-Markdown needs a blank line before a list; the agents often omit it.
        text = re.sub(r"(?m)^(?!\s*$)(?!\s*(?:[-*] |\d+\. ))(.*)\n(?=\s*(?:[-*] |\d+\. ))", r"\1\n\n", text)
        return _md.markdown(text, extensions=["tables", "fenced_code"])
except ImportError:
    def render(text: str) -> str:
        return '<div style="white-space: pre-wrap">' + html.escape(text) + "</div>"

ROOT = Path(__file__).parent
PAGE = ROOT / "live_chat.html"
REQUEST = ROOT / "synthetic-data" / "demande-voyage.md"
PORT = int(os.environ.get("PORT", "8765"))
MOCK = "--mock" in sys.argv
SPECIALISTS = ["Logistics Specialist", "Lodging Specialist", "Activities Specialist", "Dining Specialist"]

client = None
coordinator_id = environment_id = None


def read_id(env_name: str, file_name: str) -> str:
    if os.environ.get(env_name):
        return os.environ[env_name].strip()
    path = ROOT / file_name
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    raise SystemExit(f"Missing {file_name} (or env {env_name}). Run the pipeline first, or use --mock.")


def real_turn(session_id, text):
    if not session_id:
        session = client.beta.sessions.create(
            agent=coordinator_id, environment_id=environment_id, title="Travel Swarm - live chat"
        )
        session_id = session.id
    yield {"type": "session", "id": session_id}
    with client.beta.sessions.events.stream(session_id) as stream:
        client.beta.sessions.events.send(
            session_id,
            events=[{"type": "user.message", "content": [{"type": "text", "text": text}]}],
        )
        for event in stream:
            t = event.type
            if t == "session.thread_created":
                yield {"type": "spawned", "agent": event.agent_name}
            elif t == "agent.thread_message_sent":
                yield {"type": "brief", "agent": event.to_agent_name}
            elif t == "agent.thread_message_received":
                yield {"type": "reply", "agent": event.from_agent_name}
            elif t == "agent.tool_use":
                yield {"type": "tool", "name": getattr(event, "name", "?")}
            elif t == "agent.message":
                out = "".join(b.text for b in event.content if getattr(b, "type", None) == "text")
                if out.strip():
                    yield {"type": "message", "html": render(out)}
            elif t == "session.status_idle":
                break
    yield {"type": "done"}


GO_WORDS = ("go", "plan", "launch", "yes")


def mock_turn(session_id, text):
    yield {"type": "session", "id": session_id or "mock-session"}
    time.sleep(1)
    if len(text) < 400 and not any(w in text.lower().split() for w in GO_WORDS):
        yield {"type": "message", "html": render(
            "(Mock answer, no agent called.) Happy to help! Who is travelling (number and ages), "
            "and where would you like to go? Say \"go\" when you want me to launch the specialists."
        )}
        yield {"type": "done"}
        return
    yield {"type": "message", "html": render("Got it. I'm briefing my four specialists **in parallel**.")}
    for name in SPECIALISTS:
        yield {"type": "spawned", "agent": name}
        yield {"type": "brief", "agent": name}
        time.sleep(0.2)
    for name in SPECIALISTS:
        time.sleep(1.2)
        yield {"type": "reply", "agent": name}
    yield {"type": "tool", "name": "write"}
    time.sleep(1)
    yield {"type": "message", "html": render(
        "# Mock itinerary\n\n| Day | Plan | Budget |\n|---|---|---|\n"
        "| 1 | Train Paris → Barcelona | EUR 420 |\n| 2 | Sagrada Família, Park Güell | EUR 310 |\n\n"
        f"_Mock mode: your message was {len(text)} characters long._"
    )}
    yield {"type": "done"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, "text/html; charset=utf-8", PAGE.read_bytes())
        elif self.path == "/mode":
            self._send(200, "application/json", json.dumps({"mock": MOCK}).encode())
        elif self.path == "/sample":
            self._send(200, "text/plain; charset=utf-8", REQUEST.read_bytes() if REQUEST.exists() else b"")
        else:
            self._send(404, "text/plain", b"not found")

    def do_POST(self):
        if self.path != "/chat":
            return self._send(404, "text/plain", b"not found")
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        text = (body.get("text") or "").strip()
        if not text:
            return self._send(400, "text/plain", b"empty message")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        turn = (mock_turn if MOCK else real_turn)(body.get("session_id"), text)
        try:
            for item in turn:
                self._event(item)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # show the error in the chat instead of hanging
            try:
                self._event({"type": "error", "message": f"{type(exc).__name__}: {exc}"})
                self._event({"type": "done"})
            except OSError:
                pass

    def _event(self, item):
        self.wfile.write(f"data: {json.dumps(item)}\n\n".encode("utf-8"))
        self.wfile.flush()

    def _send(self, code, ctype, data):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        pass


def main() -> None:
    global client, coordinator_id, environment_id
    if not MOCK:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise SystemExit("Set ANTHROPIC_API_KEY (in .env) before running, or use --mock.")
        from anthropic import Anthropic

        coordinator_id = read_id("COORDINATOR_ID", ".coordinator_id")
        environment_id = read_id("ENVIRONMENT_ID", ".environment_id")
        client = Anthropic()
    print(f"Travel Swarm live chat{' (MOCK)' if MOCK else ''}: http://localhost:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
