---
title: The Availability Sweep
category: dev-notes
subtopic: API
confidence: high
created: 2026-12-20
updated: 2026-12-20
tags: [type/dev-note, domain/api]
---

# The Availability Sweep

`GET /api/v1/providers/availability` answers **"which agents are available right now?"** for the
whole roster in one call — the ladder from connectivity to a runnable agent, with the answer at each
level readable beside the verdict. Exa is the consumer (HTTP plus its own skill, never the tool
registry).

It is not the agent-profile **health** badges (a history read from `usage_logs`) and not the
capability page's per-candidate availability: it is a live, deliberate read that composes them.

## The ladder

| level | question | answered by |
|---|---|---|
| 1. connectivity | does the service answer? | `availability.py`'s probe |
| 2. provider availability | does it authenticate and list what it serves? | the one availability read (`state`, `reason`) |
| 3. model availability | is the agent's configured `model` in that listing? | `availability.model_verdict` (`model_state`) |
| 4. agent availability | can this agent run now? | `refusal.readiness` (the pre-turn refusal's own predicate) + the model verdict (`state`, `available`, `reason`) |

**Level 4 is the app's own predicate, not a second opinion.** `refusal.readiness` is what the
pre-turn refusal and the agent-profile badge already use (capability on → primary provider
available or a usable fallback → nothing blocking), so the sweep cannot contradict a refused chat
turn. The sweep adds the one missing rung — the model check — in front of it.

## The payload

`GET /api/v1/providers/availability` → `{checked_at, probed, agents: [...]}` — one entry per agent
(inactive rows included):

`agent_id`, `name`, `provider`, `model`, `active`, `state`, `available`, `reason`, `checked_at`,
`provider_state`, `provider_reason`, `model_state`, `model_reason`, `probe`.

`state`: `available` | `inactive` | `disabled` | `down` | `down-by-occupancy` | `unconfigured` |
`model_not_listed` | `probe_failed` | `unknown`. `available` is `true` / `false` / `null` —
`null` means nothing was checked, never "broken".

`model_state`: `present` | `not_listed` | `unverified`.

## What each level reads

- **Provider rows and the availability pass** — `read_availability_for(db, resolutions, force=True)`,
  the same one availability read the capability page uses. `force=True` because a sweep is a
  **Test-class deliberate read**: cloud rows are probed only on purpose (a page read answers
  `unknown` cold), and a cloud row's catalogue is what level 3 compares against.
- **Model membership** — `model_verdict(provider_row, availability, model)`:
  - cloud rows and openai-compatible local rows: the `models_served` listing the availability read
    reported;
  - **ollama: the `/api/tags` catalogue**, never `models_served` — that one is `/api/ps` (what is
    loaded now), and ollama loads on demand, so a pulled-but-idle model would read as missing. A
    bare name matches the implicit `:latest` tag;
  - **local openai-compatible (llama.cpp)**: an id absent from the listing is `unverified`, NOT a
    block — single-model llama.cpp serves what it loaded and echoes the requested id back
    (measured 2026-10-04). Basename tolerance applies only to local rows; a cloud id's vendor
    prefix is part of the id.
  - **the comparison uses the provider-side id**: a stored model string may carry the row's own
    handler/provider prefix or litellm's `~` escape (`deepseek/deepseek-flash`,
    `~deepseek/deepseek-v4-flash-latest`) while the provider's catalogue lists the bare id —
    `litellm_route.provider_model_id` strips the row's OWN decoration (a vendor prefix such as
    `mistralai/` on OpenRouter stays); when the stored string differs, the reason names the
    compared id with `(declared as …)` beside it.
- **Fallback** — an agent whose primary is down but that has `fallback_enabled` and a backup
  resolves runnable through readiness; the sweep reports `available` with the primary's state still
  shown and must not re-block it on the primary's model.
- **Inactive agent** — `state=inactive`, `available=false`; its ladder is still reported.

## The opt-in live probe (`?probe=true`)

Off by default. When on, **one live one-token completion per distinct `(provider, model)`** among
the agents whose preconditions hold (state `available`), through the app's completion seam
(`provider_completion_service` → LiteLLM, the same dialect the chat path speaks) with `max_tokens=1`.
This is a **paid call per distinct pair** — count the pairs and tell the user before asking for it.

The probe verdict rides each agent's `probe` (`{state, reason, completion_tokens}`):

- `answered` — the model replied; the agent stays available, reason notes it;
- `blank` — HTTP success with **no content** (a starved reasoning model does this): **a 200 is not
  proof of an answer**, so it is reported as a caveat, not a block;
- `failed` — the call failed: the agent becomes `state=probe_failed`, `available=false`, with the
  error;
- `unknown` — the probe could not run (no active provider row, LiteLLM absent, exception).

## What it does not do

- **Nothing is persisted.** The payload is the result; there is no table, no stored snapshot, no
  new UI surface. The one side effect is the shared in-process availability memo being refreshed —
  so the agent badges and the pre-turn refusal agree with what the sweep just found.
- **It never attempts a turn.** Level 4 is the preconditions assembled and reasoned about; a real
  attempt (a session, a usage row) is chat, not a sweep.
- **No usage row.** The completion seam used for the probe does not write `usage_logs`; the sweep
  itself writes no rows.

## The composition and where it lives

| piece | path |
|---|---|
| availability read, `model_verdict`, cached memo | `backend/app/domain/providers/availability.py` |
| readiness predicate + `chat_readiness_readings` (the one composer: resolve → read → readiness) | `backend/app/domain/providers/refusal.py` |
| the sweep: compose, optional probes, payload | `backend/app/domain/providers/availability_sweep.py` |
| the HTTP door (wire schema + `?probe` flag) | `backend/app/api/v1/providers/availability_router.py` |
| unit tests (model verdict, sweep) | `backend/tests/unit/providers/test_availability_model_verdict.py`, `test_availability_sweep.py` |
| API tests | `backend/tests/api/v1/test_availability_sweep_api.py` |
| Exa's skill | `skills/exa/cogitate-provider-health/` |

**Boundary rules.**

- The sweep lives in the **providers domain** beside `availability.py`, `refusal.py` and
  `readiness.py` — the chain resolver and the availability predicate already live there; a new
  `domain/availability/` package or an agents-domain home would split one answer across domains.
  No process/runtime of its own — it is a read served by the app's HTTP API.
- `availability_router` is included **before `providers_router`** in `api/v1/router.py`:
  `providers_router` owns the dynamic `GET /providers/{provider_id}`, which would capture
  `/providers/availability` as a provider id (a 422 `int_parsing`) if registered first.
- The composer calls `chat_readiness_readings(db, agents, force=True)` — the single composer — so a
  second copy of "resolve → availability pass → readiness" does not appear.

**Extending it** (a new level, a new provider class): add the primitive where the facts live (the
availability module for anything about what a service lists/serves), add the field to
`AgentAvailability` + `AgentAvailabilityOut`, compose it in `_compose_state`, add a red-first unit
test (seeded test DB, real resolver, monkeypatched network), and update the atlas row + this page.

## How to check this page is still true

- Live: `curl -s localhost:8000/api/v1/providers/availability` (free) and `?probe=true` (paid — only
  when intended) — read one entry's `state`, `provider_state`, `model_state`, `reason`.
- Tests: `python3 scripts/testing/run_tests.py --file backend/tests/unit/providers/test_availability_model_verdict.py --file backend/tests/unit/providers/test_availability_sweep.py --file backend/tests/api/v1/test_availability_sweep_api.py`
- Route ownership: `python3 scripts/core/check_api_atlas.py` (the atlas row must stay exact).
- The vocabulary and the route: `grep -n "AGENT_\\|MODEL_\\|PROBE_" backend/app/domain/providers/availability_sweep.py backend/app/domain/providers/availability.py`

## Related

- [[dev-notes/api/capability-system|The Capability System]] — the resolver, the ladder and the chain
  the sweep's readiness predicate reads
- [[dev-notes/configuration/adding-a-provider|Adding a Provider]]
- [[dev-notes/lessons-learned/llm-fallback-chains|LLM Fallback Chains]]
- [[atlas/api/routers/providers|Providers — API]]
