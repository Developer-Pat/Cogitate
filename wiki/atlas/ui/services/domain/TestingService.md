---
title: TestingService
type: atlas-service
path: frontend/src/services/domain/TestingService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# TestingService

**Path**: `frontend/src/services/domain/TestingService.ts`
**Type**: service — `class TestingService` (not exported) behind `ITestingService`, as the singleton
`testingService` (named and default)

## Purpose

The user-testing page's client: the test catalog, the runs on disk, the runner's lock, and the run
lifecycle — start, cancel, retire (one or many), diff, save — plus the SSE URL a run is followed
through. **Every value comes from a real endpoint**, and "a run is in progress" is the runner's own
lock file, not a timer.

## Exported API

Every method returns the raw `ApiResponse<T>` — the caller reads `.error`, and the service does not
unwrap `data`.

| Method | Request | Returns |
|---|---|---|
| `getCatalog()` | `GET /api/v1/testing/catalog` | `TestCatalog` |
| `getRuns(limit = 50)` | `GET /api/v1/testing/runs?limit=` | `{ available, count, reports[] }` |
| `getRun(name)` | `GET …/runs/{name}` | `RunDetail` (incl. skips **with reasons**) |
| `getCurrentRun()` | `GET …/runs/current` | `CurrentRun` (the lock's answer) |
| `startRun(body)` | `POST …/runs` (202) | `StartedRun` |
| `cancelRun(runId)` | `POST …/runs/{id}/cancel` | `CancelResult` |
| `deleteRun(runId)` | `DELETE …/runs/{id}` | `DeletedRun` (a move into the trash) |
| `retireRuns(names)` | `POST …/runs/retire` | `RetireResult` (`deleted`/`refused`/`missing`) |
| `getDiff(name)` | `GET …/runs/{name}/diff` | `RunDiff` (with a `reason` when nothing is comparable) |
| `saveRun(name, destination?)` | `POST …/runs/{name}/save` | `SavedRun` |
| `runEventsUrl(runId, { tail })` | — builds the SSE URL (`?tail=true` skips the replay) | `string` |

Types: `CatalogEntry` (with `run_path` sent back verbatim, `time_class`, `tab`, `condition`,
`expectation`), `CatalogCluster`, `TestCatalog` (`available` + `reason` when empty), `RunSummary`,
`RunDetail`, `RunLockInfo`, `CurrentRun`, `StartRunRequest`, `StartedRun`, `CancelResult`,
`RetiredRun`/`DeletedRun`, `RetireResult`, `RunDiff`, `SavedRun`.

## Data Flow / Notes

- **The caller names the run.** `startRun` sends a `run_id`, so the page can watch that folder at once
  instead of polling for whichever new one appears. A refusal is 409 carrying the lock's own sentence
  (who holds it), shown as it arrived.
- **Three calls carry a 30-second timeout and no retries** — `startRun`, `cancelRun`, `saveRun`. The
  server's spawn waits up to 20 s for the runner to take its lock, a cancel is TERM → wait → KILL →
  reap → verify, and a big run's XML is megabytes; the client's 10 s default would report a failure
  over work that succeeded. `retireRuns` also disables retries: a retry would re-send names that have
  already moved.
- **`cancelRun` on a run this page did not start answers `cancelled: false` with a reason** — a
  terminal run is watched, not stopped.
- **`deleteRun` is a retirement, not an erase**: the folder moves into the trash, and a run in progress
  is refused with the lock's sentence.
- **The trash is not this service's.** Shelves, restore and purge live in
  [[atlas/ui/services/domain/TrashService|TrashService]]; this page retires a run into it and links
  there.
- `runEventsUrl` uses the same base as every other SSE consumer — `window.location.origin` unless an
  explicit API host is configured.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient`, `API_BASE_URL` | `../apiClient` | the requests, and the SSE URL's origin |
| `ApiResponse` | `@/types` | the envelope the callers read |

## Consumers

- `pages/TestingDashboard.tsx` — the page: catalog, runs, current run, start, cancel, retire, save,
  diff, and the SSE URL (12 references).
- `components/features/testing/ReportsTable.tsx` — run rows and their actions.
- `hooks/useRunStream.ts` — `runEventsUrl` for the live event stream.

Every method has at least one caller.

## Usage Example

```tsx
const catalog = await testingService.getCatalog()
const current = await testingService.getCurrentRun()      // the lock, not a guess
const started = await testingService.startRun({ run_id, group: 'unit', parallel: true })
const src = new EventSource(testingService.runEventsUrl(run_id))
```

## Related

- [[atlas/ui/services/domain/TrashService|TrashService]] — where a retired run goes
- [[atlas/ui/services/domain/HistoryService|HistoryService]] — the trace/log history surface, a
  different read path

## Deprecation / Obsolete Notes

Active — three consumers, every method called. The module's header comment still describes start and
cancel as unbuilt; both are implemented and routed.
