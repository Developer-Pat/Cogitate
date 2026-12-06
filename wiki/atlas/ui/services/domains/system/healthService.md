---
title: healthService (system)
type: atlas-service
path: frontend/src/services/domains/system/healthService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# healthService (system)

**Path**: `frontend/src/services/domains/system/healthService.ts`
**Type**: service — `class HealthService implements IHealthService`, exported as the singleton `healthService` (also the file's default export)
**Last Updated**: 2026-12-06

## Purpose

The system health and info reads behind the dashboard: overall health, uptime, version, platform, and the
CPU/memory/disk/network metrics block. Each method returns the `ApiResponse<T>` envelope.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getSystemHealth()` | `GET /api/v1/health` + `GET /api/v1/system/status` + `GET /api/v1/system/metrics` | `SystemHealth` — three calls in parallel |
| `checkHealth()` | `GET /api/v1/health` | `{ status, service }` — liveness only, no detail |
| `getHealthMetrics()` | `GET /api/v1/system/metrics` | `SystemMetrics` |
| `getSystemMetrics()` | same as `getHealthMetrics()` | alias |
| `getSystemStatus()` | `GET /api/v1/system/status` | `{ status, uptime, version, python_version, platform, environment }` |
| `getSystemInfo()` | `GET /api/v1/system/info` | `Record<string, unknown>` — backend detail, shape not typed |
| `getHealthServices()` | none | `ServiceStatus[]` — **always empty** |
| `getServiceStatus()` | same as `getHealthServices()` | alias |

## Data Flow / Notes

- **`getSystemHealth()` tolerates a partial backend.** The `/status` and `/metrics` reads are `.catch(() => null)`,
  so only `/api/v1/health` can fail the call. When the metrics read fails the returned `metrics` block is
  **placeholder constants — 8 cores, 16 GB memory, 500 GB disk, 50% usage — not measurements**. `uptime` and
  `version` fall back to `0` and `'1.0.0'` on the same path.
- **`getHealthServices()` has no backend.** There is no `/health/services` endpoint; the method logs a warning
  through `frontendLoggingService` and returns `{ data: [], status: 200 }`. `useSystemHealth` calls its alias
  `getServiceStatus()`, so the per-service list a reader might expect is never populated — the interface keeps
  the method, the data does not exist.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | all requests |
| `frontendLoggingService` | `@/services/frontendLoggingService` | the empty-services warning |
| `ApiResponse`, `SystemHealth`, `SystemMetrics`, `ServiceStatus` | `@/types` | return types |

## Usage Example

```tsx
const status = await healthService.getSystemStatus()
```

## Related

- `frontend/src/hooks/useSystemHealth.ts` — consumer: `getSystemHealth`, `getServiceStatus`, `getSystemMetrics`, `getSystemStatus`, `checkHealth`
- `frontend/src/hooks/useSystemInfo.ts` — consumer: `getSystemStatus`, `getSystemInfo`
- Both import `healthService` from the `@/services` barrel, which re-exports this module under its own name; `ServiceFactory.getHealthService()` returns the same instance
- [[atlas/ui/services/domains/system/logsService|logsService (system)]] — the system fold's other client

## Deprecation / Obsolete Notes

Active — two hook consumers, no deprecation markers. `getHealthServices` / `getServiceStatus` is a declared
stub: the method survives in the interface, the endpoint it would read does not exist.
