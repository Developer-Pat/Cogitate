---
title: The OpenRouter Model Matrix
type: atlas-devnote
category: configuration
order: 7
confidence: high
updated: 2026-12-17
verified: 2026-12-17
tags: [type/study, domain/configuration, domain/providers]
---

# The OpenRouter model matrix

What the agents were actually driven with on a clean-room install: one model at a time on a fresh
clean-room clone (v0.1.5, minimal Ubuntu, OpenRouter provider), the same battery for each — a
greeting, a news task that exercises Bob's tool loop, and the auto-title. Measured 2026-12-17.
DeepSeek-direct (`deepseek-flash`) was verified separately on a second clone (chat ✓).

## The ranking — the models that pass all three legs

Ranked on the full pass (chat + tools + title), then on generation speed and cost per tool turn.

| rank | model | gen tok/s | tool turns (wall) | tokens in / out | run cost | cost / tool turn | note |
|---|---|---|---|---|---|---|---|
| 1 | `minimax/minimax-m3` | 249 | 28.7 s (5 calls) · 9.0 s (2 calls) | 56,834 / 3,172 | $0.0209 | $0.0082 | fastest tool turn; 4 turns, 7 tools, 0 model-side failures |
| 2 | `openai/gpt-6-luna` | 280 | 7.2 s (1 call) · 37.4 s (6 calls) | 43,175 / 1,411 | $0.0050 | $0.0025 | cheapest and fastest generator; 2-turn sample — one turn refused because the only search call failed |
| 3 | `z-ai/glm-5.3` | 148 | 43.7 s (6 calls) · 47.1 s (8 calls) | 116,782 / 5,171 | $0.0154 | $0.0075 | Hermes's curated-manifest `default` label |
| 4 | `qwen/qwen3.8-flash` | 39 | 79.3 s (8 calls) | 77,763 / 2,169 | $0.0127 | $0.0127 | most thorough answer, clearly the slowest generator |

`minimax-m3` and `gpt-6-luna` are close at the top: m3 has the most evidence (more turns and tool
calls, the fastest tool turn) and luna has the lower cost and higher stream rate on a thinner sample.
`z-ai/glm-5.3` is the mid-price all-rounder; `qwen3.8-flash` passes but is a slow generator.

## Every model tested

`✓` pass · `✗` fail · `—` leg not exercised. Generation speed is completion tokens ÷ LLM stream time
(no tool wall-clock, no time-to-first-token); the tool-turn column is the user-visible `elapsed_s` of
the turns that made tool calls (web fetches dominate it). Cost is OpenRouter list prices (2026-12-17) ×
the turn's summed input/output tokens, so every tool round is counted.

| model | chat | tools | title | gen tok/s | tokens in / out | run cost | note |
|---|---|---|---|---|---|---|---|
| `z-ai/glm-5.3` | ✓ | ✓ | ✓ | 148 | 116,782 / 5,171 | $0.0154 | full pass; 14 tools |
| `minimax/minimax-m3` | ✓ | ✓ | ✓ | 249 | 56,834 / 3,172 | $0.0209 | full pass; 7 tools |
| `openai/gpt-6-luna` | ✓ | ✓ | ✓ | 280 | 43,175 / 1,411 | $0.0050 | full pass; 7 tools, 1 turn refused after search failed |
| `qwen/qwen3.8-flash` | ✓ | ✓ | ✓ | 39 | 77,763 / 2,169 | $0.0127 | full pass; 8 tools |
| `anthropic/claude-sonnet-5.5` | ✓ | ✓ | ✗* | 350 | 106,678 / 3,798 | $0.2513 | *title ✗ was the app's `reasoning_effort` rule (fixed); best cross-checking, 12–30× the cost |
| `z-ai/glm-5.3-flash` | ✓ | — | ✗* | 126 | 3,878 / 162 | $0.0003 | *title ✗ was the app's `reasoning_effort` rule (fixed) |
| `moonshotai/kimi-k3` | ✓ | — | — | 134 | 3,750 / 135 | $0.0029 | one greeting; $15.90/M output — pricey |
| `deepseek/deepseek-v4-flash` | ✓ | — | ✓ | 123 | 12,732 / 379 | $0.0012 | 5 turns including the key-rotation fixes |
| `deepseek/deepseek-v4.1-flash` | ✓ | — | ✓ | 557* | 3,985 / 213 | $0.0003 | one greeting only — *single stream, not comparable |
| `inclusionai/ling-3.0-flash` | ✓ | ✗ | — | — | — | — | negative control — 5 rounds, newline degeneration (the app now retries a blanks-only reply once and supersedes it) |

The title leg is the weakest, and the two title ✗ marks were the APP, not the models: the title path
sent `reasoning_effort="none"` to reasoning-mandatory drivers (fixed — see below).

## What the run exposed — defects since fixed

Each of these is an application-side defect the matrix hit; the model's own verdict is unaffected.
All five are fixed, and each is now a rule the code enforces:

- **A provider's "latest" alias id keeps its tilde.** `~moonshotai/kimi-latest` and
  `~z-ai/glm-flash-latest` are literal OpenRouter ids. `litellm_route.litellm_model_string` reads a
  leading `~` as litellm's provider escape ONLY when the head names the handler the row itself
  dials (`~deepseek/…` on a deepseek row); on an `openrouter` row the tilde is part of the model id
  (`openrouter/~moonshotai/kimi-latest`). The model pickers do not offer alias ids.
- **The title service resolves on every call.** There is no TTL snapshot: a rotated API key, a
  Default Model change or a capability edit reaches the very next title.
- **The title's reasoning knob is driver-aware.** The thinking signal is read through
  `model_window.resolve_model_thinking` (the provider's claim, else the curated row's `thinking`);
  a MANDATORY driver gets no `reasoning_effort` knob (the chat chain's settings) and the reasoning
  output-budget floor (`REASONING_MAX_TOKENS_FLOOR`) so the thought does not eat the title.
- **The DuckDuckGo tool's region default is `us-en`** (ddgs's own), `wt-wt` and malformed regions
  are translated; and a failed search retries once with the two head engines (`wikipedia`,
  `grokipedia`) excluded — the engines whose `{lang}.wikipedia.org` host made `wt-wt` an
  intermittent `DNSError` when the other engines returned nothing.
- **The model pickers offer the whole catalog.** The Agent Profiles picker searches the live catalog
  server-side (`browseModels(pid, { page_size: 50, search })`), keeps the stored model as a
  `(current)` option when it is off the page, and its option value is the model `id`. The Setup
  default-model chooser filters the full list in place.

## Limits of the evidence

- One clean-room clone, OpenRouter only, one agent (Bob); sessions 8, 9
  and 10 were deleted during the run, so their numbers come from the backend log (`TURN ACCOUNT` /
  `STREAM COMPLETED` lines).
- The tools leg was exercised for five models only; `kimi-k3`, `deepseek-v4.1-flash` and
  `deepseek-v4-flash` have no tool turn yet.
- The "drive Hermes" leg is not reachable on this clone: the minimal template ships no Hermes runtime,
  so Exa is blocked (see the EXA activation item in `todo/master.md`).
