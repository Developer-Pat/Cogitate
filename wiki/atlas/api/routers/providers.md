---
title: Providers
type: atlas-api
path: backend/app/api/v1/providers/router.py
category: api-atlas
order: 1
confidence: medium
verified: 2026-12-09
updated: 2026-12-20
tags: [type/api, domain/providers, status/active]
---

# Providers — API

> Routers: `backend/app/api/v1/providers/` — 10 modules
> (router, completion_router, config_router, availability_router,
> capabilities_router, management_router, models_router,
> occupancy_router, scheduler_router, usage_router).
> Status: **ACTIVE** — core facility, used by Setup page, Profile
> provider tab, model browsing, default-provider selection.

## Purpose

Manages LLM providers end-to-end: provider **configs** (API keys,
base URLs, models), **managed providers** (the built-in catalog:
openrouter, deepseek, ollama, ollama_cloud, groq), **model
discovery + caching** (browse live catalogs → `provider_model_cache`),
**completion routing** (the `/complete` chain: primary →
fallback chain), **usage tracking** (per-provider/per-model logs →
usage_logs), **sync scheduling** (periodic model-cache refresh),
**capabilities** (which service answers each capability, as an
ordered chain), **the availability sweep** (the ladder per agent from
connectivity to a runnable agent, in one call), and **local occupancy** (the local daemons' state and
the models they hold).

Backing services (`backend/app/domain/providers/`):
config_service, completion_service, curated_models_service,
model_browser_service, discovery_service, cache_service,
usage_tracker, scheduler, rate_limiter, llm_factory,
env_key_store, availability, refusal, readiness, availability_sweep,
per-provider clients/browsers (openrouter,
deepseek, ollama, ollama_cloud, groq).

## Endpoints

### Config (`config_router` — `/api/v1/providers/config`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/config` | List provider configs |
| `POST` | `/config` | Create provider config |
| `GET` | `/config/{provider_id}` | Get one config |
| `PUT` | `/config/{provider_id}` | Update config (base URL, models, fallback prefs) |
| `DELETE` | `/config/{provider_id}` | Delete config |
| `GET` | `/config/{provider_id}/api-key` | Key status (has key?) — never returns the key |
| `POST` | `/config/{provider_id}/api-key` | Set API key (env-backed via EnvKeyStore) |
| `POST` | `/config/{provider_id}/test` | Test connectivity |
| `POST` | `/config/{provider_id}/sync` | Sync models into cache |

### Managed providers (`management_router` — `/api/v1/providers/managed`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/managed` | List the built-in provider catalog |
| `POST` | `/managed` | Create a managed provider |
| `GET` | `/managed/keys` | Key presence for all providers |
| `GET` | `/managed/{provider_id}` | Get managed provider |
| `PUT` | `/managed/{provider_id}` | Update managed provider |
| `DELETE` | `/managed/{provider_id}` | Delete managed provider |
| `GET` | `/managed/{provider_id}/api-key` | Key status |
| `PUT` | `/managed/{provider_id}/key` | Set key (env-backed) |
| `DELETE` | `/managed/{provider_id}/key` | Clear key |
| `GET` | `/managed/{provider_id}/models` | Models from discovery (live/cache) |
| `POST` | `/managed/{provider_id}/models/refresh` | Force refresh |
| `GET` | `/managed/{provider_id}/models/cache-status` | Cache age/coverage |
| `POST` | `/managed/{provider_id}/test` | Test connectivity |

### Default + health (`management_router` + `completion_router`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/default` | Current default provider |
| `PUT` | `/default` | Set default provider — **also rewrites every enabled `llm` capability's chain** to it |
| `GET` | `/default/ready` | Is the default usable? (key + models) |
| `GET` | `/health` | Provider health summary (agents) |
| `POST` | `/health/reset` | Reset health flags |
| `GET` | `/quota` | Quota status |
| `POST` | `/rate-limit/reset` | Reset rate-limit state |
| `POST` | `/complete` | Completion with fallback chain (chat + agents use this) |

### Models (`models_router` — `/api/v1/providers/{provider_id}/models`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/{provider_id}/models/browse` | Browse live catalog (paginated; `free_only`, `capabilities` — `tools` is read from `supported_parameters`) |
| `GET` | `/{provider_id}/models/capabilities` | Filter capabilities |
| `GET` | `/{provider_id}/models/{model_id}` | Model details |
| `GET` | `/ollama/models` | Local Ollama models |
| `GET` | `/ollama/models/{model_name}` | One Ollama model |

### Usage (`usage_router` — `/api/v1/providers/usage`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/usage` | Usage summary |
| `GET` | `/usage/by-provider` | Grouped by provider |
| `GET` | `/usage/by-model` | Grouped by model |
| `GET` | `/usage/cost-breakdown` | Cost view |
| `GET` | `/usage/trend` | Time series |
| `POST` | `/usage/{provider_id}/reset` | Reset usage for a provider |

### Sync schedule (`scheduler_router` — `/api/v1/providers/sync-schedule`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/sync-schedule/{provider_id}` | Current schedule |
| `POST` | `/sync-schedule/{provider_id}` | Set schedule |
| `DELETE` | `/sync-schedule/{provider_id}` | Disable |
| `POST` | `/sync-schedule/{provider_id}/run` | Run sync now |
| `GET` | `/sync-schedule/status/{provider_id}` | Sync status |

### Provider CRUD (`router` — `/api/v1/providers`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/` | List available providers (the root) |
| `GET` | `/{provider_id}` | Get provider details |
| `POST` | `/{provider_id}/test` | Test connectivity |

### Capabilities (`capabilities_router` — `/api/v1/providers/capabilities`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/capabilities` | Every capability and the service chain each resolves to right now |
| `GET` | `/capabilities/{key}` | One capability's resolution |
| `PUT` | `/capabilities/{key}` | Replace a capability's ordered chain — the edit path |

### Availability sweep (`availability_router` — `/api/v1/providers/availability`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/availability` | The availability ladder per agent in ONE call — provider state → model state → runnable verdict, each with its reason. Free by default (provider listings only; no inference call); `?probe=true` adds one live one-token completion per distinct `(provider, model)` (paid). Response only — nothing persisted. |

### Local occupancy (`occupancy_router` — `/api/v1/providers/local`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/local/occupancy` | The local daemons' states (healthy / down-by-occupancy / down), `loaded_models` (router mode: the `loaded`/`loading` entries of `/v1/models`), `available_models` (the catalogue — ollama `/api/tags` / llama.cpp router's whole list), `default_model` and `kind` — over the provider ROWS |
| `GET` | `/local/discover` | The first-run read: this machine's local defaults dialled (row or no row), what each serves, and the row already at that address. `base_url=` adds a typed address (the LAN case) |
| `POST` | `/local/adopt` | Make one local server's model the install's model — the row, every enabled `llm` chain, the default, the shipped agents |

## Auth

All endpoints require an authenticated session (no public routes).
API keys never leave the server: they live in `.env` (EnvKeyStore)
and the API only reports key *presence*, never the value.

## Status

**ACTIVE** — core infrastructure. The `/complete` endpoint is the
backbone of chat + agent execution; the Setup page, Profile
provider tab, and model browser all consume this API.

## Related

- [[atlas/ui/components/features/providers/Providers Index|Providers UI components]]
- [[atlas/api/routers/curated-models|Curated Models]] — the human-curated model list
- [[atlas/api/routers/health|Health]] — health endpoints
- [[dev-notes/configuration/adding-a-provider|Adding a Provider (dev-notes)]]
