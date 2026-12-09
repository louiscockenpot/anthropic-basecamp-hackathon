"""
Run the Travel Swarm against the synthetic travel request.

Inlines the RFP + past-wins + product-overview into the user message (simpler
than Files API for hackathon-scale content). Streams events as they come in so
you can watch the parallel thread fan-out — this is the demo, narrate it live.

Saves the final transcript to outputs/.

Usage:
    python run_deal_desk.py
"""

import os
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()


import time

from swarm_config import SAMPLE_REQUEST, TRAVEL_REQUEST

os.system("")  # enable ANSI colours in the Windows console
COLOURS = ["[96m", "[93m", "[95m", "[92m", "[94m", "[91m"]
RESET, BOLD, DIM = "[0m", "[1m", "[2m"
_agent_colour: dict[str, str] = {}
START = time.monotonic()


def tag(name: str) -> str:
    colour = _agent_colour.setdefault(name, COLOURS[len(_agent_colour) % len(COLOURS)])
    return f"{colour}{BOLD}{name}{RESET}"


def clock() -> str:
    return f"{DIM}[{time.monotonic() - START:6.1f}s]{RESET}"

RFP_PATH = Path(TRAVEL_REQUEST)
SUPPORTING_FILES: list[Path] = []
OUTPUT_DIR = Path("outputs")


def load_inputs_as_context() -> str:
    blocks = []
    for path in [RFP_PATH, *SUPPORTING_FILES]:
        if not path.exists():
            print(f"  WARNING: {path} missing — skipping")
            continue
        print(f"  including {path.name}")
        blocks.append(f"=====  DOCUMENT: {path.name}  =====\n{path.read_text(encoding='utf-8')}")
    if not blocks:
        print("  WARNING: using the sample travel request from swarm_config.py")
        blocks.append(f"=====  DOCUMENT: travel request  =====\n{SAMPLE_REQUEST}")
    return "\n\n".join(blocks)


def main() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("Set ANTHROPIC_API_KEY before running.")

    if not Path(".coordinator_id").exists() or not Path(".environment_id").exists():
        raise SystemExit(
            "Missing .coordinator_id or .environment_id. Run "
            "create_specialists.py, upload_skills.py, then create_coordinator.py first."
        )

    coordinator_id = Path(".coordinator_id").read_text().strip()
    environment_id = Path(".environment_id").read_text().strip()

    client = Anthropic()

    print("Loading RFP + supporting docs...")
    context = load_inputs_as_context()

    print(f"\nStarting session against coordinator {coordinator_id}...")
    session = client.beta.sessions.create(
        agent=coordinator_id,
        environment_id=environment_id,
        title="Travel Swarm - itinerary",
    )
    Path(".last_session_id").write_text(session.id)

    user_message = (
        "A new travel request has just arrived. Plan this trip:\n"
        "1. Read the request yourself and note travellers, dates, budget and tastes.\n"
        "2. Delegate to your four specialists in parallel (logistics, lodging, "
        "activities, dining), each with a short self-contained brief.\n"
        "3. Keep track of the decisions and synthesise their replies.\n"
        "4. Write the final day-by-day itinerary (transport, lodging, activities, "
        "meals, estimated budget, plan B for disruptions) as a markdown document. "
        "Save it as itinerary.md in the working directory and also print it in "
        "your final message.\n\n"
        "Specialists have their own skills attached. Move fast.\n\n"
        f"{context}"
    )

    # Stream the events — this is the demo. Watch for parallel thread spawns.
    print("\n=== EVENT STREAM (this is the demo) ===\n")
    final_text_parts: list[str] = []

    with client.beta.sessions.events.stream(session.id) as stream:
        client.beta.sessions.events.send(
            session.id,
            events=[
                {
                    "type": "user.message",
                    "content": [{"type": "text", "text": user_message}],
                }
            ],
        )
        for event in stream:
            t = event.type
            if t == "session.thread_created":
                print(f"{clock()}  + spawned   {tag(event.agent_name)}", flush=True)
            elif t == "session.thread_status_running":
                name = getattr(event, "agent_name", "?")
                print(f"{clock()}  > running   {tag(name)}", flush=True)
            elif t == "agent.thread_message_received":
                print(f"{clock()}  <- reply    from {tag(event.from_agent_name)}", flush=True)
            elif t == "agent.thread_message_sent":
                print(f"{clock()}  -> brief    to {tag(event.to_agent_name)}", flush=True)
            elif t == "agent.message":
                for block in event.content:
                    if getattr(block, "type", None) == "text":
                        final_text_parts.append(block.text)
                        print(block.text, end="", flush=True)
            elif t == "agent.tool_use":
                print(f"\n{clock()}  {DIM}tool: {getattr(event, 'name', '?')}{RESET}", flush=True)
            elif t == "session.status_idle":
                print(f"\n\n{clock()}  {BOLD}swarm finished{RESET}")
                break

    OUTPUT_DIR.mkdir(exist_ok=True)
    transcript_path = OUTPUT_DIR / "coordinator-transcript.md"
    transcript_path.write_text("".join(final_text_parts), encoding="utf-8")
    print(f"\nCoordinator transcript saved to {transcript_path}")

    # Pull every file the agents produced in the container
    print("\nDownloading deliverables from the session container...")
    file_count = 0
    try:
        files = client.beta.files.list(
            scope_id=session.id,
            betas=["managed-agents-2026-04-01"],
        )
        for f in files.data:
            out_path = OUTPUT_DIR / f.filename
            print(f"  {f.filename}  ->  {out_path}")
            content = client.beta.files.download(f.id)
            content.write_to_file(str(out_path))
            file_count += 1
    except Exception as exc:  # demo must not crash after the swarm finished
        print(f"  (could not download files: {exc})")

    if file_count == 0:
        print("  (no files found — agents may have produced text-only output)")
    else:
        print(f"\nDownloaded {file_count} file(s) to {OUTPUT_DIR}/")

    print(f"\nView the full session (including all sub-agent threads) at:")
    print(f"  https://platform.claude.com/sessions/{session.id}")


if __name__ == "__main__":
    main()
