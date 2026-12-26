---
title: Adding a New Model (howto)
type: atlas-devnote
category: configuration
order: 5
confidence: high
created: 2026-12-19
updated: 2026-12-19
verified: 2026-12-19
tags: [type/dev-notes, domain/configuration]
---

# Adding a New Model (howto)

## Overview

A model that appears at a provider is added to the **curated list** — the human-owned
recommendation layer (`curated_models`, `/api/v1/curated-models`, the Curated tab) — not to
provider discovery (`provider_model_cache`, the provider's own catalog payload). The two join on
`(provider_id, model_id)`.

The walk separates the human decisions (name, category, note) from the facts the provider
publishes: everything the provider's payload decides — context window, thinking level, cost,
verification — is derived when the row is created.

## Steps

1. **Confirm it is not already curated** — `GET /api/v1/curated-models?provider=<name>` or the
   Curated tab. A duplicate is refused: `Model … already curated for provider …`.
2. **Read the provider's cached payload** — the `provider_model_cache` row for
   `(provider_id, model_id)`. The facts live in `raw_data._raw`:
   - `context_length` — the window;
   - `top_provider.max_completion_tokens` — the provider's own output grant;
   - `pricing.prompt` / `pricing.completion` — per token;
   - `architecture.modality`;
   - `reasoning.{mandatory, default_enabled, default_effort, supported_efforts}`.

   A model nobody has fetched has no claim: refresh the provider first
   (`POST /api/v1/providers/config/{provider_id}/sync` — a live provider call), or create the row
   and let it come back unverified.
3. **Create the row** — `POST /api/v1/curated-models`, the Curated tab's **+ Recommend a Model**,
   or the `provider-manager` tool's `curated-add`. Send only the human-owned fields: `provider`,
   `model_id`, `model_name`, optional `category` (`chat` | `code` | `reasoning` | `vision`),
   `description`, and `location` (`cloud` by default; `local` for a local server). Omit
   `thinking` unless deliberately stating a level — the provider's claim normally decides. Do not
   send `is_free`: the API refuses it, the cost is derived.
4. **Verify the row** — `POST /api/v1/curated-models/{id}/verify-window`, the
   `provider-manager` tool's `curated-verify` with `refresh` off (the cheap read of our own
   record), or the row's **Verify** button. The answer names `mismatch`, `stale`, `age_hours`,
   the provider's `thinking_provider` words and `max_completion`.
5. **Read back three ways** — `GET /api/v1/curated-models/{id}`, the list
   (`GET /api/v1/curated-models?provider=<name>`), and the DB row; then confirm the provider path
   resolves the id: `GET /api/v1/providers/{id}/models/browse?search=<slug>`.
6. **Smoke probe** — live calls through the app's own completion surface (below).

## What the create derives

`curated_models_service.create_model` reads the cached claim once and the row is written already
carrying the provider's numbers:

| Field | From the provider's payload | When there is no claim |
|---|---|---|
| `thinking` | `mandatory` → `mandatory`; `default_enabled` with `default_effort` → `high` / `medium` / `low` (`max` and `xhigh` count as `high`) | the stated level, else `none` |
| `context_length` | the provider's window | unchanged |
| `verified` | `true` when the claim is fresh (`expires_at` in the future) | `false` |
| `is_free` | `paid` / `free` / `unpriced` from the pricing dict | `unpriced` (cloud) / `free` (local) |

The provider's record wins over a stated `thinking` level and the disagreement is logged: the
read path resolves the provider's claim first, so a row stating the opposite would be a second
truth. An edit (`PUT`) sets what it is sent and stays until the row is verified again.

## The smoke probe

Probe a new driver through `POST /api/v1/providers/complete` with `fallback_enabled: false`
(no `top_p` — omitted unless the caller states one; `1.0` is also accepted), at three output
budgets — **24**, **2048** and **16000** tokens (the last is `REASONING_MAX_TOKENS_FLOOR`).
Record per call: `success`, `usage`, `response_time_ms`, and the content itself.

What the answers mean:

- **At 24 tokens** — a reasoning driver spends the whole budget thinking. The call can return
  `success: true` with the thinking preamble delivered **as `content`**: the completion service
  falls back to `message.reasoning_content` when `content` is empty. That is not an answer.
- **At 2048** — enough for a short prompt while the driver's thinking is small; not a guarantee.
- **At 16000** — the floor; the answer should arrive.
- A provider refusal comes back as `success: false` with the provider's own sentence in
  `error_message` (see the `top_p` gotcha).

## Gotchas

- **`top_p` is refused by mandatory-reasoning drivers.** OpenRouter answers HTTP 400, provider
  code 3051: *"top_p is controlled by reasoning_effort for this model; omit it or use 1.0."*
  `POST /api/v1/providers/complete` sends no `top_p` unless the caller states one. The agent and
  chat paths send the sampling declared on the agent's `parameters` or the runtime config — an
  agent carrying a stored `top_p: 0.9` hits the same refusal on such a driver (clear the value or
  set `1.0`).
- **Tool entries carry no app-internal keys.** The chat request builders strip
  `x-cogitate-tool` (id/icon/color/category) from the tool definitions they send
  (`provider_tool_schemas` in `domain/tools/llm_schema.py`); a strict validator — Mistral 5 via
  OpenRouter answers 422 `extra_forbidden` — refuses the unknown key and the turn fails before any
  text streams.
- **`verified` is a check, not a setting.** A row created from a stale cached claim adopts the
  window but stays `verified: false`; `verify-window` with `refresh` on asks the provider again.
- **Mandatory reasoning is a property of the driver, not an effort level.** `mandatory` on the
  row means the driver cannot be told not to think, and the output budget is floored at 16000
  wherever a declaration is applied. The pairing advice (`pairing_advice` in
  `domain/providers/model_window.py`) reports the provider's grant and the floor at match time.
- **The description is a note, not storage.** Cost, window and thinking are columns; a caveat
  sentence in `description` is invisible to every check.
- **Per-token prices move.** The row stores only the cost class (`is_free`); pricing stays in the
  provider's cached payload and follows the next sync.

## Related

- [[dev-notes/configuration/adding-a-provider|Adding a New Provider (howto)]]
- [[dev-notes/configuration/model-matrix|The OpenRouter Model Matrix]]
- [[help/providers-curated|Curated Models (help)]]
- `backend/app/domain/providers/curated_models_service.py`
- `backend/app/api/v1/providers/completion_router.py`
