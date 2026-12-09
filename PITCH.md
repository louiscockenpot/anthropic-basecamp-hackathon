# Pitch: Travel Swarm (3 minutes)

## 1. The problem (30 s)

Planning 5 days as a family means 4 jobs at once: transport, lodging, visits and meals. Each depends
on the others (the hotel's neighbourhood changes the journeys, a strike changes the schedule, an
allergy changes the restaurants). Today parents do this alone across ten browser tabs, and one piece
of bad news breaks everything.

## 2. The architecture (45 s)

One orchestrator and 4 specialists on Claude Managed Agents, each with its own domain skill and web
search.

```
                     Travel request (the Martin family)
                                   │
                      ┌────────────▼────────────┐
                      │  Travel Planner (Opus)  │  decides, budget, decision log
                      └──┬──────┬──────┬──────┬─┘
            briefs in    │      │      │      │     parallel
       ┌─────────────────┘      │      │      └──────────────────┐
┌──────▼──────┐  ┌──────────────▼┐  ┌──▼─────────────┐  ┌───────▼──────┐
│ Logistics   │  │ Lodging       │  │ Activities     │  │ Dining       │
│ train, bus, │  │ neighbourhood,│  │ adults,        │  │ allergies,   │
│ strikes,    │  │ budget/night, │  │ children,      │  │ children's   │
│ weather     │  │ licence       │  │ local pitfalls │  │ schedule     │
└─────────────┘  └───────────────┘  └────────────────┘  └──────────────┘
 logistics-       lodging-guide      activities-guide    dining-guide
 playbook
```

Three design choices:

- **The specialists do not see the conversation.** The orchestrator writes a complete brief for each
  one: that is what makes parallel work reliable.
- **The business rules live in skills**, not in prompts: a travel expert can change them without
  touching the code.
- **The orchestrator decides before delegating** (budget envelopes, target neighbourhood), then keeps a
  decision log: the result is traceable.

## 3. The demo (60 s)

Show the live event stream:

1. The orchestrator reads the request: 2 adults, 2 children aged 6 and 9, Paris → Barcelona,
   19 to 23 December 2026, EUR 3,500, a peanut allergy.
2. **4 threads open at the same time**: this is the moment to show.
3. Logistics searches the real news: strikes, weather, events on the travel dates.
4. The replies come back, the orchestrator makes the calls and produces the itinerary.

Fallback: if the live run is too long, show the saved output in `outputs/`.

## 4. The result (30 s)

To fill in after A's run:

- Day-by-day itinerary: [number] days, estimated budget EUR [X] against EUR 3,500 planned.
- News alert found: [real example from logistics].
- Most useful plan B: [example].
- An orchestrator decision to quote: [example from the decision log].

## 5. What's next (15 s)

- A real dialogue with the traveller instead of a request frozen in a file.
- Real bookings through partner APIs (rail, hotels, restaurants), with human approval.
- News monitoring until departure, with an alert and a plan B if a strike is announced.
- The same pattern for other domains: business travel, offsites, events.
