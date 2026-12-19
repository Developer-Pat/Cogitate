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

**Status**: **OPEN — needs a ruling.** Open: the shape of the **model check** — a probe that sends one
canned prompt to each agent/model and reports whether it answered; a live pytest suite selected from
the user-testing page (recommended, staged), against a backend probe endpoint with a page panel — and
which model pairs it spends calls on each run. (The work item calls it a *chat harness*; the page
says **model check** so the name does not collide with the chat loop.)
**Found**: 2026-12-18, from the run of failed live turns (session 253's Ling turn and the `:free`
refusals before it). Every line number, count and capability row below was re-measured today.
**Where**: `backend/app/api/v1/chat/` (the turn, its guards, the title job),
`backend/app/domain/chat/` (`reply_substance.py`, `turn_lock.py`),
`backend/app/domain/providers/` (`capabilities.py`, `llm_factory.py`, `readiness.py`),
`backend/app/api/v1/testing/` + `backend/app/domain/testing/` +
`frontend/src/pages/TestingDashboard.tsx` (the page and its runner).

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
"configured", not "answering" (and it is not state carried between turns). The provider `/complete`
endpoint needs a caller that already names the model, and the user-testing page can only run pytest
files (`api/v1/testing/router.py:70`). Every answer so far cost a failed user turn and a manual
model switch. The decision this page asks for is the model check that answers "which models actually
work" in ONE run.

## What the failures were (and where each stands)

| the failure | what it was | state |
|---|---|---|
| the `:free` tier | `thinkingmachines/inkling:free` refused with 403; `nvidia/nemotron-3-super-120b-a12b:free` came back `provider_unavailable` (recorded) | **classified and named** — `error_handling.py:269` (`provider_unavailable`), `:314` (`policy_refusal`), `:235` (`mid_stream_fallback`); the statement names the model and the provider (`failure_statement.py`) and recommends nothing |
| Ling 3.0 Flash degenerating to newlines | the final call answered a preamble + 4,656 newlines (4,779 chars, 123 non-whitespace, `finish_reason=stop`) and it was saved as the answer | **caught** — `reply_substance.py:38`; the measured shape is `DEGENERATE` in `test_reply_substance.py:28`; the stream wrapper flags it (`router.py:4226`), retries once, and then the turn says why (`router.py:541-565`) |
| two turns in one session | the composer flag cleared before the turn; the backend had no lock | **fixed** — `turn_lock.py:29` taken at `router.py:1518-1519` |
| an empty `llama_model_path` | the documented "provider's own default" looked unimplemented | **measured settled** — a single-model local server names itself on `/v1/models` (`llm_factory.py:77`, called `:178`) before the empty id or the provider name can be sent; pinned by `test_an_empty_llama_model_path_is_answered_by_the_local_server` (`test_pseudo_agent_row_resolution.py:83`) |
| Bonsai "choked" in ~2 s | hypothesis: llama.cpp runs `-np 1` (one slot) and the title job lands on the same provider | **UNPROVEN** — measured today: llama-server runs `-np 1`; both the chat and title capability chains put deepseek first and the same `llama` row second, so one deepseek failure puts the title job and a chat turn on the single llama slot at once; the exception formatter now records the cause, so the repro is possible |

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
| 7 | `api/v1/providers/completion_router.py:57 complete` | a real completion — the caller names provider and model; `fallback_enabled` defaults **True** | the external agent and direct callers |
| 8 | `api/v1/testing/router.py:70 RunRequest` | `group` / `files` / `parallel` / `run_id` only | the page's Run control |
| 9 | `frontend/src/pages/TestingDashboard.tsx:108-114` | the three profiles are derived tier views (`fast`, `all`, `medium`); the comment at `:107` says the named profiles come later | the page |
| 10 | `domain/testing/runner.py:72 RunSpec` · `scripts/testing/run_tests.py:76 GROUPS` | a run is `--group` or `--file`; `all` is `tests/`; `--file` bypasses the group and quarantine filters | the page and the terminal |
| 11 | `backend/tests/conftest.py:1327 EXTERNAL_PROBES`, `:1344` gate | an `external("x")` mark runs whenever its probe says the service is reachable; an unregistered name **fails** the test | every group that selects the file; the default sweep runs `unit` only (`sweep/backend.py:65`) |
| 12 | `api/v1/chat/router.py:3495` | the ANSWER PASS: the tool rounds are spent, so the answer is asked for with the tools withheld | the chat loop after 5 rounds |
| 13 | `backend/logs/app.log:7242`, `:7561` (as of today — the log rotates) | session 253: `MidStreamFallbackError … repeating the same chunk` on `ling-3.0-flash`; the ANSWER PASS after 5 rounds | the record of the measured turn |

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

**Fig. 1 — the question, and the only path that answers it today.** Amber: the question the model
check exists to answer · red: the missing probe (readiness answers presence, not availability) ·
green: the guards that already catch and name a failure.

Every green box is built and was re-measured this session; the red one is the hole. A failing model
is named only AFTER it has failed a user's turn.

## The options

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — a live pytest suite, selected from the page (recommended)"]
    direction LR
    A1["one test per (provider, model) pair<br/>canned prompt · no tools · no fallback"] --> A2["the runner runs it<br/>lock · cancel · report · history"] --> A3["a named profile selects it"]
  end
  A ~~~ B
  subgraph B["OPTION B — a backend probe endpoint and a page panel"]
    direction LR
    B1["POST /api/v1/testing/model-check"] --> B2["the backend loops the pairs<br/>live DB · live keys"] --> B3["the page renders the table"]
  end
  A ~~~ C
  subgraph C["OPTION C — the page calls the existing /providers/complete"]
    direction LR
    C1["the page loops the pairs"] --> C2["POST /api/v1/providers/complete<br/>fallback default ON"] --> C3["the page renders the table<br/>nothing is recorded"]
  end
  style A fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style B fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style C fill:#20242c,stroke:#6b7280,color:#d0d0d0
```

**Fig. 2 — the three shapes, the recommendation marked.** Green: the pytest suite the page's runner
already drives · blue: a new endpoint and panel · grey: the page looping an existing endpoint itself.

| | A — live pytest suite | B — endpoint + panel | C — page calls `/complete` |
|---|---|---|---|
| what it adds | a probe file + an opt-in seam + (stage 2) the named profile | one endpoint, one domain module, one page panel | one page panel |
| rides the run lock, cancel, history | **yes** — the runner's own (`runner.py:72`) | no — needs its own in-flight guard | no |
| per-row fields | model + seconds + outcome; the failure message carries `content_length` and `error_class`; a PASS carries no message (a recorded property read in `reports.py` would close that) | the exact `{model, latency, content_length, empty, error_class}` for every pair | content + latency per call; error mapping is the page's |
| where it breaks down | the external gate is availability-based (`conftest.py:1344`), so a naive `external("openrouter")` mark runs the file in every group that selects it — it needs an opt-in probe set only when the probe file is named | a second paid-call surface outside the lock; a page block the page's design does not have | no record, no lock, no history; a click is a paid call with nothing written down |
| agrees with the page's design | yes — a profile is a named selection, not a new runner | no — the page is a workbench over the runner | no |
| cost | the file + the seam; stage 2 the curated-profile mechanism the page deferred | endpoint + UI | UI only, plus the gaps above |

**Recommendation: A, staged.**

- **Stage 1 — the probe file and its opt-in lane.** `backend/tests/integration/chat/test_model_check.py`,
  one test per distinct (provider, model) pair: a canned prompt, one plain completion through the
  app's own route (no tools, no fallback), passing when `has_visible_answer` holds; the failure message
  carries `content_length` and the `error_class`. It joins `EXTERNAL_PROBES`
  (`backend/tests/conftest.py:1327`) under its own key, and the runner sets that key only for a
  selection that names the file — so no group and no bare `pytest` spends a call. It appears on the
  page's Conditional tab at once and runs by ticking it.
- **Stage 2 — the named profile.** "Model check" becomes the page's first curated profile
  (`TestingDashboard.tsx:113` — the deferred piece), and the report reader surfaces the probe's
  recorded property on a passing row.

The tempting minimum is B: one endpoint answers the field list most literally. It loses on the page's
own boundary — the run lock, cancel, history, diff and save are the runner's, and a probe outside
them is a second paid-call surface with no record.

## The one decision

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart LR
  D{"which pairs does a run probe?"}
  D -->|"the 3 active agents only"| P1["3 pairs<br/>the 19 curated rows a new user picks from stay unmeasured — the manual-switch failure again"]
  D -->|"agents + the curated catalogue"| P2["20 distinct pairs: 3 agent models + 19 curated rows<br/>5 paid OpenRouter rows among them, one short completion each"]
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  class D choice
  class P1 bad
  class P2 good
```

**Fig. 3 — the one decision left: the probe set.** Amber: the question · red: agents only (narrow;
the curated catalogue stays unmeasured) · green: the 20 pairs, with the 5 paid rows named as the cost.

Both outcomes are short calls; the difference is whether the catalogue the app offers is measured at
all. Two of the three agent pairs also sit in the curated rows (`ollama_cloud/nemotron-3-super`,
`openrouter/inclusionai/ling-3.0-flash`) — 20 distinct pairs in all. Paid rows are the five OpenRouter
ones (`qwen/qwen3.7-flash`, `~deepseek/deepseek-v4-flash-latest`, `openai/gpt-oss-120b`,
`inclusionai/ling-3.0-flash`, `mistralai/mistral-nemo`), probed with one short completion each.

## What is already settled (do not re-litigate)

- **"Do not recommend a model. Just tell them this one is not functioning properly."** The failure
  statement names the model and the provider (`domain/providers/failure_statement.py`) and recommends
  nothing; the Exa diagnosis offer rides the same sentence.
- **A failed provider is never the narrator of its own failure** — the loop reads
  `result_holder["stream_error"]`; the fallback answers are app-composed.
- **The blank-reply test has ONE home** (`reply_substance.py:38`) and every reader uses it; short
  replies always count, the whitespace ratio speaks only past 200 characters.
- **One turn at a time per session** (`turn_lock.py:29`).
- **The `llama_model_path` default is the local server's own `/v1/models` answer**
  (`llm_factory.py:77`) — measured settled on 2026-12-18; do not "fix" the empty id again.
- **Exa is the analysis, not the running** — it is state-isolated and cannot reach this app's
  database or keys. The check runs in this app; Exa reads the report.
- **The user-testing page is a workbench over the runner** — pick, run, look, save or send; a profile
  is a named selection, not a new runner; there are no retention rules.

## Where the work would live if this is taken up

- `backend/tests/integration/chat/test_model_check.py` — new: one test per distinct (provider,
  model) pair, the canned prompt, a plain completion through the app's route
  (`providers/litellm_route.py::litellm_model_string`, fallback off), asserting `has_visible_answer`.
- `backend/tests/conftest.py` — one `EXTERNAL_PROBES` entry (the opt-in chat-models probe).
- `scripts/testing/run_tests.py` — the opt-in lane: the flag is set only when the selection names the
  probe file, so `--group all` and a bare `pytest` skip it.
- `backend/app/domain/testing/catalog.py` — a `DEPENDENCY_LABELS` entry so the row reads a sentence
  rather than `needs chat-models`.
- `frontend/src/pages/TestingDashboard.tsx` — stage 2: the named "Model check" profile beside the
  three derived views.
- `backend/app/domain/testing/reports.py` — stage 2: `_read_junit` surfaces the recorded
  `content_length` on a passing row.

Tests in `backend/tests/unit/test_model_check.py`; the check is
`python3 scripts/testing/run_tests.py --file backend/tests/unit/test_model_check.py`.
