---
title: ProviderDiscoveryService
type: atlas-api
path: backend/app/domain/providers/discovery_service.py
category: api-atlas
confidence: high
updated: 2026-12-06
tags: [type/api, domain/services, status/active]
---

# ProviderDiscoveryService

Per-provider model discovery for the provider catalog cache (`provider_model_cache`). Each method fetches
live models from the provider's API, transforms them into the unified cache shape, writes them through
`provider_model_cache_service.cache_models`, and falls back to the expired cache when the API errors.

## Methods

| Method | Provider | Notes |
|---|---|---|
| `discover_openrouter_models` | openrouter | Bearer key required |
| `discover_ollama_models` | ollama | local, no key; short TTL (1 h) |
| `discover_deepseek_models` | deepseek | key required |
| `discover_groq_models` | groq | key required |
| `discover_ollama_cloud_models` | ollama_cloud | Bearer key, native `/api/tags` (same shape as local Ollama) with auth |

## `discover_ollama_cloud_models`

Ollama Cloud lives on the browse path in two places — this discovery method feeds the cache, and
[[atlas/services/providers/ollamaCloudModelBrowser|OllamaCloudModelBrowser]] serves the browse request itself.

- `GET {base_url}/api/tags` with `Authorization: Bearer <key>`
- Transforms each `{name, details, size}` into a cache row (id/name = the model name, display_name = the name
  before `:`, `top_provider` = `ollama_cloud`, pricing 0)
- Caches with a 1 h TTL; an API error falls back to the expired cache

## Callers

- `backend/app/api/v1/providers/management_router.py` — `get_provider_models` (the default-provider model list),
  including the `ollama_cloud` env-key fallback (`settings.ollama_cloud_api_key`)
- `backend/app/api/v1/providers/models_router.py` — the browse router, whose `_get_provider_api_key` carries the
  same fallback

## Related

- [[atlas/services/providers/ollamaCloudModelBrowser|OllamaCloudModelBrowser]] — the browse-path browser (a
  different entry point for the same provider)
- [[atlas/services/providers|Services — Providers]] — the family map
- `provider_model_cache` — the table both paths write
