---
title: curatedModelsService
type: atlas-service
path: frontend/src/services/domains/providers/curatedModelsService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# curatedModelsService

**Path**: `frontend/src/services/domains/providers/curatedModelsService.ts`
**Type**: module of five exported functions + one mapper — **no singleton class**, unlike its neighbours in this
fold
**Last Updated**: 2026-12-06

## Purpose

The curated model list: the human-owned recommendation layer over the `curated_models` table and
`/api/v1/curated-models`. Distinct from discovery (`provider_model_cache` + `modelBrowserService`): discovery
answers *what does the provider offer*, curation answers *what should we recommend*.

## Exported API

| Function | Request | Returns |
|---|---|---|
| `fetchCuratedModels(provider?)` | `GET /api/v1/curated-models[?provider=]` | `CuratedModel[]` — mapped from the DTO |
| `addCuratedModel(model)` | `POST /api/v1/curated-models` | `CuratedModel` |
| `updateCuratedModel(id, updates)` | `PUT /api/v1/curated-models/{id}` | `CuratedModel` |
| `removeCuratedModel(id)` | `DELETE /api/v1/curated-models/{id}` | void |
| `verifyCuratedModelWindow(rowId, refresh = false)` | `POST /api/v1/curated-models/{rowId}/verify-window` | `CuratedWindowVerification` (flat, no envelope) |
| `toCuratedModel(dto)` | — | maps the snake_case DTO to the frontend `CuratedModel` |

**The id split is the trap.** The frontend `CuratedModel.id` is the **model id** (it matches the provider's own
model ids); the `curated_models` **row id** travels separately as `curatedRowId`, and every write
(`updateCuratedModel`, `removeCuratedModel`, `verifyCuratedModelWindow`) takes the ROW id.

## Data Flow / Notes

- **`addCuratedModel` deliberately omits three things.** `is_free` is NOT sent — the API derives cost from the
  provider's cached pricing and **refuses a request that states it (422)**. `thinking` is sent only when a level
  was chosen; otherwise the API derives it from the provider's own claim rather than the form inventing `none`.
  `category` is sent only when set, so a row stores "not described" instead of a word a lower layer made up.
  `location` IS sent, defaulting to `'cloud'` — a default that reaches the row on purpose.
- **`verifyCuratedModelWindow`** checks one row's context window against the provider's own catalog claim. `refresh`
  asks the provider again before comparing; otherwise it reads the claim the discovery fetch already recorded, and
  `stale` / `age_hours` say how old that is rather than passing it off as fresh. The row ADOPTS the provider's
  number; a disagreement comes back as `mismatch`, reported not hidden. A refresh that cannot run is a `note`, not
  a failure — the check still reports what it read. The response is FLAT (no `{data: …}` envelope).
- `fetchCuratedModels` tolerates both answer shapes: the nested `{data: …}` envelope, or a bare array.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | all requests |
| `ApiResponse` | `@/types` | envelope |
| `CuratedModel` | `@/config/curatedModels` | the frontend shape; the config file is now a first-load fallback, not the source of truth |

## Usage Example

```tsx
const rows = await fetchCuratedModels(formData.provider)   // Tier 2 of the profile's model fetch
const check = await verifyCuratedModelWindow(editing.curatedRowId, true)
```

## Related

- `frontend/src/components/features/providers/CuratedModelsManager.tsx` — the full CRUD surface (all five functions)
- `frontend/src/components/AgentProfiles/ProfileDetail.tsx` — `fetchCuratedModels` (Tier 2 of the model fetch, after `modelBrowserService`)
- `frontend/src/pages/ProviderCapabilities.tsx` — `fetchCuratedModels` (sessionless)
- Backend: `backend/app/api/v1/curated_models_router.py`, `backend/app/domain/providers/curated_models_service.py`

## Deprecation / Obsolete Notes

Active — three consumers, no deprecation markers.
