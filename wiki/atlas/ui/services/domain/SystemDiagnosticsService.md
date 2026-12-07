---
title: System Diagnostics Service
type: atlas-service
path: frontend/src/services/domain/SystemDiagnosticsService.ts
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/service, domain/atlas-ui]
---
# System Diagnostics Service

**Path**: `frontend/src/services/domain/SystemDiagnosticsService.ts`
**Type**: service (class + singleton export)

## Purpose

The MANUAL system-diagnostics client. It feeds the Debugging page's **Diagnostics** tab: live
CPU/memory/disk metrics (a 10-second poll) and one run of the backend's three health checks. It is the
backup a user reaches when the app misbehaves; Exa's automatic sweep on application
initialisation/activation is a separate mechanism (off today, and it needs a configured provider).

- Pulls metrics from `GET /api/v1/diagnostics/metrics`; runs the checks through
  `POST /api/v1/diagnostics/run`.
- Caches both in memory and pushes reactive updates to subscribers (no React/Zustand dependency).
- Leaves its poll to the consumer: `startMetricsSync()` on mount, `stopMetricsSync()` on unmount.

## Exported API

### Types (all exported)

```typescript
export type DiagnosticStatus = 'pass' | 'fail' | 'warning'
export type MetricTrend = 'up' | 'down' | 'stable'

export interface SystemMetric {
  name: string
  value: number
  unit: string
  status: 'healthy' | 'warning' | 'critical'
  threshold: number
  trend: MetricTrend
  timestamp?: string   // not sent per metric today; the response carries one top-level timestamp
}

export interface DiagnosticResult {
  id: string
  name: string
  status: DiagnosticStatus
  message: string
  timestamp: string
  details?: string
  metric?: { name: string; value: number; unit: string; threshold: number }
  duration?: number
}
```

One non-exported interface remains: `DiagnosticsRunResponse` (`{ results: DiagnosticResult[] }`).

### Class `SystemDiagnosticsService` (exported) — methods

```typescript
constructor()                        // starts NOTHING — the consumer owns the poll
getMetrics(): SystemMetric[]         // cached metrics (copy)
getDiagnostics(): DiagnosticResult[] // cached diagnostic results (copy)
subscribeToMetrics(callback): () => void       // immediate callback with current state; returns unsubscribe
subscribeToDiagnostics(callback): () => void
runDiagnostics(): Promise<DiagnosticResult[]>  // POST /diagnostics/run; rejects with the server's message on a refused run
loadMetrics(): Promise<void>         // GET /diagnostics/metrics; updates cache + lastSyncTime; rejects on a refused read
startMetricsSync(): void             // starts the 10 s poll — the CONSUMER calls this on mount
stopMetricsSync(): void              // clears the interval — the consumer calls this on unmount
clearMetrics(): void                 // empties the metric cache, notifies subscribers
clearDiagnostics(): void             // empties the diagnostic cache, notifies subscribers
destroy(): void                      // stopMetricsSync + clears every subscriber
getStatus(): { metricCount, diagnosticCount, metricSubscriberCount, diagnosticSubscriberCount, isLoading, lastSyncTime }
```

### Singleton

```typescript
export const systemDiagnosticsService = new SystemDiagnosticsService()
```

Instantiated at module load; importing the module now starts **no timer** — the constructor is empty of
side effects.

## Endpoints

All requests go through `apiClient` (base `VITE_API_URL`, else `window.location.origin`).

| Method | Endpoint | Purpose | Backend status |
|--------|----------|---------|----------------|
| POST | `/api/v1/diagnostics/run` | Run all three checks | Exists (`diagnostics/router.py` `run_all_diagnostics`, psutil-backed) — returns `{results, total, passed, warnings, failed}` |
| GET | `/api/v1/diagnostics/metrics` | Live system metrics | Exists (`get_diagnostics_metrics`) — returns `{metrics: [{name, value, unit, status, threshold, trend}], timestamp}` |

Backend routes with no client (kept as an API surface): `GET /api/v1/diagnostics` (list with the three
checks), `POST /{id}/run` (one check, result returned bare), `POST /{id}/resolve`, `DELETE /{id}`,
`DELETE /resolved`. The client does not call `/api/v1/health`; that endpoint answers
`{"status": "healthy"}` and says less than the three metric cards already show.

## Dependencies

| Dependency | Type | Purpose |
|------------|------|---------|
| `apiClient` (`../apiClient`) | singleton client | the two requests (`EnhancedApiClient`: 10 s timeout, 3 retries, Bearer auth) |
| `frontendLoggingService` (`../frontendLoggingService`) | singleton service | info/error logging for every operation |

## Usage Example

```tsx
useEffect(() => {
  const unsubMetrics = systemDiagnosticsService.subscribeToMetrics(setMetrics)
  systemDiagnosticsService.startMetricsSync()
  systemDiagnosticsService.loadMetrics().catch((err) => addError('Diagnostics', String(err)))
  return () => { systemDiagnosticsService.stopMetricsSync(); unsubMetrics() }
}, [addError])
```

## Data Flow / Notes

- **The poll belongs to the consumer.** `startMetricsSync()` sets a 10-second interval that calls
  `loadMetrics()`; the Diagnostics tab starts it on mount and stops it on unmount. The constructor starts
  nothing, so importing the module (a test, a type import, a future caller) can never leave a timer
  running.
- **Envelope discipline.** `apiClient` resolves `{error}` rather than throwing; both `loadMetrics()` and
  `runDiagnostics()` check the envelope and reject with the server's message, so a refused read never
  renders as "no metrics" and a refused run never resolves with the previous cache.
- **Subscriber pattern.** Both subscribe methods invoke the callback immediately with current state and
  return an unsubscribe closure; `clearMetrics`/`clearDiagnostics` also notify.
- **Concurrency guard.** `runDiagnostics()` returns the cached results while a run is in flight
  (`isLoading`), reset in `finally`.
- **Timestamps.** A diagnostics result's `timestamp` is a Unix-seconds float from the backend while the
  type says `string`; the metrics response carries one top-level numeric `timestamp` and no per-metric
  one. The tab renders neither.

## Related

| Consumer | Path | Relationship |
|----------|------|--------------|
| `DiagnosticsTab` | `frontend/src/components/features/debugging/DiagnosticsTab.tsx` | the only consumer: subscribes to both caches, owns the poll, renders the cards and the run's results |
| `Debugging` page | `frontend/src/pages/Debugging.tsx` | mounts the tab (the `diagnostics` tab) |
| Unit tests | `frontend/src/services/domain/__tests__/SystemDiagnosticsService.test.ts` | constructs the class directly; pins the no-poll constructor and the envelope refusals |

## Deprecation / Obsolete Notes

Active — one consumer, the manual surface on the Debugging page. The methods that failed against the live
API (a history read with no route, a single-check read through a `data` wrapper the backend does not
send, and a health read whose fallback answered `overall: 'healthy'` from a literal) are gone rather than
repaired: nothing called them, and the tab's metric cards carry the health signal without a second,
fabrication-prone path.
