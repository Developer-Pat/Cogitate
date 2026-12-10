---
title: The First-Run Door
type: atlas-devnote
category: configuration
order: 6
confidence: high
updated: 2026-12-10
verified: 2026-12-10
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
adoptable set is the catalogue, not the occupancy.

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

The shipped roster is three agents, seeded from tracked packages at
`backend/templates/agents/<key>/` (`package.json` + `persona.md`): **Bob** and **Lois**, reporters, and
**Chester**, who exists to answer the install's first question — *does chat work here?* — and to hand
everything else to Exa.

His contract, and why he is built the way he is:

- **Tool-less, and that is the mechanism.** An agent owning **no** kit falls back to the default
  (GRAS) surface; an agent owning an **empty** kit resolves to zero tools. Chester's package names the
  empty `Shallow Agent Kit`, so his prompt carries **0 tool schemas** — measured on an install: Bob
  `Sending LLM request with 12 tools`, a 3,985-token prompt; Chester `0 tools: []`, 795.
- **A permitted-replies charter, not a character.** The persona enumerates the allowed answers with
  "reply exactly" templates: a greeting, a deferral that names Exa, a world-question refusal, and one
  exemption for a test reply (a story or a joke, ending *"That was a test of the connection, not
  knowledge."*). A charter can enumerate; it cannot make a model truthful.
- **The frame carries the disclaimer.** `description` says "a deliberately trivial agent … no tools, no
  world knowledge" — that is what the agent card and list show, and it is readable before the first
  turn. The readiness item names him with the other two rather than counting agents.
- **He ships with `skills: []` and `llm_spec.max_output: 400`.** Three sentences is the whole
  vocabulary; nothing to grow, nothing to hallucinate.

### What the charter does and does not buy

Measured through the agent path on an install, three charters, two models:

| | strong model (a cloud chat model) | `llama3.2:1b` on CPU |
|---|---|---|
| greeting | exact | exact |
| "tell me a story" | invented a sentence, closed with the test line | closing line only |
| "tell me a joke" | invented, closed | refused |
| "explain how Cogitate's workflow engine works" | refused, names Exa | wrong permitted line (the greeting) |
| "what is the capital of France" | refused, names Exa | refused, names Exa |

- **No invention on either model.** The probe that a tooled weak agent answered with 1,600 characters
  of invented architecture produces a refusal, or a wrong *permitted* line — never a fact.
- **Routing is the part a weak model cannot hold.** It picks approximately among permitted replies;
  a capable model picks exactly. Order the rules so the first match is the SAFE one.
- **Worked `User:/You:` examples backfire on a small model** — it continues the transcript instead of
  answering, and the reply becomes the whole example block.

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
