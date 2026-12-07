---
title: useSystemHealth
type: atlas-hook
path: frontend/src/hooks/useSystemHealth.ts
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/hook, domain/atlas-ui]
---
# useSystemHealth

**Path**: `frontend/src/hooks/useSystemHealth.ts`
**Type**: hook (multi-export)

## Purpose
System health family — health status, per-service status, metrics, uptime, and a manual health-check action. React-Query backed.

## Exported API
```typescript
// useSystemHealth — ['system-health'], refetchInterval 30s, staleTime 15s
//   → the query spread + systemHealth, isHealthy, isDegraded, isUnhealthy
// useServiceStatus — ['service-status'], refetchInterval 60s
// useSystemMetrics — ['system-metrics'], refetchInterval 10s
// useUptime — ['uptime'] from healthService.getSystemStatus → data.uptime ?? 0, 60s
// useHealthCheck — { checkHealth } (healthService.checkHealth, invalidates ['system-health'])
```

- **`useServiceStatus` is a stub with no consumer.** It calls `healthService.getServiceStatus()`, which
  reports `NOT_IMPLEMENTED` (there is no per-service endpoint), so the query settles as an error; nothing
  mounts the hook.
- **`systemHealth.metrics` can be absent.** `getSystemHealth` leaves the block out when `/system/metrics`
  fails, so a reader must treat "no metrics" as unknown rather than as zero.

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| @tanstack/react-query | Library | useQuery / useQueryClient |
| healthService | services/index | getSystemHealth / getServiceStatus / getSystemMetrics / getSystemStatus / checkHealth |
| useSystemStore | stores/systemStore.ts | The health state other surfaces read |
| useNotificationStore | stores/notificationStore.ts | The failure and recovery toasts |
| outageGate | services/outageGate.ts | One announcement per outage episode |

## Usage Example
```tsx
const { systemHealth, isHealthy, refetch } = useSystemHealth()
const { checkHealth } = useHealthCheck()
```

## State / Data Flow
- **A failed poll does not toast every time.** The error-transition guard fires only when the error APPEARS (`wasErrorRef`), and even then only if `outageGate.markDown()` says this is the first down-detector of the episode — the apiClient and the status indicator announce the same outage, and one of them wins.
- **Recovery is the mirror**: healthy after a non-healthy reading raises "Backend Health Restored" only when `outageGate.markUp()` reports the episode closed.
- Every successful read writes the health into `useSystemStore`, which is what cards and indicators render from.
- `useHealthCheck().checkHealth()` is the manual probe: it POSTs and then invalidates `['system-health']` so the poll re-reads.

## Related
- `components/ui/BackendStatusIndicator.tsx` — the live consumer (header pill)
- `components/dashboard/QuickStats.tsx` — imports the hook, but the component is mounted nowhere
- `services/outageGate.ts` — the episode dedupe