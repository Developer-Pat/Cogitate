---
title: healthService (system)
type: atlas-service
path: frontend/src/services/domains/system/healthService.ts
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/service, domain/atlas-ui]
---
# healthService (system)

**Path**: `frontend/src/services/domains/system/healthService.ts`
**Type**: service — `class HealthService implements IHealthService`, exported as the singleton `healthService` (also the file's default export)
**Last Updated**: 2026-12-07

## Purpose

The system health and info reads behind the dashboard: overall health, uptime, version, platform, and the
CPU/memory/disk metrics. Each method returns the `ApiResponse<T>` envelope. The metrics come back in the
backend's own shape (MB/GB, `used_mb` / `total_gb`) and `mapSystemMetrics` is the single door that
converts them to the typed bytes shape — a member the backend does not serve stays ABSENT.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getSystemHealth()` | `GET /api/v1/health` + `GET /api/v1/system/status` + `GET /api/v1/system/metrics` | `SystemHealth` — three calls in parallel |
| `checkHealth()` | `GET /api/v1/health` | `{ status, service }` — liveness only, no detail |
| `getHealthMetrics()` | `GET /api/v1/system/metrics` | `SystemMetrics`, converted by `mapSystemMetrics`; an unmappable payload is an error (`MALFORMED_METRICS`) |
| `getSystemMetrics()` | same as `getHealthMetrics()` | alias |
| `getSystemStatus()` | `GET /api/v1/system/status` | `{ status, uptime, version, python_version, platform, environment }` |
| `getSystemInfo()` | `GET /api/v1/system/info` | `Record<string, unknown>` — backend detail, shape not typed |
| `getHealthServices()` | none | an ERROR (`NOT_IMPLEMENTED`) — no such endpoint exists |
| `getServiceStatus()` | same as `getHealthServices()` | alias |

## Data Flow / Notes

- **Three reads, three shapes.** `/api/v1/health` answers a FLAT `{"status":"healthy"}` (no envelope),
  `/system/status` carries `uptime` / `version` / `platform`, `/system/metrics` carries
  `cpu{usage,cores}` / `memory{used_mb,total_mb,usage}` / `disk{used_gb,total_gb,usage}`. `getSystemHealth`
  assembles `SystemHealth` from all three; only the liveness read can fail the call.
- **Nothing is invented.** A failed `/system/metrics` leaves `metrics` absent (it used to fill in 8 cores /
  16 GB / 500 GB / 50%, indistinguishable from a measurement); a failed `/system/status` leaves `uptime` and
  `version` absent rather than `0` and `'1.0.0'`; an unrecognised status string reads `unknown`.
  `SystemHealth` marks those members optional so a consumer must say "unknown" instead of drawing a zero.
- **Which members are actually served.** `cpu.cores` is the LOGICAL processor count
  (`psutil.cpu_count(logical=True)` — 24 on a 12-core/24-thread box), and there is no load average, no
  free/available split and no network block behind this endpoint; those type members are optional and
  absent. A surface that needs them (VRAM, available RAM, the model-bearing volume, load) is a backend
  addition, not a client guess.
- **`getHealthServices()` has no backend.** There is no `/health/services` endpoint. The method used to
  answer `{ data: [], status: 200 }`, which reads as "zero services, all fine" — the false-success class.
  It now returns `NOT_IMPLEMENTED` with status `501` and logs a warning; a per-service view has to come from
  the provider availability probe, which really does know which local/cloud providers answer.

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
stub that reports `NOT_IMPLEMENTED`: the method survives in the interface, the endpoint it would read does
not exist. `mapSystemMetrics` is exported for the unit tests and for any future reader that gets a raw
metrics payload.
