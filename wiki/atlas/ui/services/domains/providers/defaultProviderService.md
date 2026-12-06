---
title: defaultProviderService
type: atlas-service
path: frontend/src/services/domains/providers/defaultProviderService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# defaultProviderService

**Path**: `frontend/src/services/domains/providers/defaultProviderService.ts`
**Type**: service — `class DefaultProviderService implements IDefaultProviderService`, exported as the singleton
`defaultProviderService` (no default export)
**Last Updated**: 2026-12-06

## Purpose

The system-wide default LLM provider: read it, set it (optionally pinning the model), and lazily initialize one
when none exists.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getDefaultProvider()` | `GET /api/v1/providers/default` | `DefaultProviderResponse` |
| `setDefaultProvider(providerId, model?)` | `PUT /api/v1/providers/default` | `DefaultProviderResponse` |
| `initializeDefaultProvider()` | `POST /api/v1/providers/initialize-default` | `InitializeDefaultProviderResponse` |

`setDefaultProvider` takes a **numeric provider id** and an optional model slug; with no model the body is
`{ provider_id }` alone, so the backend keeps its own choice.

**All three methods catch and return an error envelope — they never throw.** A failed read arrives as
`{ data: undefined, error: { code: 'UNKNOWN', message }, status: 500 }`, so a caller must test `response.error`
(the hook does). Each call also logs through `frontendLoggingService` at info on success and error on failure.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the three calls |
| `frontendLoggingService` | `@/services/frontendLoggingService` | per-call info/error lines |
| `DefaultProviderResponse`, `SetDefaultProviderRequest`, `InitializeDefaultProviderResponse` | `@/types/providers/default` | types |

## Usage Example

```tsx
await defaultProviderService.setDefaultProvider(provider.id, provider.model)
```

## Related

- `frontend/src/hooks/useDefaultProvider.ts` — the only consumer
- `frontend/src/components/features/providers/DefaultProviderConfig.tsx` — the UI, through the hook

## Deprecation / Obsolete Notes

Active — one hook consumer, no deprecation markers.
