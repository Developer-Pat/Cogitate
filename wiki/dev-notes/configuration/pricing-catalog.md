---
title: The Pricing Catalog
category: dev-notes
subtopic: Configuration
confidence: high
created: 2026-12-20
updated: 2026-12-20
tags: [type/dev-note, domain/configuration, domain/providers]
---

# The Pricing Catalog

Where the app's model prices come from, how DeepSeek's two-tier schedule is priced, and what the
Analytics / Costs page shows beside the realised spend. The ruling behind it (2026-12-20):
**outsource the price tracking; be honest about accuracy** — no price literals in our code and no
price database of our own.

## The source

**The LiteLLM price map** — `litellm.model_cost`, shipped inside the installed `litellm` package
(third-party data; ~7,000+ entries). One read of it lives in
`backend/app/domain/providers/price_catalog.py`:

- `lookup(provider, model, provider_type=None)` → a `PriceQuote` (per-1K prompt/completion, the
  entry's `source` URL, and `off_peak` when the vendor has time tiers) or `None`;
- `rate_at(quote, at)` → `(prompt_per_1k, completion_per_1k, tier)` — `off_peak` inside the
  vendor's windows, `peak` outside (a model with no schedule reads `standard`);
- `rate_card(provider, model)` → the display shape (`prompt_per_1k`, `completion_per_1k`,
  `off_peak`, `source`);
- `catalog_info()` → the loaded map's provenance (`source`: `local` = the package bundle,
  `remote` = fetched from the upstream URL; `loaded_at`; `source_revision` git blob id; `url`;
  `fallback_reason`) plus `PRICE_CATALOG_DISCLAIMER`;
- `refresh()` → awaits LiteLLM's own `refetch_model_cost_map` and reports
  `{refreshed, model_count, reason, catalog}` (`ModelCostMapReloaded` / `ModelCostMapReloadUnavailable`).

A stored model string may carry the row's own handler/provider prefix or litellm's `~` escape
(`deepseek/deepseek-flash`, `~deepseek/deepseek-v4-flash-latest`) while the map keys the provider-
qualified form — `lookup` tries the bare id (`litellm_route.provider_model_id`), the stored string,
and the `<provider>/…`/`<handler>/…` forms. A vendor prefix on a multi-vendor catalogue
(`mistralai/mistral-5-nano` on OpenRouter) is part of the id and stays.

## Freshness — and what "Update prices" does

There is no per-entry timestamp. The map is refreshed in two ways:

1. **At process import** — litellm loads the bundled map, then (unless
   `LITELLM_LOCAL_MODEL_COST_MAP=True`) a background thread fetches the upstream
   `model_prices_and_context_window.json` (GitHub raw) and installs it; `catalog_info()['source']`
   flips to `remote`. The app sets no override, so boot refreshes the map.
2. **On demand** — `POST /api/v1/analytics/prices/refresh` (the Analytics page's **Update prices**
   button) asks the domain `refresh()`, i.e. litellm's `refetch_model_cost_map`. The response
   carries `refreshed`, `model_count` (on success) or `reason` (on failure), and the fresh
   `catalog` provenance. A failed fetch leaves the loaded map untouched and says why.

The surfaces show the provenance beside the disclaimer: the source label (`fetched from the public
map` / `bundled with the installed package`; a `fallback_reason` is printed) and `loaded_at`.

## The time tiers (DeepSeek)

DeepSeek's entry carries the PEAK rate as its base (`input_cost_per_token` /
`output_cost_per_token`) and `off_peak_pricing` with the discounted rates and the UTC windows the
same way litellm defines them: `hours_utc` as `"HH:MM-HH:MM"` (or a list), a window may wrap past
midnight, an equal-ended window (`00:00-00:00`) is the whole day; `weekdays` as ISO-8601 numbers
(1 = Monday … 7 = Sunday) or English day names, omitted = every day; a top-level `hours_utc`
applies every day; the rules are a union; `weekday_timezone` names the calendar weekday (default
UTC). For DeepSeek that is Mon–Fri 00–01, 04–06, 10–24 UTC plus all weekend off-peak; the
complement (01–04, 06–10 Mon–Fri) is peak.

## What a call is billed at (tier-at-call-time)

`price_catalog.price_for_call(provider, model, cache_pricing, at=None, provider_type=None)` is the
cost path's source order, stated once:

1. a model **with off-peak windows** is priced from the public map at the call's UTC time — peak
   base or off-peak rates (only the map knows the schedule; a cached scalar cannot express it);
2. otherwise the provider's own catalog price (`provider_model_cache.pricing_*`, e.g. OpenRouter's
   published rates) wins — a vendor's rate is not replaced by a third party's;
3. the public map fills in when the provider cache has no price (direct DeepSeek, whose API
   publishes none);
4. `None` when neither has one — `calculate_cost` logs the pricing gap and treats it as $0.

Call sites: `ChatService._log_usage` (the `usage_logs.cost_usd` writer) and the chat stream's
per-attempt observability pricing (`api/v1/chat/router.py`) — both use `price_for_call`.

**DeepSeek's own client carries no prices.** `deepseek_client._transform_model` fills
`pricing_prompt`/`pricing_completion` from `price_catalog.lookup("deepseek", id)` (per-token, the
cache column unit); no catalog entry → `0.0` (the cache's "no published price" convention), never an
invented number. DeepSeek's `GET /models` publishes no pricing; the map's `source` URL
(`api-docs.deepseek.com/quick_start/pricing`) is the vendor page.

## The rate card on Analytics / Costs

`GET /api/v1/analytics/costs` returns, per `(provider, model)` row: `provider`, `model`, the
realised `cost_usd`/`tokens`/`requests`/`avg_cost_per_1k_tokens`, and **`rate`** — in the SAME
source order the cost uses (`price_catalog.rate_card`): a windowed model (DeepSeek) from the public
map with both tiers and the vendor `source` URL; otherwise the provider's own catalogue price
(`provider_model_cache`) where it has one (`origin: provider_catalog`); otherwise the public map
(`origin: public_catalog`); `null` when nothing prices the model. The response carries a top-level
**`price_catalog`** block (`source`, `loaded_at`, `source_revision`, `url`, `fallback_reason`,
`disclaimer`).

The Costs tab (`frontend/src/pages/Analytics.tsx`) renders:

- a **Listed rate (per 1K)** column: prompt / completion, with the off-peak line beside it where
  the vendor has a tier; an unpriced model reads `unknown` (never `$0`) and raises ONE warning
  toast per distinct set of unpriced models;
- the disclaimer paragraph and the as-of/source line from `price_catalog`;
- an **Update prices** pill in the Cost Breakdown card (POSTs `/analytics/prices/refresh`, toasts
  the outcome, re-reads the costs on success).

Disclaimer wording (`PRICE_CATALOG_DISCLAIMER`): *"Prices are best-effort estimates from a public
catalog (LiteLLM). They can change at any time and may be out of date, and they do not include
promotional discounts."*

## What is not a source

- **DeepSeek's API** — `/models` has no price fields; the chat `usage` carries tokens only.
- **The provider cache for direct DeepSeek** — its rows come from `deepseek_client`, which now
  reads the map (so the cache mirrors it; a stale cached row cannot outrank a windowed model,
  because `price_for_call` prices windowed models from the map).
- **`ProviderService.PRICING`** — the hand-added fallback table in `services.py`; the source order
  puts it last (unknown model → 0 with a logged pricing gap). Not extended with new prices.

## Where the code lives

| piece | path |
|---|---|
| the price catalog (lookup, tiers, provenance, refresh) | `backend/app/domain/providers/price_catalog.py` |
| DeepSeek client (prices from the catalog, no literals) | `backend/app/domain/providers/deepseek_client.py` |
| cost writer | `backend/app/domain/chat/services.py` (`_log_usage`) |
| per-attempt observability pricing | `backend/app/api/v1/chat/router.py` |
| costs API + refresh endpoint | `backend/app/domain/analytics/services.py`, `backend/app/api/v1/analytics/router.py` |
| the rate card UI | `frontend/src/pages/Analytics.tsx` |
| tests | `backend/tests/unit/providers/test_price_catalog.py`, `test_deepseek_catalog_pricing.py`, `backend/tests/api/v1/test_analytics_pricing_api.py`, `frontend/src/pages/__tests__/Analytics.pricing.test.tsx` |

## How to check this page is still true

- Live costs shape: `curl -s "localhost:8000/api/v1/analytics/costs?period=30d"` — read
  `price_catalog` and a row's `rate`.
- The catalog read: `python3 -c "from app.domain.providers import price_catalog as pc; print(pc.catalog_info()); print(pc.lookup('deepseek','deepseek-flash'))"`
  from `backend/` with the venv (loads the installed map; no network).
- The window rules: `grep -n "def rate_at\\|def _in_hours\\|def _window_open" backend/app/domain/providers/price_catalog.py`
  and the tests above — a change to the tier rule fails them in the same commit.

## Related

- [[dev-notes/api/capability-system|The Capability System]] — the resolver whose candidates name the provider/model a call is priced for
- [[dev-notes/configuration/adding-a-model|Adding a New Model]] — curated model intake; pricing entries come from the provider catalogue
- [[dev-notes/configuration/adding-a-provider|Adding a New Provider]]
- [[atlas/api/routers/analytics|Analytics — API]]
