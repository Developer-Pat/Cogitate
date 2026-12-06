---
title: schedulerService
type: atlas-service
path: frontend/src/services/domains/providers/schedulerService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# schedulerService

**Path**: `frontend/src/services/domains/providers/schedulerService.ts`
**Type**: service — `class SchedulerService implements ISchedulerService`, exported as the singleton
`schedulerService` (also the default export)
**Last Updated**: 2026-12-06

## Purpose

Automatic model-sync schedules. **Every method is per provider** — there is no global schedule: the schedule
belongs to one provider row.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getSyncSchedule(providerId)` | `GET /api/v1/providers/sync-schedule/{providerId}` | `SyncScheduleResponse` |
| `setSyncSchedule(providerId, intervalHours)` | `POST /api/v1/providers/sync-schedule/{providerId}` `{ sync_interval_hours }` | `SyncScheduleResponse` |
| `disableSync(providerId)` | `DELETE /api/v1/providers/sync-schedule/{providerId}` | void |
| `runSync(providerId)` | `POST /api/v1/providers/sync-schedule/{providerId}/run` | `SyncStatusResponse` |
| `getSyncStatus(providerId)` | `GET /api/v1/providers/sync-schedule/status/{providerId}` | `SyncStatusResponse` |

## Data Flow / Notes — the mock fallbacks

- **`getSyncSchedule` never fails.** A provider id of 0/undefined, or any error on the request, returns a
  synthesised default: `sync_interval_hours: 24`, `sync_enabled: false`, `last_sync_status: 'idle'`, both
  timestamps null. A failed read therefore renders as **"no sync configured"**, indistinguishable from a provider
  that genuinely has none.
- **`getSyncStatus` does the same**, returning `status: 'idle'`, `message: 'Backend not available'`.
- **`runSync` does the same on error**, returning `status: 'error'` with `message: 'Backend endpoint not available'`
  — the one fallback that is honest about failing, because a manual run has a visible outcome.
- **The writes throw.** `setSyncSchedule` and `disableSync` rethrow, and all three id-guarded methods throw
  `Invalid provider ID` on a 0/undefined id before any request is made.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the five calls |
| `frontendLoggingService` | `@/services/frontendLoggingService` | debug/warning lines on the fallbacks |
| `ISchedulerService`, `SyncScheduleResponse`, `SyncStatusResponse`, `SyncScheduleRequest` | `@/types/providers` | types |

## Usage Example

```tsx
const schedule = await schedulerService.getSyncSchedule(providerId)
await schedulerService.setSyncSchedule(providerId, 12)
```

## Related

- `frontend/src/hooks/useSyncSchedule.ts` — the only consumer (all five methods)
- `frontend/src/components/features/providers/ModelSyncScheduler.tsx` — the UI, through the hook

## Deprecation / Obsolete Notes

Active — one hook consumer, no deprecation markers. The two read fallbacks are deliberate but silent: they do
not distinguish "backend unavailable" from "nothing configured" in the returned data.
