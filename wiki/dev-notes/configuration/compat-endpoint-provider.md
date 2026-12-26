---
title: The Compat-Endpoint Provider — one dialect, declared capabilities
type: atlas-devnote
category: configuration
order: 7
confidence: low
created: 2026-12-23
updated: 2026-12-23
tags: [type/dev-notes, domain/configuration, domain/providers, status/proposed]
---

# The Compat-Endpoint Provider — one dialect, declared capabilities

> **Status: proposed — not built.** Design note only; no code has moved for it.

**One dialect for every OpenAI-compatible server, with capabilities declared on the row and
discovered by probe. A new engine is a row plus an address — never a new provider type.**

## The problem it answers

Local inference engines each ship their own server or fork (llama.cpp, Ollama, vLLM, LM Studio,
SGLang, TGI, KoboldCpp…), and most speak the same OpenAI Chat Completions wire protocol. The
app's accommodation today is a `provider_type` string per engine — and behaviour is keyed on
that string, in places on the ROW NAME:

- `models_router` browse: `provider_type == "llama"` OR (`"openai"` AND `name == "llama"`).
- `management_router` sync (discovery): only `"openai"` + `name == "llama"`.
- `llm_factory.get_llm_from_config`: handles `"openai"`, raises for `"llama"`.
- `occupancy_router.DISCOVERABLE_TYPES = ("ollama", "llama")`: a closed list for the Local door.
- The rows themselves disagree: the older llama.cpp row is `provider_type="openai"`, the Setup
  door adopts `provider_type="llama"`.

A one-off server therefore works only if it happens to be the blessed engine under the blessed
name; a vLLM row at another port inherits gaps rather than support.

## 1. `provider_type` names a WIRE DIALECT, not an engine

| Dialect | Type | Notes |
|---|---|---|
| Ollama native | `ollama` | unchanged — `ollama_chat` handler, `/api/tags`, `/api/ps`, load-on-demand |
| OpenAI Chat Completions | `openai_compat` | **one** type for every local engine |
| Vendored clouds | `openai` (hosted), `anthropic`, `openrouter`, `deepseek`, `groq`, `ollama_cloud` | unchanged |

The engine is a label on the row (`display_name`, optional `config.engine`); nothing branches
on it. The two existing local shapes (`llama`, loopback `openai`) collapse into `openai_compat`.

This is not a new dispatch layer — the seams that separate dialect from identity already exist:

- `provider_classes.provider_location` — class, with the loopback tiebreak (not in the cloud
  whitelist ⇒ local ⇒ keyless).
- `provider_endpoints.resolve_endpoint` — the row's `base_url` wins; the type's canonical
  endpoint answers only when the row declares none, and the omission is logged.
- `litellm_route.handler_for` — which litellm handler speaks the dialect (`openai` for compat,
  `ollama_chat` for Ollama); `api_base_for` derives the root that handler needs.
- `llm_factory.placeholder_key_for` — a local-class row is keyless wherever it is addressed.

What is missing is that every consumer asks **the dialect** instead of checking a name.

## 2. Capabilities — declared on the row, discovered by probe

A compat row carries a capability record in `config` (JSON; no schema change required):

```json
{
  "default_model": "dory",
  "engine": "llama.cpp",
  "capabilities": {
    "models": ["dory"],
    "context_length": 16384,
    "max_output": 8192,
    "streaming": true,
    "tools": false,
    "reasoning_field": "reasoning_content",
    "sampling": ["temperature", "top_p"],
    "checked_at": "2026-12-23T19:51:59Z"
  }
}
```

- **Discovery is one probe pass** over the availability primitives the app already has
  (`availability.is_reachable` / `served_models` / `catalogue_models`; `/v1/models` and, where
  the server publishes it, `/props` — llama.cpp reports `n_ctx`, `model_path` there). Model
  browse, the provider test card and sync all call that one probe.
- **Undeclared means "do not assume".** The chat path checks before acting:
  - `tools: false` → no tool block is offered;
  - `reasoning_field` names where the server puts its thinking — stripped from `content`, never
    guessed;
  - `sampling` restricts parameters to what the server accepts;
  - `context_length` / `max_output` bound the turn's output budget.
- A single-model server names itself (`single_served_model`); a configured name the server does
  not report is logged and the served id is used.

## 3. One contract, the same answer on every surface

| Concern | One home |
|---|---|
| address | `resolve_endpoint` — row `base_url`, else report |
| class / key | `provider_location` → local is keyless (`placeholder_key_for`) |
| route | `handler_for` → `openai`; `api_base_for` → the compat root as it stands |
| list models | the compat probe (`/v1/models`) |
| health / test | the availability read (`test_card`) |
| chat, title, summary, memory, workflows | the same litellm route — no second adapter |
| adopt | `adoption.adopt_model(base_url=…)` — by address, not by name |

**Rule: a surface asks the dialect, never the row's name.** Any `name == "llama"` check is a
bug against this contract.

## 4. Ingest — one typed-address door

The Local door already accepts a typed `base_url=` (the LAN half). Generalize it:

- Drop the closed `DISCOVERABLE_TYPES`; the app speaks two local dialects, not a fixed server
  list.
- Given an address, infer the dialect from what answers: `/api/tags` → Ollama native;
  `/v1/models` → `openai_compat`. If both answer (Ollama also serves an OpenAI-compatible
  `/v1`), prefer Ollama native and offer the other.
- Create the row by address (`_derived_name` for non-default ports and hosts), probe once,
  write the capability record, adopt on a press. No default address list is needed to find a
  server a person already named.

## Non-goals

- Not an engine-plugin SDK: an engine speaking a different wire protocol earns a type
  (as Ollama native has); an engine speaking this dialect earns a row.
- Cloud vendors keep their own catalogs and prices — those are definitions, and they stay.
- The app reports an address mismatch and offers the right root; it never rewrites the row's
  `base_url`.

## Open questions

1. Replace `llama` + loopback-`openai` rows with `openai_compat` by migration, or alias them
   and retire the names? (Either way the name checks go.)
2. Capabilities as a JSON block on `providers.config`, or a column/table once a second writer
   appears?
3. Probe on every provider test (one `/v1/models` + `/props` GET), or on a TTL like the model
   cache?

## Related

- [[dev-notes/configuration/adding-a-provider|Adding a New Provider (howto)]]
- [[dev-notes/configuration/first-run-door|The First-Run Door]]
- `backend/app/domain/providers/` — `provider_classes.py`, `provider_endpoints.py`,
  `litellm_route.py`, `llm_factory.py`, `availability.py`, `adoption.py`
