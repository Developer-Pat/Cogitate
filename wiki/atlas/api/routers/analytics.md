---
title: Analytics
type: atlas-api
path: backend/app/api/v1/analytics/router.py
category: api-atlas
order: 10
confidence: medium
updated: 2026-12-20
tags: [type/api, domain/analytics, status/active]
---

# Analytics — API

## Purpose

Cost/performance/usage analytics over usage logs.

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| `GET` | `/api/v1/analytics/costs` | Get Cost Breakdown — per `(provider, model)` row carries the realised spend, `avg_cost_per_1k_tokens`, and `rate` (listed per-1K prompt/completion in the cost path's own source order — provider catalogue price where it has one (`origin: provider_catalog`), the public price map for a windowed vendor (both tiers, source URL) and for gaps (`origin: public_catalog`); `null` when nothing prices the model). Top-level `price_catalog` carries the provenance (`source`, `loaded_at`, `source_revision`, `url`, `fallback_reason`) and the disclaimer. |
| `GET` | `/api/v1/analytics/performance` | Get Performance Metrics |
| `GET` | `/api/v1/analytics/usage` | Get Usage Stats |
| `POST` | `/api/v1/analytics/prices/refresh` | Re-fetch the public price map (LiteLLM) — the Costs page's "Update prices" action (user-initiated). Returns `{refreshed, model_count, reason, catalog}`; a failed fetch leaves the loaded map untouched and says why. |


## Status

**ACTIVE** — core facility, in use.

## The price catalog

The rates come from the LiteLLM price map (`backend/app/domain/providers/price_catalog.py`); the
cost writer prices a windowed vendor (DeepSeek) at the tier for the call's UTC time. Full account:
[[dev-notes/configuration/pricing-catalog|The Pricing Catalog]].

## Related

- [[atlas/api/routers/providers|Providers]]
- [[atlas/ui/pages/Analytics|Analytics page]]
