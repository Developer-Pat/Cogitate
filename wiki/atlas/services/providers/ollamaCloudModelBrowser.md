---
title: ollamaCloudModelBrowser
type: atlas-api
path: backend/app/domain/providers/ollama_cloud_browser.py
category: api-atlas
confidence: high
updated: 2026-12-06
tags: [type/api, domain/services, status/active]
---
# OllamaCloudModelBrowser

**Path**: `backend/app/domain/providers/ollama_cloud_browser.py`
**Type**: model browser (Ollama Cloud)

## Purpose

Model browser for **Ollama Cloud** (hosted Ollama at `https://ollama.com`). It fetches the model list from the
native `/api/tags` endpoint, sending the Bearer API key when one is set, and caches the result in
`provider_model_cache` (1 h TTL).

**No listing on ollama.com is auth-gated.** `/api/tags` answers 200 with no key at all, and so does the
OpenAI-compatible `/v1/models` — measured: 200 to a deliberately fake key. Inference is the only gated
operation (`/api/chat` → 401 without one). A model list therefore proves only that the endpoint is reachable:
an `ollama_cloud` row's availability probe reads `/v1/models`, and the Test button asks the gated path instead
(`availability.probe_key_accepted`).

## Differences from the local Ollama browser

- Base URL `https://ollama.com`, not `localhost:11434`
- Sends the `api_key` as a Bearer token
- `top_provider` = `ollama_cloud`
- Same model shape and transform (name, family, parameter size, quantization)

## Methods

- `browse_models(db, provider_id, api_key, base_url, filters)` — paginated browse; inherits filtering, sorting
  and pagination from `ModelBrowserService`
- `_fetch_models(db, provider_id, base_url, api_key)` — cache-first fetch, then `GET {base_url}/api/tags` with
  `Authorization: Bearer <key>`

## Dependencies

`httpx`, `provider_model_cache_service`, and the `ModelBrowserService` base.

## Wiring

- `models_router.py`: `provider_type == "ollama_cloud"` → this browser (an API key is required — 400 if missing,
  unlike local ollama)
- `llm_factory.py`: `_create_ollama_cloud_client` — ChatOpenAI against `https://ollama.com/v1`
  (OpenAI-compatible), api_key + base_url
- `factory.py`: the SUPPORTED_PROVIDERS entry (`ollama_cloud: cloud`)
- `ProviderConfigModal.tsx`: the `ollama_cloud` option

## Related

- [[atlas/services/providers/providerDiscoveryService|ProviderDiscoveryService]] — the cache-filling discovery
  method for the same provider
- [[atlas/services/providers|Services — Providers]] — the family map
