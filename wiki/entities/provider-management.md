---
title: Provider Management
type: atlas-entity
path: backend/app/domain/providers/
confidence: medium
verified: 2026-11-29
updated: 2026-11-29
tags: [type/entity, domain/entities]
---

# Provider Management

## Overview

Multi-provider LLM support: openai, anthropic, openrouter, deepseek,
groq, ollama, ollama_cloud. Keys live in `.env` written through
EnvKeyStore — the single secrets store
([[dev-notes/configuration/configuration-surface]]).

## Domain services (domain/providers/)

- **config_service.py** — ProviderConfigService (CRUD, per-provider
  config) + DefaultProviderService (default resolution, readiness
  check).
- **llm_factory.py** — `get_llm_from_config` dispatch →
  `_create_{provider}_client` per provider;
  `PROVIDER_CLOUD_TYPES` (provider_classes.py) names the six that
  route through LiteLLM: openai, anthropic, openrouter, deepseek,
  groq, ollama_cloud.
- **completion_service.py** — LiteLLM-backed completions
  (`to_litellm_kwargs` maps ollama_cloud → openai/{model} +
  api_base https://ollama.com/v1).
- **discovery_service.py / model_browser_service.py** + per-provider
  browsers and clients (openrouter, deepseek, ollama,
  ollama_cloud, groq) — catalog browsing and sync, cached through
  cache_service.
- **curated_models_service.py** — the curated list (DB source of
  truth; `verified` flag).
- **usage_tracker.py** — usage logs + display normalization.
- **env_key_store.py** — the `.env` writer behind the keys surface.
- **readiness.py** — the install's one verdict (ok / unmet /
  blocked / optional), measured where the facts live; feeds
  `GET /api/v1/setup/readiness`, the Setup checklist and the
  Dashboard card.
- **capabilities.py** — the service resolver: one answer to "which
  service should answer this?"; **availability.py** — one answer to
  "is this service up, and what does it serve right now?";
  **local_occupancy_service.py** — the local daemon's occupancy
  (the read that says whether a local box has room);
  **scheduler.py** — automatic model-discovery scheduling;
  **rate_limiter.py** — rate limits, quotas and usage windows;
  **model_window.py** — the model's context window, read from the
  model rather than chosen.
- **refusal.py, failure_statement.py** — the error copy: a refusal
  or failure names the provider and the model, and offers no
  invented fallback.

## UI

ProviderDashboard — three tabs, `?tab=` in the URL so a reload or a
shared link lands on the same one: **Curated** (first, and the
default), Overview, Usage. The provider keys and the default chat
model are NOT tabs here; setup lives on the Setup page (its tiles
link to it), and health is a per-provider modal. Also:
ProviderModelsBrowser (catalog per provider), ModelTable badges
(`verified`), Setup page. See
[[dev-notes/configuration/adding-a-provider]] howto.

## Default-provider resolution chain

`DefaultProviderService` (`domain/providers/config_service.py`):

1. **DB query**: the provider row flagged `is_default` — setting a
   new default clears the flag on the old row.
2. Returns `ProviderConfig.from_model(provider)`, or None when the
   install has no default yet.
3. **No bootstrap row.** A fresh install has no provider row at all — nothing seeds one, because a
   row is a claim about someone else's machine. A row appears when the user adopts a model (an
   Express pick, or the Local LLM tab's adopt press, both through `adoption.adopt_model`).
   `GET /providers/default/ready` reports usability and `GET /providers/default` reads the current
   one; with no row, both say so.
4. **Writing it**: `PUT /providers/default` sets the flag and the
   row's `config.default_model`, then **rewrites every enabled `llm`
   capability's chain to that one provider/model** — resolution reads
   a capability's own candidates BEFORE this row, so a write that
   stops at the flag reports success while chat keeps answering from
   the previous model. Speech, embedding and Exa stay untouched.
5. **Readiness** (`GET /api/v1/setup/readiness`) is the single
   verdict surfaces quote rather than each re-deriving it.

Consumers: workflows, title generation, chat, agents — all route
through this service (centralized).
