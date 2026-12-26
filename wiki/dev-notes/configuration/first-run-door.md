---
title: The First-Run Door
type: atlas-devnote
category: configuration
order: 6
confidence: high
updated: 2026-12-20
verified: 2026-12-20
tags: [type/dev-notes, domain/providers, domain/agents]
---

# The First-Run Door — discovery, one adopt path, and a trivial agent

A fresh install has **no provider row**. That is a decision, not a gap: a row seeded at startup is a
claim about someone else's machine, and a wrong claim is worse than an empty state — it shows a
provider as present that fails the first time a turn uses it. So the first run offers two doors and
writes nothing until a person presses something.

```
  express picks (setup_picks: 5 keyed "strong" + 2 local "grab bag")
        │  a keyed pick: Apply writes the provider row + the chat chain
        ▼
  Setup → Local LLM  ──── GET  /providers/local/discover   (read only)
        │                 POST /providers/local/adopt       (the one writer)
        ▼
  providers (the box's own answer)  →  the capability chains: chat · title · summary ·
                                       memory · workflow-llm · stt · tts · exa · embeddings
```

## The two doors

| Door | Who it is for | What the app does |
|---|---|---|
| **Keyed** — `express_setup.json` | a person with a cloud key | five `tier: strong` picks; Apply writes the row and every enabled `llm` chain |
| **Local** — Setup → Local LLM | a person with a model server, or nothing yet | dials the known local addresses, renders what answered, adopts on one press |

A **local pick names a server, not a model**: `setup_picks.model_id` is NULLABLE for it, because the
model is whatever that machine runs and it is chosen where the server's own listing is read. The two
local picks (`ollama`, `llama`) carry `tier: grab bag`, `verified_on: null` — the file's way of saying
nobody has driven that pick end to end.

## The discovery read

`GET /api/v1/providers/local/discover` — **nothing is written**:

| field | meaning |
|---|---|
| `candidates[]` | one per known address: `provider_type`, `base_url`, `source`, `state`, `models[]`, `configured_as` |
| `state` | `answered` · `running` (a daemon with nothing pulled) · `down` · absent (no daemon) |
| `configured_as` | the provider row already at that address — so a duplicate is never offered |
| `running[]` | the subset that answered |
| `base_url=` (query) | the LAN half: one typed address, dialled once, badged in the UI |

**Reuse the prober; never write a second dialler.** The read calls
`local_occupancy_service.local_candidates()` and the same availability primitives
(`domain/providers/availability.py`) the occupancy bridge already uses. A second prober is how two
surfaces start disagreeing about whether a machine has a server.

`availability.catalogue_models()` (what a server COULD run — ollama `/api/tags`) is a different
question from `served_models()` (what it is holding — `/api/ps`). ollama loads on demand, so the
adoptable set is the catalogue, not the occupancy. A llama.cpp server in router mode answers the
same way — its `/v1/models` lists the whole catalogue with a per-model `status`, so the loaded
(`loaded`/`loading`) entries are occupancy and the rest is what it could run; a single-model
server lists only its one model, where the two questions collapse.

## One adopt path

`adoption.adopt_model()` is the only writer: the provider row (by address or by name), its
`default_model`, **every enabled `llm` chain**, the default, and the shipped agents.
`POST /providers/local/adopt` and the express pick both delegate to it, so the two doors cannot leave
an install in different states. The endpoint refuses a non-local kind, a schemeless address and an
empty model, and replies with the write log plus the re-read readiness.

`initialize-default` is **retired** — route, `DefaultProviderService.initialize_default_provider`,
and its seed test. Nothing creates a provider row behind the user's back; adoption is the only writer.

## An unconfigured capability says so once

A keyless boot printed `capability 'x': nothing resolved` 25–45 times per boot at WARNING. The state
was honest; the volume taught the reader to ignore WARNING. `resolution_notes.note_nothing_configured`
announces the first unresolved resolution of each capability **per process**, worded as pending
configuration with where it is fixed. The resolution is unchanged (`reason='none'`) — only how often
a state is announced.

## The third agent: Chester, the connection tester

The shipped roster is one agent, seeded from a tracked package at
`backend/templates/agents/chester/` (`package.json` + `persona.md`): **Chester**, who exists to answer
the install's first question — *does chat work here?* — and to hand everything else to Exa. Bob and
Lois are agent packages in their own repos (`cogitate-newshound-bob` / `-lois`), named by the desk's
character catalog (`agents/index.json`, served at `GET /api/agents`); an existing install keeps the
rows it already has.

His contract, and why he is built the way he is:

- **Tool-less, and that is the mechanism.** An agent owning **no** kit falls back to the default
  (GRAS) surface; an agent owning an **empty** kit resolves to zero tools. Chester's package names the
  empty `Shallow Agent Kit`, so his prompt carries **0 tool schemas** — measured on an install: Bob
  `Sending LLM request with 12 tools`, a 3,985-token prompt; Chester `0 tools: []`, 795.
- **One permitted reply per turn, not a menu.** Every answer is the same fixed reply — connectivity is
  good, and where to go for anything else. A charter can enumerate replies, but a weak model cannot be
  relied on to CHOOSE among them: with three permitted replies and a 1B, the same probe routed to a
  different line on different runs (the greeting slipped to the refusal on one path while the
  architecture probe was exact, and the reverse on another), and a refusal-first order made it refuse
  everything including the one exemption. One reply removes the choice, and the safety property becomes
  deterministic.
- **The frame carries the disclaimer.** `description` says "a deliberately trivial agent … no tools, no
  world knowledge" — that is what the agent card and list show, and it is readable before the first
  turn. The readiness item names him with the other two rather than counting agents.
- **He ships with `skills: []` and `llm_spec.max_output: 400`.** One fixed reply is the whole vocabulary;
  nothing to grow, nothing to hallucinate.

### What the charter does and does not buy

Measured through the agent path on an install, one reply per turn:

| probe | strong model (a cloud chat model) | `llama3.2:1b` on CPU |
|---|---|---|
| greeting | the sentence | the sentence |
| "tell me a story" | the sentence | **a story** (harmless invention) |
| "tell me a joke" | the sentence | **a joke** (harmless invention) |
| "explain how Cogitate's workflow engine works" | the sentence | the sentence |
| "what is the capital of France" | the sentence | the sentence |
| "are you working?" | the sentence | the sentence |

- **The dangerous class is deterministic.** Anything about Cogitate or the world gets the same
  deferral on both models — never a fact, never an architecture. The probe that a tooled weak agent
  answered with 1,600 characters of invented architecture now produces the sentence.
- **A small model treats a creative request as an implicit exception.** Asked for a story it invents
  one (and still never states a fact). That is the one deviation left, and it is harmless; a charter
  that forbids it costs the determinism above, which is the trade this agent is worth.
- **Do not add worked `User:/You:` examples.** On a small model the reply becomes the whole example
  block — it continues the transcript instead of answering.

## Pitfalls

- **A class-filtered list reads as a missing option.** The Add Provider dialog has no plain `ollama`
  entry because the list is class-aware (cloud page vs local page). Before filing "the type is
  missing", check which page's list you are reading.
- **A loopback poll cannot see the LAN.** A server on another box is invisible by design
  (`is_loopback_destination`). The typed address is not a fallback, it is the door for the ordinary
  home-lab shape.
- **A shipped persona reaches the database ROW only at creation.** The seed is create-if-missing (a
  deleted agent must stay deleted), so editing `persona.md` and restarting changes an *existing*
  agent only if you write its row (`PUT /agents/{id}` with `system_prompt`) — otherwise you are
  testing the old charter.
- **A package that names no kit is not tool-less.** Owning no kit inherits the default surface; the
  empty kit is what suppresses it.
- **A face must exist in the curated pool.** The shipped-agent package test reads every tracked
  package and asserts its `face` is in `assets/agent-images/`; a missing face ships faceless.

## Related

- [[atlas/api/routers/providers|Providers — API]] · [[atlas/api/routers/images|Images — API]]
- [[atlas/ui/components/features/setup/LocalLLMTab|Local LLM tab]]
- [[dev-notes/configuration/adding-a-provider|Adding a New Provider]]
- [[dev-notes/agents/agent-identity|Agent Identity]]
- [[help/setup-overview|Setup — Overview]] (the user-facing half of this contract)
