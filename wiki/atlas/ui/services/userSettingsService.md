---
title: userSettingsService
type: atlas-service
path: frontend/src/services/userSettingsService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# userSettingsService

**Path**: `frontend/src/services/userSettingsService.ts`
**Type**: service — `class UserSettingsService`, exported as the singleton `userSettingsService` (named and default)

## Purpose

Persists the whole settings tree to the backend under a user key. It is a thin pass-through: read, replace,
delete. There is no merge and no partial update — `updateSettings` PUTs the entire `Settings` object, so a
caller holding a stale copy overwrites whatever landed in between.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getSettings(userKey = 'default')` | `GET /api/v1/settings?user_key=<key>` | `Settings` |
| `updateSettings(settings, userKey = 'default')` | `PUT /api/v1/settings?user_key=<key>` body `{ settings }` | `Settings` — the stored copy |
| `deleteSettings(userKey = 'default')` | `DELETE /api/v1/settings?user_key=<key>` | `void` |

```typescript
interface UserSettingsResponse { user_key: string; settings: Settings; updated_at: string }
```

## Data Flow / Notes

- **The methods return the unwrapped `Settings`, not the envelope.** Each unwraps `response.data.settings` and
  throws `Error('No response data from server')` when the envelope carries no data, so a failed read surfaces
  as a rejection rather than an empty object.
- **All three log and rethrow**: a debug line with `updated_at` on success, an error line on failure. They do
  not toast — the caller owns the message.
- `userKey` defaults to `'default'`; nothing in the app passes another value.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | all three requests |
| `Settings` | `@/types/settings` | the payload type |
| `frontendLoggingService` | `@/services/frontendLoggingService` | success / failure lines |

## Consumers

`stores/settingsStore.ts` — the only consumer. The Settings page does not import this service; it goes through
the store.

## Usage Example

```tsx
await userSettingsService.updateSettings(settings)   // whole tree, not a patch
```

## Related

- `frontend/src/stores/settingsStore.ts` — the frontend-side settings state and this service's only caller
- [[atlas/ui/services/apiClient|apiClient]] — the transport

## Deprecation / Obsolete Notes

Active — one consumer, reached only through the store.
