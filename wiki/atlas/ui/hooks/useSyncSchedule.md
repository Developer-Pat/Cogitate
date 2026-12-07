---
title: useSyncSchedule
type: atlas-hook
path: frontend/src/hooks/useSyncSchedule.ts
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/hook, domain/atlas-ui]
---
# useSyncSchedule

**Path**: `frontend/src/hooks/useSyncSchedule.ts`
**Type**: hook

## Purpose
Model-sync scheduling for ONE provider — get/set/disable the sync schedule, trigger a manual sync, refresh the sync status.

## Exported API
```typescript
export const useSyncSchedule = (providerId: number) => ({
  schedule, syncStatus, loading, error,
  setSchedule, disableSchedule, runSync, getSyncStatus,
})
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| schedulerService | domains/providers/schedulerService.ts | Schedule CRUD + sync trigger |

## Usage Example
```tsx
const { schedule, setSchedule, runSync, syncStatus } = useSyncSchedule(providerId)
```

## State / Data Flow
- On mount: loads the schedule and the sync status for `providerId`; both reload when the id changes
- **A provider with no schedule is not an error** — `schedulerService.getSyncSchedule` reports the backend's 404 as `null`, so `schedule` stays `null` and the panel offers "Enable Sync"; every other failure lands in `error`. The hook makes no request at all when nothing is selected (`providerId` 0).
- `setSchedule(hours)` sets or replaces the schedule and re-reads the status; `disableSchedule()` removes it and re-reads both
- `runSync()` triggers a sync, refreshes schedule + status, and RETURNS the status result (or `null` on failure)
- `setSchedule` / `disableSchedule` re-throw after setting `error`, so a caller can react; `runSync` does not

## Related
- `pages/ProviderDashboard.tsx` — calls the hook and passes the state down
- `components/features/providers/ModelSyncScheduler.tsx` — the panel that renders it (props, not the hook)