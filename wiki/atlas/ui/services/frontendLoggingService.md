---
title: Frontend Logging Service
type: atlas-service
path: frontend/src/services/frontendLoggingService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# Frontend Logging Service

**Path**: `frontend/src/services/frontendLoggingService.ts`
**Type**: module — the service object `frontendLoggingService`, plus three module-level exports that own the
backend transport (`enqueueForBackend`, `flushBackendQueue`) and the level floor (`MIN_LOG_LEVEL`)

## Purpose

The frontend's single logging funnel. Every caller writes `frontendLoggingService.<level>(source, message,
context?)`; the funnel then applies three independent gates and two destinations:

| Gate | What it cuts |
|---|---|
| **the floor** — `MIN_LOG_LEVEL = 'info'` | a LEVEL: `debug` rows are dropped outright |
| **the limiter** — 3 identical rows per 5 s window | REPETITION: the same `source::message` again and again |
| **the queue** — 50 rows or 2 s, whichever first | REQUESTS: rows ship in batches, not one POST each |

What survives is written to `globalLogStore` (the in-memory ring buffer, for instant UI) and queued for
`POST /api/v1/logs/frontend/batch` (for persistence).

**A gated row never reaches the store.** The floor and the limiter both return before
`globalLogStore.addLog`, so the Logs page shows neither `debug` rows nor suppressed repeats. `error` and
`critical` bypass the limiter by design (`skipRateLimit: true`).

## Exported API

```ts
export type LogLevel = 'debug' | 'info' | 'warning' | 'error' | 'critical'
export const MIN_LOG_LEVEL: LogLevel = 'info'

export function enqueueForBackend(entry: BackendLogPayload): void   // never throws
export function flushBackendQueue(): Promise<void>                  // ships what is queued
export function getLogSuppressionSummary(): Record<string, number>   // suppression counts by key

export interface FrontendLogEntry {
  timestamp: string
  level: LogLevel
  source: string
  message: string
  context?: Record<string, unknown>
  userAgent?: string
  url?: string
  sessionId?: string
  traceId?: string
}

export const frontendLoggingService = {
  async sendLog(entry: FrontendLogEntry, options?: { skipRateLimit?: boolean }),
  async sendBatchLogs(entries: FrontendLogEntry[]),
  debug(source, message, context?),      // below the floor — dropped
  info(source, message, context?),
  warning(source, message, context?),
  error(source, message, error?, context?),     // skipRateLimit
  critical(source, message, error?, context?),  // skipRateLimit
  logMessageSync(sessionId, messageId, role, status, duration?, error?),
  logStreamingMetrics(sessionId, messageId, metrics),
  logStateUpdateTiming(source, operation, duration, context?),
}
```

`sendLog` resolves `{ data, status, timestamp }` and never rejects: the floor returns
`data.id = 'below-level'`, the limiter returns `data.id = 'suppressed'` with `suppressedCount`, and an internal
throw resolves as a 500-shaped response with `error.code = 'logging_service_error'`. The convenience methods are
fire-and-forget — they `.catch()` and `console.error`.

## Endpoints

One, and only through `logsService`:

| Endpoint | Method | Path |
|---|---|---|
| `/api/v1/logs/frontend/batch` | POST | `logsService.sendBatchLogsToBackend(batch)` — the only backend path the funnel uses |

`/api/v1/logs/frontend` (the single-row POST) still exists on the backend but the frontend no longer calls it
from this funnel.

## Data Flow / Notes

- **The queue.** `enqueueForBackend()` returns immediately when
  `loggingConfigService.isBackendLoggingEnabled()` is false (its default is **true**). Otherwise it pushes and
  flushes on whichever comes first: **50 rows**, or a **2 s** timer armed by the first row of a batch.
- **Two lifecycle flushes.** The module registers `visibilitychange` (when the document becomes `hidden`) and
  `beforeunload` to flush the tail — a hidden tab is exactly when the queue would otherwise sit.
- **Failures are swallowed.** `flushBackendQueue()` clears the batch, posts it, and ignores any error:
  backend logging is best-effort, and the in-memory store plus `localStorage` are the reliable record.
- **The limiter enforces ONE rule.** Only `maxIdenticalLogs` (3) within `dedupeWindowMs` (5000) is checked.
  `maxLogsPerSecond` (10) is deliberately **not** enforced: it suppressed distinct rows during a burst, which
  is the complaint that got the limiter disabled in the first place, and the queue made bursts cheap.
  Suppression warns once per unique key on `console.warn` (never through `sendLog` — that would recurse), and
  `getLogSuppressionSummary()` exposes the counts.
- **`debug()` is inert at the default floor.** It builds a row, `sendLog` rejects it at the floor, and nothing
  is stored or shipped. Raising `MIN_LOG_LEVEL` to `'warning'` would silence `info` the same way.
- **Context.** Sanitized before storage: `undefined` and functions dropped, objects whose
  `JSON.stringify` exceeds 1000 chars dropped; `userAgent` and `url` are merged in; `sessionId` rides as
  `session_id` on the wire. Timestamps are local `YYYY-MM-DD HH:MM:SS`, so the merged feed sorts against
  backend rows.
- **Level derivation.** `logMessageSync` maps status → level (`failed` → `error`, `retry` → `warning`, else
  `info`); `logStateUpdateTiming` maps `duration > 1000` ms → `warning`, else `info`.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `globalLogStore` | `@/services/logStoreInstance` | the in-memory buffer (newest-first, 1000 in memory, last 500 persisted) |
| `logsService.sendBatchLogsToBackend` | `@/services/logsService` | the batch POST — called directly, never via `sendBatchLogs` (which would double-write the store) |
| `loggingConfigService.isBackendLoggingEnabled()` | `@/services/domain/LoggingConfigService` | the gate on backend shipping |
| `LogEntry`, `ApiResponse` | `@/types` | shapes |

## Consumers

**110 modules** import it (test files excluded) — the widest consumer set in `services/`, which is the point:
one funnel, one place to change the rules.

## Usage Example

```ts
import { frontendLoggingService } from '@/services/frontendLoggingService'

frontendLoggingService.info('SessionManager', 'Session created', { sessionId })
frontendLoggingService.warning('useSSE', 'Reconnecting to stream', { attempt: 3 })
frontendLoggingService.error('ErrorBoundary', 'Component crashed', error, { componentName: 'ChatView' })

frontendLoggingService.logMessageSync(sessionId, messageId, 'assistant', 'failed', 1200, err)
frontendLoggingService.logStateUpdateTiming('useSessionManagement', 'loadSessions', 1240)
```

## Related

- [[atlas/ui/services/logStoreInstance|logStoreInstance]] — the buffer that holds what survives the gates
- [[atlas/ui/services/logsService|Logs Service]] — owns `sendBatchLogsToBackend`, the transport
- [[atlas/ui/pages/Logs|Logs]] — the reader of the same store

## Deprecation / Obsolete Notes

Active — the app-wide logging convention.
