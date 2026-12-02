---
title: Curated Models
type: atlas-api
path: backend/app/api/v1/curated_models_router.py
category: api-atlas
order: 10
confidence: medium
verified: 2026-12-02
updated: 2026-12-02
tags: [type/api, domain/curated-models, status/active]
---

# Curated Models — API

## Purpose

Human-curated model list per provider (verified flag, category, free). DB is source of truth; config seed is fallback.

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| `GET` | `/api/v1/curated-models` | List Curated Models |
| `POST` | `/api/v1/curated-models` | Create Curated Model |
| `POST` | `/api/v1/curated-models/match` | Candidate models for an `llm_spec` — the substitution helper |
| `DELETE` | `/api/v1/curated-models/{curated_id}` | Delete Curated Model |
| `GET` | `/api/v1/curated-models/{curated_id}` | Get Curated Model |
| `PUT` | `/api/v1/curated-models/{curated_id}` | Update Curated Model |
| `POST` | `/api/v1/curated-models/{curated_id}/verify-window` | Verify one row's window against the provider's own claim |


## Status

**ACTIVE** — core facility, in use.

## Related

- [[atlas/api/routers/providers|Providers]]
- [[atlas/ui/components/features/providers/CuratedModelsManager|CuratedModelsManager]]
