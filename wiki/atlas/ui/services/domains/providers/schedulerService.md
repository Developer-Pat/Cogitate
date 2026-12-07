---
title: schedulerService
type: atlas-service
path: frontend/src/services/domains/providers/schedulerService.ts
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/service, domain/atlas-ui]
---
# schedulerService

**Path**: `frontend/src/services/domains/providers/schedulerService.ts`
**Type**: service — `class SchedulerService implements ISchedulerService`, exported as the singleton
`schedulerService` (also the default export)
**Last Updated**: 2026-12-07

## Purpose

Automatic model-sync schedules. **Every method is per provider** — there is no global schedule: the schedule
belongs to one provider row.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getSyncSchedule(providerId)` | `GET /api/v1/providers/sync-schedule/{providerId}` | `SyncScheduleResponse`, or `null` when the provider has no schedule (the backend's 404) |
| `setSyncSchedule(providerId, intervalHours)` | `POST /api/v1/providers/sync-schedule/{providerId}` `{ sync_interval_hours }` | `SyncScheduleResponse` |
| `disableSync(providerId)` | `DELETE /api/v1/providers/sync-schedule/{providerId}` | void |
| `runSync(providerId)` | `POST /api/v1/providers/sync-schedule/{providerId}/run` | `SyncStatusResponse` |
| `getSyncStatus(providerId)` | `GET /api/v1/providers/sync-schedule/status/{providerId}` | `SyncStatusResponse` — `not_configured` / `ok` / `pending` / `disabled` / `error` |

## Data Flow / Notes — the three states, kept apart

- **No schedule is NOT a failure.** The backend answers `404` when a provider has no schedule row, and
  `getSyncSchedule` reports that as `null`. Every other failure THROWS — a read that failed and a provider
  with no schedule used to come back as the same synthesised `{24h, disabled, idle}` object, so a broken
  read rendered as "no sync configured".
- **Status has its own vocabulary and the backend owns it.** `/status/{id}` answers `200` with
  `not_configured` when there is no schedule, otherwise `ok` / `pending` / `disabled` / `error`. A failed
  read throws; it used to answer `{status: 'idle', message: 'Backend not available'}`, which reads as
  "nothing scheduled".
- **`runSync` throws when the run could not start.** It used to answer
  `{status: 'error', message: 'Backend endpoint not available'}` — a sync RESULT, which reads as a run
  that happened and failed rather than one that never began.
- **Every method is id-guarded.** A 0/undefined provider id throws before any request; the hook does not
  call at all when nothing is selected.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the five calls |
| `frontendLoggingService` | `@/services/frontendLoggingService` | error lines on the two write paths |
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

Active — one hook consumer, no deprecation markers. The reads no longer synthesise data: absence is `null`
(no schedule) and failure is a throw, so the panel can tell the three states apart.
