---
title: Chat reliability — the failures are the models, and only a failed turn says which model works
type: issue
category: issues
order: 11
confidence: high
created: 2026-12-18
updated: 2026-12-18
tags: [type/issue, domain/chat]
---

# Chat reliability — the failures are the models, and only a failed turn says which model works

**Status**: **LANDED — `e9f3a25`** *(ruled 2026-12-18, C)*. The Setup page's readiness copy now says
what it checks — *configured*, not *verified*, no call is made. The agent check (**Roll Call**) was
ruled not built (its shape stays below as the note if the need recurs), and the Bonsai `-np 1`
contention was measured: it blocks and does not fail fast.
**Found**: 2026-12-18, from the run of failed live turns (session 253's Ling turn and the `:free`
refusals before it). Every line number, count and capability row below was re-measured today.
**Where**: `backend/app/api/v1/chat/` (the turn, its guards, the title job),
`backend/app/domain/chat/` (`reply_substance.py`, `turn_lock.py`),
`backend/app/domain/providers/` (`capabilities.py`, `llm_factory.py`, `readiness.py`,
`availability.py`), `backend/app/api/v1/agents/router.py`,
`frontend/src/pages/AgentProfiles.tsx` + `frontend/src/components/AgentProfiles/`.

---

## The short version

The turn's guarding is built and holds: a second send in one session is refused, the error classes
are classified and named, a blank or newline-swamped reply is flagged and retried, and an empty local
model id resolves to what the local server serves. **The failure is the model.** This install runs
**3** active agents and **19** active curated models, and **7** of the **12** OpenRouter curated rows
are `:free`; the free tier refused (`thinkingmachines/inkling:free` — 403 "only available on agentic
harnesses", recorded), reported exhausted upstream (`provider_unavailable`), and degenerated
(`inclusionai/ling-3.0-flash` — a preamble plus 4,656 newlines saved as the answer, recorded).
**The app has no way to ask which model answers.** The Setup page's readiness checklist is
presence-only (`readiness.py:179` `_chat_item`): it marks **Chat model** OK when the chat capability
resolves to a provider row with a model configured — it never calls the model, so "ready" means
"configured", not "answering" (and it is not state carried between turns). The agent row carries a
historical health mark and a "can run now" service badge, and neither makes a completion either. So
every answer so far cost a failed user turn and a manual model switch. The decision this page asks
for is the **agent check**: one short completion per configured agent, on demand, triggered from the
agent's own row.

## What the failures were (and where each stands)

| the failure | what it was | state |
|---|---|---|
| the `:free` tier | `thinkingmachines/inkling:free` refused with 403; `nvidia/nemotron-3-super-120b-a12b:free` came back `provider_unavailable` (recorded) | **classified and named** — `error_handling.py:269` (`provider_unavailable`), `:314` (`policy_refusal`), `:235` (`mid_stream_fallback`); the statement names the model and the provider (`failure_statement.py`) and recommends nothing |
| Ling 3.0 Flash degenerating to newlines | the final call answered a preamble + 4,656 newlines (4,779 chars, 123 non-whitespace, `finish_reason=stop`) and it was saved as the answer | **caught** — `reply_substance.py:38`; the measured shape is `DEGENERATE` in `test_reply_substance.py:28`; the stream wrapper flags it (`router.py:4226`), retries once, and then the turn says why (`router.py:541-565`) |
| two turns in one session | the composer flag cleared before the turn; the backend had no lock | **fixed** — `turn_lock.py:29` taken at `router.py:1518-1519` |
| an empty `llama_model_path` | the documented "provider's own default" looked unimplemented | **measured settled** — a single-model local server names itself on `/v1/models` (`llm_factory.py:77`, called `:178`) before the empty id or the provider name can be sent; pinned by `test_an_empty_llama_model_path_is_answered_by_the_local_server` (`test_pseudo_agent_row_resolution.py:83`) |
| Bonsai "choked" — the single-slot contention | hypothesis: llama.cpp runs `-np 1` (one slot) and the title job lands on the same provider | **MEASURED: contention blocks, it does not fail fast.** With `-np 1` llama-server defers a second request (`server-context.cpp:3038`, "no slot is available, defer task") and answers it only when the slot frees: a 2-token "Reply with OK" request sent 1 s into a 458-token / 26.9 s generation came back 27.3 s later, 200 OK, after the first finished. `/slots`, `/v1/models`, `/health` and `/props` answer in 0.01 s while the slot is busy (`single_served_model`'s 1.5 s probe is not tripped). Both chains still put deepseek first and the same `llama` row second. The ~2 s failure the box recorded matches no measured mechanism (its exception went unrecorded; the formatter fix is in since) and no app defect is shown — what a queued caller hits is its own timeout: chat stream 300 s (`turn_config.py:64`), direct answer 30 s (`:67`), and the title call sets none of its own (`title/services.py:649`) |

Also found and fixed in the same run, off the chat path: a `~`-prefixed OpenRouter model id was
dialled as a litellm escape (`litellm_route.py:68`); the title service cached the key and the model
for five minutes; `reasoning_effort="none"` reached reasoning-mandatory models
(`title/services.py:291`); the search tool sent a retired region
(`duckduckgo_handler.py:32 normalize_region`).

## The evidence

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `cogitate.db` → `curated_models`, 19 active rows | OpenRouter 12: **7 `:free`**, 5 paid · Ollama Cloud 6 (`is_free` NULL) · local llama 1 | the curated model lists |
| 2 | `cogitate.db` → `agents`, 3 active | Bob `openrouter/inclusionai/ling-3.0-flash` · Lois `ollama_cloud/nemotron-3-super` · Chester `deepseek/~deepseek/deepseek-v4-flash-latest` | chat |
| 3 | `capability_services` — chat (capability 2) | ordinal 0 deepseek `~deepseek/deepseek-v4-flash-latest`; ordinal 1 `llama` `Bonsai-27B-Q1_0.gguf` | `capabilities.py:496 resolve` ← `cognitive_pipeline/chat_chain.py:43`, `domain/chat/services.py:71` |
| 4 | `capability_services` — title (capability 1) | ordinal 0 deepseek; ordinal 1 the same `llama` row | `title/services.py:191`; fired on a new session at `finalization.py:119` |
| 5 | the running llama-server (`ps`) | `-np 1` (one slot), `-c 49152`, `--port 8080` | every call to the `llama` row |
| 6 | `readiness.py:179 _chat_item` | OK when the chat capability resolves to a row with a model — **no call is made** | `GET /api/v1/setup/readiness` |
| 7 | `AgentServiceBadge.tsx` · `service_availability` (`agents/router.py:205`) | "can it run now" — the service reachable/configured/occupancy; probes like `/v1/models` and ollama `ps`, **no completion** | the agent profiles row and the chat's agent selector |
| 8 | `AgentHealthCell.tsx` · `profile.health` | historical: provider failures in the last 7 days, from `usage_logs` | the agent profiles row |
| 9 | `api/v1/providers/completion_router.py:57 complete` | a real completion — the caller names provider and model; `fallback_enabled` defaults **True** | the external agent and direct callers |
| 10 | `api/v1/chat/router.py:3495` | the ANSWER PASS: the tool rounds are spent, so the answer is asked for with the tools withheld | the chat loop after 5 rounds |
| 11 | `backend/logs/app.log:7242`, `:7561` (as of today — the log rotates) | session 253: `MidStreamFallbackError … repeating the same chunk` on `ling-3.0-flash`; the ANSWER PASS after 5 rounds | the record of the measured turn |

**How far the guards actually travel** — checked at each use: `has_visible_answer` is imported at
`router.py:43` and called in the stream wrapper (`:4226`), the nothing-to-show sentence (`:554`), the
end-of-turn checks (`:2090`, `:3185`) and finalization (`finalization.py:141`, `:221`) — so the
measured Ling reply is flagged on the streaming path itself, not only at save time. The turn lock is
taken by `router.py:1519` before any context build or persist.

## The issue, drawn

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  Q["which agent or model answers right now?"]
  Q -.->|"no probe exists"| R["readiness.py:179<br/>presence only — no call is made"]
  Q -->|"the only path today"| T["a user sends a chat turn"]
  T --> M["the agent's model<br/>3 active agents · 19 curated rows"]
  M -->|"ok"| A["the answer"]
  M -->|"403 · overloaded · mid-stream"| E["error_handling.py:269-314<br/>classifies and names the model"]
  M -->|"blank or newlines"| B["reply_substance.py:38<br/>flag · retry once · router.py:541"]
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  class R bad
  class E,B good
  class Q choice
```

**Fig. 1 — the question, and the only path that answers it today.** Amber: the question the agent
check exists to answer · red: the missing probe (readiness answers presence, not availability) ·
green: the guards that already catch and name a failure.

Every green box is built and was re-measured this session; the red one is the hole. A failing model
is named only AFTER it has failed a user's turn.

## The options

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — per-agent Test + header Roll Call on the agent profiles page (not taken)"]
    direction LR
    A1["POST /api/v1/agents/{id}/check<br/>one short completion, the agent's own route"] --> A2["row: Test · header: Roll Call<br/>active agents only · call count confirmed"]
  end
  A ~~~ B
  subgraph B["OPTION B — a live pytest suite selected from the user-testing page"]
    direction LR
    B1["one test per model pair in the pytest runner"] --> B2["a sweep across pairs · paid calls from a test run"]
  end
  A ~~~ C
  subgraph C["OPTION C — no check: the wording ruling (ruled)"]
    direction LR
    C1["readiness says configured, not verified"] --> C2["a failed turn stays the first notice"]
  end
  style A fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style B fill:#20242c,stroke:#6b7280,color:#d0d0d0
  style C fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
```

**Fig. 2 — the three shapes, the ruling marked.** Green: the ruling — no check, the wording only ·
blue: the per-agent check, not taken · grey: the dropped sweep.

| | A — per-agent Test + Roll Call | B — testing-page pytest sweep | C — wording only |
|---|---|---|---|
| what it adds | one endpoint (`POST /api/v1/agents/{id}/check`) + a row action + a header button + a transient row mark | a probe file + an opt-in seam + a named profile | one sentence in the readiness copy |
| calls per use | **1** on the row; **1 per active agent** on Roll Call (3 here — 2 paid), confirmed before it fires | one per model pair in the sweep | none |
| where the result lands | on the row beside the health and availability badges; a failure toast names the model and provider | the run's report; a PASS carries no message unless the reader is extended | — |
| where it breaks down | a new endpoint outside the test-runner lock — the lock guards test runs, and this is a single short call | a second surface for a diagnostic used sparingly; a sweep of pairs is a costly click away | the app still cannot tell configured from answering |
| cost | endpoint + row/header UI + tests | the file + the seam + the profile mechanism | a copy edit |

**The ruling: C — no check is built; the wording only.** The Roll Call is a scan, and it adds
convenience rather than a new fact: chatting with the agent already exercises the real path, and a
failure is classified and named there — `usage_logs` records it, which is what the row's health cell
reads. What the check would have added is the *bare* model call — no session, no history, memory or
tools — which is cheaper: measured in `usage_logs`, a chat turn's provider call carries
**3,295–5,320** prompt tokens (session 253) and one turn can make many such calls (that turn made
28), while a "Reply with OK" request is a short prompt and a handful of output tokens. That did not
justify a new endpoint and two row controls for an occasional diagnostic. The copy is the fix: the
Setup page's readiness item reads like "verified" and is only presence.

**Option A, kept for reference if the need recurs** (many agents, repeated silent failures):

- **What the check would do.** One short completion ("Reply with the single word OK.") through the
  agent's own configured route — the provider row's type/base URL/key, `litellm_model_string` for
  the prefix, no tools, no fallback, a short timeout. `has_visible_answer` decides answered vs blank;
  a failure reuses the chat classifier (`api/v1/chat/error_handling.py`). Returns
  `{model, provider, latency_ms, content_length, visible, error_class}`.
- **The two controls, one operation.** A **Test** on each agent row (1 call; its tooltip names the
  model and provider and whether that row is paid or free before the click) and a header **Roll
  Call** (one call per **active** agent in the list — 3 here, 2 paid — asking first with that count;
  inactive agents are skipped). Nothing runs on a schedule, at boot, or by itself.
- **What the row already shows, and what this would add.** `AgentHealthCell` is historical
  (failures in the last 7 days from `usage_logs`); `AgentServiceBadge` (`service_availability`) is
  "can it run now" from service probes with no completion. A 403 policy refusal, an overloaded
  upstream, and a blank answer all pass both.
- **Where the result would land.** A transient mark on the row beside the badges (`checking…` →
  `✓ 0.9 s · 12 chars` or `✗ policy_refusal`), a failure toast through the app's normal failure
  wording, and a one-line summary for Roll Call. No new page and no new results table.
- **Alongside it, the table tidy (independent of the check):** the sidebar row stacks name + both
  badges, `provider • model`, and the output-budget readout. Move the static prose (the provider•model
  string and the budget numbers/reason) into the row tooltip or the detail panel, where they already
  live; keep the live state on the row — live state is never hover-only.

## What is already settled (do not re-litigate)

- **The agent check is not built (ruled 2026-12-18, C).** It was a scan of the configured agents'
  models — active agents only, never the 19 curated rows, manual and sparing, never automatic, the
  call count shown before it spends. It adds convenience, not new information: chatting with the
  agent already exercises the real path and the failure is named there. Taken up again only if the
  need recurs (many agents, repeated silent failures).
- **The subject is the software's quality, not the models'.** The check separates "our configuration
  or route is broken" from "the upstream model refuses"; it does not rank, grade or recommend models.
- **"Do not recommend a model. Just tell them this one is not functioning properly."** The failure
  statement names the model and the provider (`domain/providers/failure_statement.py`) and recommends
  nothing; the Exa diagnosis offer rides the same sentence.
- **The Setup page's readiness item is presence-only** — it means configured, not verified, and is
  not state carried between turns.
- **A failed provider is never the narrator of its own failure** — the loop reads
  `result_holder["stream_error"]`; the fallback answers are app-composed.
- **The blank-reply test has ONE home** (`reply_substance.py:38`) and every reader uses it; short
  replies always count, the whitespace ratio speaks only past 200 characters.
- **One turn at a time per session** (`turn_lock.py:29`).
- **The `llama_model_path` default is the local server's own `/v1/models` answer**
  (`llm_factory.py:77`) — measured settled on 2026-12-18; do not "fix" the empty id again.
- **Exa is the analysis, not the running** — it is state-isolated and cannot reach this app's
  database or keys. The check runs in this app; Exa reads the report.

## Where the work would live if this is taken up

**Landed (the ruling's only work):** `backend/app/domain/providers/readiness.py` — `_chat_item`
(`:179`) now reads *"{model} is the configured chat model; title, summary, workflow and memory
inherit it. Configured, not verified — no call is made."* (`e9f3a25`, pinned by
`tests/unit/test_readiness.py::test_a_model_that_carries_its_own_prefix_is_not_prefixed_twice`).
The Roll Call below is **not built** — its shape is kept for reference only.

**Option A's shape, if the check is ever taken up:**

- `backend/app/api/v1/agents/router.py` — `POST /api/v1/agents/{agent_id}/check`: resolve the
  agent's provider and model through the chat route (`providers/litellm_route.py::
  litellm_model_string` and the row's key), one short completion, no tools, no fallback; returns
  `{model, provider, latency_ms, content_length, visible, error_class}`.
- `frontend/src/components/AgentProfiles/AgentTableActions.tsx` (table rows) and `ProfileList.tsx`
  (the sidebar's default view) — the per-row **Test** and the transient result mark beside
  `AgentHealthCell` / `AgentServiceBadge`.
- `frontend/src/components/AgentProfiles/AgentTableHeader.tsx` and the list header in
  `ProfileList.tsx` — the **Roll Call** button (active agents; confirm with the call count).
- `frontend/src/pages/AgentProfiles.tsx` — wire the calls, the confirm, and the toasts (the app's
  toaster; failures through the failure statement).
- `frontend/src/components/AgentProfiles/ProfileList.tsx` — the table tidy: the budget readout line
  into the row tooltip/detail; live state stays visible (`AgentTableRow.tsx` already keeps the
  description in a tooltip).

Tests in `backend/tests/unit/test_agent_check.py` (a stubbed provider call: answered / blank /
refused → the returned fields and error classes; no fallback; one call per request) and a frontend
test for the row action and the Roll Call confirm; the check is
`python3 scripts/testing/run_tests.py --file backend/tests/unit/test_agent_check.py`.
