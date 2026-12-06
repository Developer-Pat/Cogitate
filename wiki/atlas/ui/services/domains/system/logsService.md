---
title: logsService (system)
type: atlas-service
path: frontend/src/services/domains/system/logsService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# logsService (system)

**Path**: `frontend/src/services/domains/system/logsService.ts`
**Type**: service — `class LogsService implements ILogsService`, exported as the singleton `logsService` (also the file's default export)
**Last Updated**: 2026-12-06

## Purpose

The system-log reader for the database-backed log store under `/api/v1/system/logs`: filtered + paginated
reads, source counts, log statistics, and clearing. The statistics response is converted from the backend's
snake_case to the frontend's camelCase.

**This is not the `logsService` most of the app imports.** The `@/services` barrel exports the root
`services/logsService.ts` under that name (it reads the file endpoint with an in-memory fallback) and exports
this module as **`domainLogsService`**. See the consumer note below — the two are easy to confuse.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getLogs(filters?, page = 1, pageSize = 50)` | `GET /api/v1/system/logs?<query>` | `{ logs, total, page, pageSize }` |
| `getLogSources()` | `GET /api/v1/system/logs/sources` | `{ value, label, count }[]` |
| `getLogById(id)` | `GET /api/v1/system/logs/{id}` | `LogEntry` |
| `getLogStats()` | `GET /api/v1/system/logs/stats` | `{ total, byLevel, bySource, recentActivity, frontendLogs, backendLogs }` |
| `clearLogs(olderThan?)` | `DELETE /api/v1/system/logs/clear[?olderThan=]` | `{ message, deletedCount }` |
| `exportLogs(filters?, format = 'csv')` | none | stub — returns `{ download_url: '#' }` and logs a warning |
| `streamLogs(callback)` | none | stub — logs a warning and returns a no-op cleanup function |
| `addLog(log)` | none | stub — logs the entry through `frontendLoggingService`; no in-memory store behind it |

`getLogs` maps the `LogFilter` onto the query string: `level` and `source` accept a single value or an array
(joined with commas), `startDate`/`endDate`/`search` pass through, and `user_id`/`session_id` become
`userId`/`sessionId`. `getLogStats` unwraps `by_level`/`by_source`/`recent_activity`/`frontend_logs`/`backend_logs`
into the camelCase field names.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | all requests |
| `frontendLoggingService` | `@/services/frontendLoggingService` | the stub methods' warnings |
| `ApiResponse`, `LogEntry`, `LogFilter`, `PaginatedResponse` | `@/types` | types |

## Usage Example

```tsx
import { domainLogsService } from '../services'
const stats = await domainLogsService.getLogStats()
```

## Data Flow / Notes — who actually reads this

- **Direct consumer: `services/domain/LogManagementService.ts`**, which calls `getLogs` and is in turn consumed
  by `components/features/debugging/LogViewer.tsx`. That is the live path into this module.
- **The barrel exports it as `domainLogsService` and nothing imports that name** — it is exported for
  completeness, not in use under that alias.
- **`useLogs.ts` and `useSystemInfo.ts` do NOT consume this module.** Both import `logsService` from `@/services`,
  which resolves to the root `services/logsService.ts` (the file-endpoint reader). Counting hook consumers
  against this page is the wrong census.

## Related

- [[atlas/ui/services/logsService|Logs Service (root)]] — the file-endpoint implementation the barrel exports as `logsService`
- [[atlas/ui/services/domain/LogManagementService|LogManagementService]] — the direct consumer
- [[atlas/ui/services/domains/system/healthService|healthService (system)]] — the system fold's other client

## Deprecation / Obsolete Notes

Active through `LogManagementService`. Three of its eight methods are stubs (`exportLogs`, `streamLogs`,
`addLog`) — no export endpoint, no WebSocket, no in-memory store.
