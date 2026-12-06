---
title: providerConfigService
type: atlas-service
path: frontend/src/services/domains/providers/providerConfigService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# providerConfigService

**Path**: `frontend/src/services/domains/providers/providerConfigService.ts`
**Type**: service — `class ProviderConfigService implements IProviderConfigService`, exported as the singleton
`providerConfigService` (also the default export)
**Last Updated**: 2026-12-06

## Purpose

Provider configuration CRUD, plus the API-key pair, the connection test and a model resync. Every method throws
the server's message on `response.error` — nothing is swallowed here.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getProviders(includeInactive = false)` | `GET /api/v1/providers/config[?include_inactive=true]` | `ProviderConfigListResponse` |
| `getProvider(id)` | `GET /api/v1/providers/config/{id}` | `ProviderConfig` |
| `createProvider(config)` | `POST /api/v1/providers/config` | `ProviderConfig` |
| `updateProvider(id, config)` | `PUT /api/v1/providers/config/{id}` | `ProviderConfig` |
| `deleteProvider(id)` | `DELETE /api/v1/providers/config/{id}` | void |
| `setApiKey(id, apiKey)` | `POST /api/v1/providers/config/{id}/api-key` `{ api_key }` | void |
| `getApiKeyStatus(id)` | `GET /api/v1/providers/config/{id}/api-key` | `ApiKeyStatusResponse` — **no caller** |
| `testProvider(id)` | `POST /api/v1/providers/config/{id}/test` | `ProviderTestResponse` |
| `syncModels(id, forceRefresh = true)` | `POST /api/v1/providers/config/{id}/sync?force_refresh=` | `unknown` — **no caller** |

Provider ids are **numeric**. `getProviders` hides inactive providers unless `includeInactive` is passed — the
surfaces that must show a switched-off provider pass it.

## Data Flow / Notes

- Two methods are declared in the interface, implemented, and called by nothing: `getApiKeyStatus` and
  `syncModels`. The key surfaces use `setApiKey` and `testProvider`; the status read is dead API surface, not a
  deprecated one.
- `setApiKey` posts the plaintext key once — nothing is cached in the frontend, and `getApiKeyStatus` is the only
  read that would report whether one is stored.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | all calls |
| `IProviderConfigService`, `ProviderConfig*`, `ApiKeyStatusResponse`, `ProviderTestResponse` | `@/types/providers` | types |

## Usage Example

```tsx
await providerConfigService.setApiKey(provider.id, key)
```

## Related

- `frontend/src/hooks/useProviderConfig.ts` — the hook consumer
- `frontend/src/components/features/providers/ProviderKeyManager.tsx` — `setApiKey` / `testProvider`
- `frontend/src/components/features/providers/ProviderHealthModal.tsx` — the connection test
- `frontend/src/pages/ProviderCapabilities.tsx`, `frontend/src/pages/LocalServicesPage.tsx` — further consumers
  (five importer files in total)

## Deprecation / Obsolete Notes

Active — five consumers, no deprecation markers. `getApiKeyStatus` and `syncModels` are unreferenced.
