---
title: logStoreInstance
type: atlas-service
path: frontend/src/services/logStoreInstance.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# logStoreInstance

**Path**: `frontend/src/services/logStoreInstance.ts`
**Type**: service — `class LogStore` (not exported) behind the exported singleton `globalLogStore`, held on
`window.__cogitateLogStore`

## Purpose

The single in-memory log buffer both logging services write to, persisted to `localStorage` so the log survives
a page navigation. It exists as a separate module because `frontendLoggingService` depends on it — importing
that service here would close a cycle, so the store is the leaf both sides can share.

The `window` handle is deliberate: it guarantees one instance regardless of what the bundler does with module
instances.

## Exported API

```typescript
export { globalLogStore }   // instance of LogStore
```

| Method | Returns |
|---|---|
| `addLog(entry)` | `void` — stamps a unique id, unshifts (newest first), trims, persists |
| `getLogs(filters?)` | `LogEntry[]` — filters by `level[]`, `source[]`, `search` (message or source, case-insensitive), `startDate`, `endDate` |
| `getLogById(id)` | `LogEntry \| undefined` |
| `getSources()` | `string[]` — distinct sources, sorted |
| `getStats()` | `{ total, byLevel, bySource, recentActivity, frontendLogs, backendLogs }` |
| `getLength()` | `number` |
| `clearLogs()` | `void` — empties memory, resets the counter, removes the storage key |

## Data Flow / Notes

- **Two bounds, not one.** 1000 entries are kept in memory; only the newest **500** are persisted under
  `localStorage['cogitate_logs']` as `{ logs, counter, timestamp }`. A reload therefore restores at most 500.
- **Newest first.** `addLog` unshifts; every filter preserves that order.
- **`recentActivity` is the last 60 s**, computed at call time.
- **`getStats()` classifies by source prefix, not by origin**: `frontend`, `ui/*`, `components/*` count as
  frontend; `backend`, `api/*`, `services/*` as backend. A source matching none of those counts in `total` but
  in neither bucket, so the two do not sum to the total.
- The store swallows storage errors in both directions (a disabled or full quota reads as empty and a write is
  dropped) — logging must never throw.

## Dependencies

`@/types` only (`LogEntry`, `LogFilter`). No service imports — that is the point of the module.

## Consumers

Two, both in `services/`: `logsService.ts` and `frontendLoggingService.ts`. Nothing else touches it — a second
buffer would break the "one store" contract this module exists to enforce.

## Usage Example

```tsx
import { globalLogStore } from '@/services/logStoreInstance'
const recent = globalLogStore.getLogs({ level: ['error'], search: 'apiClient' })
```

## Related

- [[atlas/ui/services/frontendLoggingService|Frontend Logging Service]] — the writer for app-level logs
- [[atlas/ui/services/logsService|Logs Service]] — the other writer, and the read side the Logs page uses

## Deprecation / Obsolete Notes

Active — the bootstrap leaf both logging services depend on.
