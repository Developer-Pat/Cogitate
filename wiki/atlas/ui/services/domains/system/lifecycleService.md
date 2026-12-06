---
title: lifecycleService (system)
type: atlas-service
path: frontend/src/services/domains/system/lifecycleService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# lifecycleService (system)

**Path**: `frontend/src/services/domains/system/lifecycleService.ts`
**Type**: service — `class LifecycleService implements ILifecycleService`, exported as the singleton `lifecycleService` (also the file's default export)
**Last Updated**: 2026-12-06

## Purpose

The shutdown button's client half. The app **requests**, the launcher **acts**: `stop()` and `restart()` ask a
separate process to bring the application down, and the dashboard's lifecycle card reads back how the previous
instance ended.

## The rule this service exists for

**When the application stops, the request that stopped it dies with it.** The connection drops and no response
arrives — that is the expected outcome of a successful stop, not a failure. So `_request()` catches every error
and resolves `{ accepted: true, dropped: true }`; it never rejects. A caller that treated the rejection as a
failure would show an error toast and leave a spinner turning over a clean shutdown. Read `dropped` to say
"stopping…" rather than "failed".

The contrast matters because the sibling [[atlas/ui/services/domains/system/modeService|modeService]] carries
the *opposite* rule: a mode switch cycles only the frontend, the backend answers normally, so there a dropped
connection IS an error.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getLastShutdown()` | `GET /api/v1/system/shutdown/last` | `LastShutdown` |
| `stop()` | `POST /api/v1/system/shutdown` `{ confirm: true }` | `LifecycleResult` |
| `restart()` | `POST /api/v1/system/restart` `{ confirm: true }` | `LifecycleResult` |

```typescript
interface LifecycleResult {
  accepted: boolean
  action: 'stop' | 'restart'
  reason: string          // the backend's reason, else `user-requested-<action>`
  dropped: boolean        // true when the connection dropped before a reply — the EXPECTED outcome
}

interface LastShutdown {
  state: 'clean' | 'unclean' | 'running' | 'none'   // `none` claims NOTHING
  record: LastShutdownRecord | null
  how?: string
}

interface LastShutdownRecord {
  id: number
  phase: 'running' | 'draining' | 'complete'
  started_at: string | null
  completed_at: string | null
  reason: string | null
  in_flight: string[]     // work items at the moment of the request
  completed: string[]
  abandoned: string[]
}
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the three requests |
| `ApiResponse` | `@/types` | return envelope on `getLastShutdown` |

## Usage Example

```tsx
const result = await lifecycleService[action === 'stop' ? 'stop' : 'restart']()
// `result.dropped` true means the app went down as asked — render "stopping…", not an error
```

## Data Flow / Notes

- `stop()` and `restart()` differ only in the path and the `action` they stamp on the result; both post
  `{ confirm: true }`. The backend refuses without the confirmation.
- `getLastShutdown()` is a plain read — it never drops, because the instance it asks about is the one still
  running.
- The record's `in_flight` / `completed` / `abandoned` lists are what the card turns into "what was running when
  it stopped"; `state: 'unclean'` with an `abandoned` list is how an interrupted instance is reported.

## Related

- `frontend/src/components/dashboard/LifecycleCard.tsx` — the only consumer (reads `getLastShutdown`, calls `stop` / `restart`)
- [[atlas/ui/services/domains/system/modeService|modeService]] — the same request-and-act contract without the drop
- [[atlas/ui/services/domains/system/healthService|healthService (system)]] — the rest of `/api/v1/system`

## Deprecation / Obsolete Notes

Active — one consumer, no deprecation markers. The `dropped` catch is deliberate behaviour, not an error
swallow: it is the only way this client can report a stop that worked.
